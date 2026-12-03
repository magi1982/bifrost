"""Small web server for the Ingress UI and its JSON API (standard library only).

Security:
- Only the Home Assistant Ingress proxy (172.30.32.2) may connect, unless
  BIFROST_DEV=1 is set for local development.
- Request bodies are limited in size and strictly validated.
- Only static files from the bundled folder are served (no path traversal).
"""

from __future__ import annotations

import gzip
import json
import logging
import os
import re
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

from . import httpcache
from .categories import STATUSES, is_valid_category, is_valid_role

LOG = logging.getLogger(__name__)
INGRESS_IP = "172.30.32.2"
STATIC = Path(__file__).parent / "static"
PAGE = httpcache.StaticFile(STATIC / "index.html")  # 0.50: ETag + gzip, read again only when the file changes
LIVE_DELTA = httpcache.LiveDelta()  # 0.50: /api/live?since=<version>
MAX_BODY = 4096
FLOORPLAN_BODY = 3_000_000  # base64 of a 2 MB picture
LAYOUT_BODY = 32_768  # up to 864 painted cells
MAP_BODY = 65_536  # house map 2.0: rectangles, marks and placed devices
IMPORT_BODY = 16_000_000  # house export: maps of all floors + up to 4 plan pictures per floor (base64)
BACKUP_BODY = 24_000_000  # 0.50: house export + settings (people, sensor status, answers)
FLOOR_KEY_RE = re.compile(r"^[a-z0-9_]{1,40}$")
MAX_THREADS = 16
REQUEST_TIMEOUT = 10  # seconds per connection
CSRF_HEADER = "X-Bifrost-Request"
ENTITY_RE = re.compile(r"^[a-z_]+\.[a-z0-9_]{1,200}$")
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'self'",
}


def validate_entity_update(body: object) -> tuple[str, str, str | None, str | None]:
    """Validate a POST /api/entity body. Raises ValueError with a safe message."""
    if not isinstance(body, dict):
        raise ValueError("body must be an object")
    eid, status = body.get("entity_id"), body.get("status")
    category, role = body.get("category"), body.get("role")
    if not isinstance(eid, str) or not ENTITY_RE.match(eid):
        raise ValueError("invalid entity_id")
    if status not in STATUSES:
        raise ValueError("invalid status")
    if category is not None and (not isinstance(category, str) or not is_valid_category(category)):
        raise ValueError("invalid category")
    if role is not None and (not isinstance(role, str) or not is_valid_role(role)):
        raise ValueError("invalid role")
    return eid, status, category, role


def _entity(body: dict, key: str = "entity_id") -> str:
    v = body.get(key)
    if not isinstance(v, str) or not ENTITY_RE.match(v):
        raise ValueError("invalid entity_id")
    return v


def _str(body: dict, key: str, maxlen: int = 80) -> str:
    v = body.get(key)
    if not isinstance(v, str) or not v or len(v) > maxlen:
        raise ValueError(f"{key} missing or too long")
    return v


VIEWS = {
    "/api/i18n": "i18n_view",
    "/api/live": "live_view",
    "/api/optimizations": "optimizations_view",
    "/api/sources": "sources_view",
    "/api/people": "people_view",
    "/api/traffic": "traffic_view",
    "/api/backup": "export_backup",  # 0.50: map + settings as one file
    "/api/house": "house_view",
    "/api/recognition": "recognition_view",
    "/api/questions": "questions_view",
    "/api/balance": "balance_view",
    "/api/catalog": "catalog_view",
    "/api/notify": "notify_view",
    "/api/own_entities": "own_entities_view",
    "/api/bluetooth": "bluetooth_view",
    "/api/bluetooth/minimap": "bluetooth_minimap",
    "/api/hotwater": "hotwater_view",
    "/api/sides": "sides_view",
    "/api/everyday": "everyday_view",
    "/api/calib": "calib_view",
    "/api/incidents": "incidents_view",
    "/api/corrections": "corrections_view",
    "/api/pets": "pets_view",
    "/api/ble_trackers": "ble_trackers_view",
    "/api/numbers": "numbers_view",
    "/api/alarm": "alarm_view",
    "/api/outages": "outages_view",  # 0.28.1
    "/api/sensorcheck": "sensorcheck_view",  # 0.28.2
}

ACTIONS = {
    "/api/person": lambda svc, b: svc.save_person(b if isinstance(b, dict) else {}),
    "/api/person/delete": lambda svc, b: svc.delete_person(_str(b, "id", 40)),
    "/api/optimization/dismiss": lambda svc, b: svc.dismiss_optimization(_entity(b), _str(b, "key", 30)),
    "/api/optimization/reset": lambda svc, b: svc.reset_optimizations(),
    "/api/owner": lambda svc, b: svc.set_owner(b.get("entity_id"), b.get("owner")),
    "/api/access_map": lambda svc, b: svc.brain.people.map_access(b.get("value"), b.get("target")),
    "/api/irk/delete_all": lambda svc, b: svc.brain.people.delete_all_irks(),
    "/api/answer": lambda svc, b: svc.answer(_str(b, "id", 40), _str(b, "answer", 10), b.get("label") if isinstance(b.get("label"), str) else None),
    "/api/correct": lambda svc, b: svc.correct(
        _str(b, "actual", 10),
        _entity(b, "culprit") if b.get("culprit") else None,
        _str(b, "person", 40) if b.get("person") else None,
    ),
    "/api/exception/delete": lambda svc, b: {"deleted": svc.brain.inbox.remove_exception(_str(b, "sensor", 255))},
    "/api/floorplan": lambda svc, b: svc.set_floorplan(b),
    "/api/floorplan/delete": lambda svc, b: svc.delete_floorplan(b.get("floor"), b.get("layer", 0)),
    "/api/layout": lambda svc, b: svc.set_layout(b),
    "/api/map": lambda svc, b: svc.set_map(b),
    "/api/own_entities": lambda svc, b: svc.set_own_entity(b),
    "/api/bluetooth": lambda svc, b: svc.set_bluetooth(b),
    "/api/map/align_suggest": lambda svc, b: svc.align_suggest(b),
    "/api/map/colors": lambda svc, b: svc.set_map_colors(b),
    "/api/weather": lambda svc, b: svc.set_weather_cfg(b),  # 0.36.4
    "/api/hotwater": lambda svc, b: svc.set_hotwater(b),
    "/api/incidents/rate": lambda svc, b: svc.rate_incident(b),
    "/api/area_side": lambda svc, b: svc.set_area_side(b),
    "/api/incidents/exception": lambda svc, b: svc.incident_exception(b),
    "/api/bluetooth/bridge/check": lambda svc, b: svc.bridge_recheck(b),
    "/api/bluetooth/reference": lambda svc, b: svc.set_ble_reference(b),
    "/api/bluetooth/night": lambda svc, b: svc.ble_night(b),  # 0.50: night anchor
    "/api/everyday": lambda svc, b: svc.set_everyday(b),
    "/api/calib/start": lambda svc, b: svc.calib_start(b),
    "/api/calib/delete": lambda svc, b: svc.calib_delete(b),
    "/api/own_entities/remove": lambda svc, b: svc.remove_leftover(b),
    "/api/map/suggest": lambda svc, b: svc.suggest_map(b),
    "/api/map/restore": lambda svc, b: svc.restore_map(b),
    "/api/map/pin": lambda svc, b: svc.pin_map_version(b),
    "/api/map/place": lambda svc, b: svc.place_devices(b),
    "/api/house/import": lambda svc, b: svc.import_house(b),
    "/api/pattern_entity": lambda svc, b: svc.set_pattern_entity(b),
    "/api/entities/seen": lambda svc, b: svc.mark_seen(b.get("entity_id")),
    "/api/notify": lambda svc, b: svc.set_notify(b.get("target")),
    "/api/notify/test": lambda svc, b: svc.test_notification(),
    "/api/pets": lambda svc, b: svc.set_pets(b),
    "/api/notify/deviations": lambda svc, b: svc.set_dev_push(b.get("on")),
    "/api/notify/topics": lambda svc, b: svc.set_push_topic(b),
    "/api/proof": lambda svc, b: svc.set_proof(b),
    "/api/pets/mark": lambda svc, b: svc.mark_pet(),
    "/api/floor_group": lambda svc, b: svc.set_floor_group(b),
    "/api/ble_tracker": lambda svc, b: svc.set_ble_tracker(b),
    "/api/numbers": lambda svc, b: svc.set_numbers(b),
    "/api/alarm": lambda svc, b: svc.set_alarm(b),
    "/api/outages/settings": lambda svc, b: svc.set_outage_settings(b),
    "/api/traffic": lambda svc, b: svc.set_traffic(b),
    "/api/backup/import": lambda svc, b: svc.import_backup(b),
    "/api/sensorcheck/dismiss": lambda svc, b: svc.dismiss_sensorcheck(b),
    "/api/sensorcheck/test": lambda svc, b: svc.sensorcheck_test(b),
}


def make_handler(service, dev: bool = False):  # noqa: ANN001
    class Handler(BaseHTTPRequestHandler):
        server_version = "Bifrost"
        timeout = REQUEST_TIMEOUT
        sys_version = ""

        def log_message(self, fmt: str, *args) -> None:  # noqa: ANN002
            LOG.debug("http: " + fmt, *args)

        # --- helpers -----------------------------------------------------------
        def _allowed(self) -> bool:
            if dev or self.client_address[0] == INGRESS_IP:
                return True
            self._send(HTTPStatus.FORBIDDEN, {"error": "forbidden"})
            return False

        def _send(self, code: HTTPStatus, obj: object, ctype: str = "application/json", cache: bool = False) -> None:
            data = obj if isinstance(obj, bytes) else json.dumps(obj, ensure_ascii=False, default=str).encode()
            gz = None
            # 0.50: gzip for text and JSON when the browser accepts it (the Supervisor proxy carries less)
            if len(data) >= httpcache.GZIP_MIN and httpcache.compressible(ctype) and httpcache.accepts_gzip(self.headers.get("Accept-Encoding")):
                gz = gzip.compress(data, httpcache.GZIP_LEVEL, mtime=0)
            # pictures carry a version in their URL, so the browser may keep them; everything else is always fresh
            self._reply(code, gz or data, ctype, "private, max-age=604800, immutable" if cache else "no-store", gzipped=gz is not None)

        def _reply(self, code: HTTPStatus, body: bytes, ctype: str, cache_control: str, gzipped: bool = False, etag: str = "") -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype + ("; charset=utf-8" if ctype.startswith(("text", "application/json")) else ""))
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", cache_control)
            if httpcache.compressible(ctype):
                self.send_header("Vary", "Accept-Encoding")
            if gzipped:
                self.send_header("Content-Encoding", "gzip")
            if etag:
                self.send_header("ETag", etag)
            for k, v in SECURITY_HEADERS.items():
                self.send_header(k, v)
            self.end_headers()
            if body:
                self.wfile.write(body)

        def _send_page(self) -> None:
            """0.50: the UI page with an ETag – the browser asks "still the same?" and gets 304 without a body."""
            f = PAGE.get()
            if httpcache.etag_matches(self.headers.get("If-None-Match"), f.etag):
                return self._reply(HTTPStatus.NOT_MODIFIED, b"", "text/html", "private, no-cache", etag=f.etag)
            use_gz = httpcache.accepts_gzip(self.headers.get("Accept-Encoding"))
            return self._reply(HTTPStatus.OK, f.gz if use_gz else f.data, "text/html", "private, no-cache", gzipped=use_gz, etag=f.etag)

        def _read_body(self, limit: int = 0) -> bytes:
            """Read the request body – with Content-Length or chunked (HA Ingress streams bodies chunked)."""
            if "chunked" in (self.headers.get("Transfer-Encoding") or "").lower():
                data = b""
                while True:
                    line = self.rfile.readline(64)
                    try:
                        size = int(line.split(b";", 1)[0].strip() or b"0", 16)
                    except ValueError as err:
                        raise ValueError("bad chunk") from err
                    if size == 0:
                        self.rfile.readline(64)  # trailing CRLF
                        break
                    if len(data) + size > (limit or MAX_BODY):
                        raise ValueError("too large")
                    data += self.rfile.read(size)
                    self.rfile.read(2)  # CRLF after each chunk
                return data or b"{}"
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError as err:
                raise ValueError("bad length") from err
            if length < 0 or length > (limit or MAX_BODY):
                raise ValueError("too large")
            return self.rfile.read(length) if length else b"{}"

        def _route(self) -> str:
            path = self.path.split("?", 1)[0]
            # Ingress strips its prefix; keep only the last meaningful part
            return "/" + path.strip("/")

        # --- methods -------------------------------------------------------------
        def do_GET(self) -> None:  # noqa: N802
            if not self._allowed():
                return
            route = self._route()
            if route in ("/", "/index.html"):
                return self._send_page()
            if route == "/api/live" and hasattr(service, "live_view"):  # 0.50: ?since=<version> gives only the changes
                query = parse_qs(self.path.split("?", 1)[1]) if "?" in self.path else {}
                since = (query.get("since") or [""])[0][:32]
                return self._send(HTTPStatus.OK, LIVE_DELTA.answer(service.live_view(), since or None))
            if route == "/favicon.ico":
                self.send_response(HTTPStatus.NO_CONTENT)
                self.end_headers()
                return None
            if route == "/api/status":
                return self._send(HTTPStatus.OK, service.status_view())
            if route == "/api/entities":
                return self._send(HTTPStatus.OK, service.entities_view())
            if route == "/api/calendars":
                return self._send(HTTPStatus.OK, service.calendars_view())
            view = VIEWS.get(route)
            if view and hasattr(service, view):
                return self._send(HTTPStatus.OK, getattr(service, view)())
            if route == "/api/entity_detail":
                query = parse_qs(self.path.split("?", 1)[1]) if "?" in self.path else {}
                eid = (query.get("entity_id") or [""])[0]
                if not ENTITY_RE.match(eid):
                    return self._send(HTTPStatus.BAD_REQUEST, {"error": "invalid entity_id"})
                try:
                    return self._send(HTTPStatus.OK, service.entity_detail(eid))
                except KeyError:
                    return self._send(HTTPStatus.NOT_FOUND, {"error": "unknown entity"})
            if route == "/api/why" and hasattr(service, "why_view"):  # 0.51: "Why here?" – read only
                query = parse_qs(self.path.split("?", 1)[1]) if "?" in self.path else {}
                try:
                    return self._send(HTTPStatus.OK, service.why_view((query.get("person") or [""])[0]))
                except ValueError as err:
                    return self._send(HTTPStatus.BAD_REQUEST, {"error": str(err)})
                except KeyError:
                    return self._send(HTTPStatus.NOT_FOUND, {"error": "not located"})
            if route in ("/api/map/versions", "/api/map/version", "/api/map/place_counts", "/api/house/export"):
                query = parse_qs(self.path.split("?", 1)[1]) if "?" in self.path else {}
                floor = (query.get("floor") or [""])[0][:80]
                try:
                    if route == "/api/map/versions":
                        return self._send(HTTPStatus.OK, service.map_versions(floor))
                    if route == "/api/map/place_counts":
                        return self._send(HTTPStatus.OK, service.place_counts(floor))
                    if route == "/api/house/export":
                        return self._send(HTTPStatus.OK, service.export_house((query.get("plans") or ["1"])[0] != "0"))
                    v = (query.get("v") or [""])[0]
                    return self._send(HTTPStatus.OK, service.map_version(floor, int(v) if v.isdigit() else 0))
                except ValueError as err:
                    return self._send(HTTPStatus.BAD_REQUEST, {"error": str(err)})
            if route == "/api/floorplan":
                query = parse_qs(self.path.split("?", 1)[1]) if "?" in self.path else {}
                key = (query.get("floor") or [""])[0]
                if key and not FLOOR_KEY_RE.match(key):
                    return self._send(HTTPStatus.BAD_REQUEST, {"error": "invalid floor"})
                fp = service.brain.floorplan_bytes(key)
                if not fp:
                    return self._send(HTTPStatus.NOT_FOUND, {"error": "no floor plan"})
                return self._send(HTTPStatus.OK, fp[0], fp[1], cache=True)
            self._send(HTTPStatus.NOT_FOUND, {"error": "not found"})

        def do_POST(self) -> None:  # noqa: N802
            if not self._allowed():
                return
            ctype = (self.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
            if ctype != "application/json" or self.headers.get(CSRF_HEADER) != "1":
                return self._send(HTTPStatus.FORBIDDEN, {"error": "missing request header"})
            if (self.headers.get("Sec-Fetch-Site") or "").lower() == "cross-site":
                return self._send(HTTPStatus.FORBIDDEN, {"error": "cross-site request"})  # CSRF: defence in depth
            route = self._route()
            try:
                raw = self._read_body(
                    FLOORPLAN_BODY
                    if route == "/api/floorplan"
                    else LAYOUT_BODY
                    if route == "/api/layout"
                    else MAP_BODY
                    if route in ("/api/map", "/api/map/pin", "/api/map/suggest", "/api/map/place")
                    else IMPORT_BODY
                    if route == "/api/house/import"
                    else BACKUP_BODY
                    if route == "/api/backup/import"
                    else MAX_BODY
                )
            except ValueError:
                return self._send(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "body too large"})
            try:
                body = json.loads(raw or b"{}")
            except ValueError:
                return self._send(HTTPStatus.BAD_REQUEST, {"error": "invalid json"})
            if route == "/api/scan":
                service.request_scan()
                return self._send(HTTPStatus.ACCEPTED, {"ok": True})
            if route == "/api/language":
                try:
                    return self._send(HTTPStatus.OK, service.set_language(_str(body, "language", 2)))
                except ValueError as err:
                    return self._send(HTTPStatus.BAD_REQUEST, {"error": str(err)})
            if route in ACTIONS:
                try:
                    return self._send(HTTPStatus.OK, ACTIONS[route](service, body))
                except ValueError as err:
                    return self._send(HTTPStatus.BAD_REQUEST, {"error": str(err)[:200]})
            if route == "/api/entity":
                try:
                    eid, status, cat, role = validate_entity_update(body)
                    return self._send(HTTPStatus.OK, service.update_entity(eid, status, cat, role))
                except ValueError as err:
                    return self._send(HTTPStatus.BAD_REQUEST, {"error": str(err)})
                except KeyError:
                    return self._send(HTTPStatus.NOT_FOUND, {"error": "unknown entity"})
            self._send(HTTPStatus.NOT_FOUND, {"error": "not found"})

    return Handler


class BoundedThreadingHTTPServer(ThreadingHTTPServer):
    """ThreadingHTTPServer with a hard limit on parallel requests."""

    daemon_threads = True
    max_threads = MAX_THREADS

    def __init__(self, *args, **kwargs) -> None:  # noqa: ANN002, ANN003
        super().__init__(*args, **kwargs)
        self._slots = threading.BoundedSemaphore(self.max_threads)

    def process_request(self, request, client_address) -> None:  # noqa: ANN001
        if not self._slots.acquire(blocking=False):
            try:
                request.sendall(b"HTTP/1.1 503 Service Unavailable\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
            finally:
                self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self._slots.release()
            raise

    def process_request_thread(self, request, client_address) -> None:  # noqa: ANN001
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._slots.release()


def serve(service, port: int = 8099) -> ThreadingHTTPServer:  # noqa: ANN001
    dev = os.environ.get("BIFROST_DEV") == "1"
    host = "0.0.0.0" if not dev else "127.0.0.1"  # noqa: S104  # nosec B104 – inside the app container, reachable only via Ingress
    httpd = BoundedThreadingHTTPServer((host, port), make_handler(service, dev))
    LOG.info("Web UI listening on %s:%d%s", host, port, " (dev mode)" if dev else "")
    return httpd
