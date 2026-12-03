"""Minimal Home Assistant client using only the Python standard library.

Inside the app the Supervisor provides SUPERVISOR_TOKEN and proxies the
Core API at http://supervisor/core. For local development HA_URL and HA_TOKEN
can be set instead. The token is never logged.
"""

from __future__ import annotations

import base64
import json
import logging
import os
import socket
import struct
import threading
import time
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from typing import Any

from .live import origin_of
from .statecache import StateCache, TrafficMeter, WantSet, origin_of_ctx

LOG = logging.getLogger(__name__)
MAX_FRAME = 64 * 1024 * 1024  # registries of large installations are a few MB


REGISTRY_EVENTS = ("device_registry_updated", "entity_registry_updated", "area_registry_updated", "floor_registry_updated")
ACTION_EVENTS = ("mobile_app_notification_action", "bifrost_rate_incident")


class HAError(RuntimeError):
    pass


S6_ENV_DIR = "/run/s6/container_environment"


def _read_s6_env(name: str) -> str | None:
    """Fallback: s6-overlay keeps the container environment as files."""
    try:
        with open(os.path.join(S6_ENV_DIR, name), encoding="utf-8") as fh:
            return fh.read().strip() or None
    except OSError:
        return None


class HAClient:
    def __init__(self, base_url: str | None = None, token: str | None = None, timeout: float = 20) -> None:
        sup = os.environ.get("SUPERVISOR_TOKEN") or _read_s6_env("SUPERVISOR_TOKEN")
        self.base_url = (base_url or os.environ.get("HA_URL") or ("http://supervisor/core" if sup else "http://localhost:8123")).rstrip("/")
        self._token = token or os.environ.get("HA_TOKEN") or sup or ""
        self.timeout = timeout
        self.meter = TrafficMeter()  # 0.49: what Bifrost reads from Home Assistant
        if not self._token:
            raise HAError("No Home Assistant token available")

    # --- REST ----------------------------------------------------------------
    def _request(self, method: str, path: str, body: dict | None = None) -> Any:
        url = f"{self.base_url}/api/{path.lstrip('/')}"
        if not url.startswith(("http://", "https://")):
            raise HAError("Only http(s) URLs are allowed")
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method)  # noqa: S310 – scheme checked above
        req.add_header("Authorization", f"Bearer {self._token}")
        req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:  # noqa: S310 – scheme checked above  # nosec B310
                raw = resp.read()
        except Exception as err:  # noqa: BLE001
            raise HAError(f"{method} {path} failed: {type(err).__name__}") from None
        if method == "GET":
            self.meter.add("rest", len(raw))
        ctype = resp.headers.get("Content-Type", "")
        return json.loads(raw) if "json" in ctype else raw.decode()

    def get_config(self) -> dict:
        return self._request("GET", "config")

    def get_states(self) -> list[dict]:
        """All states (~1 KB per entity). 0.49: only the very first start (no snapshot yet) and the fallback
        without a live stream use it – the stream and the state cache replace it."""
        return self._request("GET", "states")

    def get_state(self, entity_id: str) -> dict | None:
        """0.49: the state of one entity (the one snapshot of a new entity). None when HA has no state."""
        if not isinstance(entity_id, str) or not entity_id.replace("_", "a").replace(".", "a", 1).isalnum():
            raise HAError("invalid entity id")
        try:
            res = self._request("GET", f"states/{urllib.parse.quote(entity_id)}")
        except HAError:
            return None
        return res if isinstance(res, dict) else None

    def set_state(self, entity_id: str, state: str, attributes: dict) -> None:
        self._request("POST", f"states/{urllib.parse.quote(entity_id)}", {"state": state, "attributes": attributes})

    def delete_state(self, entity_id: str) -> None:
        """Remove a state that was written with POST /api/states (clean-up of old Bifrost states)."""
        self._request("DELETE", f"states/{urllib.parse.quote(entity_id)}")

    def get_calendar(self, entity_id: str, start: str, end: str) -> list[dict]:
        """Calendar entries between start and end (ISO). Titles are only used in memory."""
        if not entity_id.startswith("calendar.") or not entity_id.replace("_", "a").replace(".", "a").isalnum():
            raise HAError("invalid calendar entity")
        q = urllib.parse.urlencode({"start": start, "end": end})
        res = self._request("GET", f"calendars/{urllib.parse.quote(entity_id)}?{q}")
        return res if isinstance(res, list) else []

    def notify_services(self) -> list[str]:
        """Names of the notify services Home Assistant offers (e.g. mobile_app_<phone>)."""
        res = self._request("GET", "services")
        for d in res if isinstance(res, list) else []:
            if d.get("domain") == "notify":
                return sorted(str(k) for k in (d.get("services") or {}))
        return []

    def notify(self, service: str, title: str, message: str, actions: list[dict] | None = None) -> None:
        """Send a notification through notify.<service>. The service name is checked by the caller.
        0.33: optional action buttons (mobile app), at most 3."""
        if not service.replace("_", "a").isalnum():
            raise HAError("invalid notify service")
        body: dict = {"title": title[:100], "message": message[:500]}
        if actions:
            body["data"] = {"actions": [{"action": str(a["action"])[:80], "title": str(a["title"])[:40]} for a in actions[:3]]}
        self._request("POST", f"services/notify/{urllib.parse.quote(service)}", body)

    def get_history(self, entity_id: str, start: str, end: str) -> list[dict]:
        """State history of one entity between start and end (ISO), minimal – for the entity detail in Setup."""
        q = urllib.parse.urlencode({"filter_entity_id": entity_id, "end_time": end, "minimal_response": "", "no_attributes": ""})
        res = self._request("GET", f"history/period/{urllib.parse.quote(start)}?{q}")
        return res[0] if isinstance(res, list) and res and isinstance(res[0], list) else []

    # --- WebSocket (registries) ------------------------------------------------
    def registries(self) -> dict[str, list[dict]]:
        """Read entity, device and area registries via the WebSocket API."""
        ws = _SimpleWebSocket(self._ws_url(), self.timeout)
        try:
            hello = ws.recv_json()
            if hello.get("type") != "auth_required":
                raise HAError("Unexpected WebSocket greeting")
            ws.send_json({"type": "auth", "access_token": self._token})
            if ws.recv_json().get("type") != "auth_ok":
                raise HAError("WebSocket authentication failed")
            out: dict[str, list[dict]] = {}
            for i, (key, cmd) in enumerate(
                (
                    ("entities", "config/entity_registry/list"),
                    ("devices", "config/device_registry/list"),
                    ("areas", "config/area_registry/list"),
                    ("floors", "config/floor_registry/list"),
                ),
                start=1,
            ):
                ws.send_json({"id": i, "type": cmd})
                msg = ws.recv_json()
                self.meter.add("registry", getattr(ws, "last_size", 0))
                if not msg.get("success"):
                    if key == "floors":  # floors exist since HA 2024.4 – optional
                        out[key] = []
                        continue
                    raise HAError(f"{cmd} failed")
                out[key] = msg.get("result") or []
            return out
        finally:
            ws.close()

    def registry_parts(self, keys: tuple[str, ...]) -> dict[str, list[dict]]:
        """0.49: read only some registries again (devices, areas, floors) after a change event."""
        cmds = {"entities": "config/entity_registry/list", "devices": "config/device_registry/list", "areas": "config/area_registry/list", "floors": "config/floor_registry/list"}
        ws = self._ws_open()
        try:
            out: dict[str, list[dict]] = {}
            for i, key in enumerate(keys, start=1):
                ws.send_json({"id": i, "type": cmds[key]})
                msg = ws.recv_json()
                self.meter.add("registry", getattr(ws, "last_size", 0))
                out[key] = (msg.get("result") or []) if msg.get("success") else []
            return out
        finally:
            ws.close()

    def entity_entries(self, entity_ids: list[str]) -> dict[str, dict | None]:
        """0.49: the registry entries of some entities (create / update events) – {eid: entry or None}."""
        ws = self._ws_open()
        try:
            ws.send_json({"id": 1, "type": "config/entity_registry/get_entries", "entity_ids": list(entity_ids)[:500]})
            msg = ws.recv_json()
            self.meter.add("registry", getattr(ws, "last_size", 0))
            if not msg.get("success"):
                raise HAError("get_entries failed")
            res = msg.get("result")
            return res if isinstance(res, dict) else {}
        finally:
            ws.close()

    def stream_state_changes(  # noqa: C901
        self,
        on_change,
        stop,
        on_connected=None,
        idle_seconds: float = 30,
        on_registry=None,
        on_action=None,  # noqa: ANN001
        want: WantSet | None = None,
        cache: StateCache | None = None,
        on_seed=None,  # noqa: ANN001
    ) -> None:
        """Subscribe to state changes and call on_change(entity_id, state, ts, origin=…, attrs=…) until stop is set.

        0.49: with ``want`` and ``cache`` the stream reads only the wanted entities (``subscribe_entities``
        with ``entity_ids``); without them it subscribes to every ``state_changed`` event (old mode).
        Returns when stop is set; raises HAError/OSError on connection problems (the caller reconnects).
        """
        if want is not None and cache is not None:
            return self._stream_entities(on_change, stop, on_connected, idle_seconds, on_registry, on_action, want, cache, on_seed)
        ws = _SimpleWebSocket(self._ws_url(), self.timeout)
        try:
            hello = ws.recv_json()
            if hello.get("type") != "auth_required":
                raise HAError("Unexpected WebSocket greeting")
            ws.send_json({"type": "auth", "access_token": self._token})
            if ws.recv_json().get("type") != "auth_ok":
                raise HAError("WebSocket authentication failed")
            ws.send_json({"id": 1, "type": "subscribe_events", "event_type": "state_changed"})
            msg = ws.recv_json()
            if not msg.get("success"):
                raise HAError("Subscribing to state changes failed")
            if on_connected:
                on_connected()
            next_id = 2
            if on_registry:  # 0.25.2: a rename in HA (device, entity, area) reaches Bifrost without waiting for the daily scan
                for ev in REGISTRY_EVENTS:
                    ws.send_json({"id": next_id, "type": "subscribe_events", "event_type": ev})
                    next_id += 1
            if on_action:  # 0.33: "was that one of you?" – a push action, or an HA action (event bifrost_rate_incident)
                for ev in ACTION_EVENTS:
                    ws.send_json({"id": next_id, "type": "subscribe_events", "event_type": ev})
                    next_id += 1
            ws.sock.settimeout(idle_seconds)
            while not stop.is_set():
                try:
                    msg = ws.recv_json()
                except TimeoutError:
                    ws.send_json({"id": next_id, "type": "ping"})  # keep the connection alive
                    next_id += 1
                    continue
                ev = msg.get("event") if msg.get("type") == "event" else None
                if on_action and isinstance(ev, dict) and ev.get("event_type") in ACTION_EVENTS:
                    on_action(ev["event_type"], ev.get("data") if isinstance(ev.get("data"), dict) else {})
                    continue
                if on_registry and isinstance(ev, dict) and ev.get("event_type") in REGISTRY_EVENTS:
                    on_registry(ev["event_type"], ev.get("data") if isinstance(ev.get("data"), dict) else {})
                    continue
                change = parse_state_changed(msg)
                if change:
                    on_change(*change, origin=origin_of(msg), attrs=identity_attrs(msg))
        finally:
            ws.close()

    def _stream_entities(self, on_change, stop, on_connected, idle_seconds, on_registry, on_action, want: WantSet, cache: StateCache, on_seed) -> None:  # noqa: ANN001, C901, PLR0912, PLR0915
        """0.49: ``subscribe_entities`` for the wanted entities only.

        A new list (want.due) gives a new subscription; the old one ends only after the new one sent its full
        answer, so no change is lost. The same change from both counts once (StateCache.diff)."""
        ws = self._ws_open()
        cache.clear()  # a new connection: the first full answer gives seeds, never edges (like the old _seed_edges)
        try:
            next_id = 1
            for evt in (REGISTRY_EVENTS if on_registry else ()) + (ACTION_EVENTS if on_action else ()):
                ws.send_json({"id": next_id, "type": "subscribe_events", "event_type": evt})
                next_id += 1
            event_ids = set(range(1, next_id))
            cur_id: int | None = None
            pend: tuple[int, set[str], float] | None = None
            connected = False

            def subscribe(ids: set[str]) -> None:
                nonlocal next_id, pend
                if not ids:  # an empty list would mean "all entities" in HA
                    pend = (0, set(), time.monotonic())
                    return
                ws.send_json({"id": next_id, "type": "subscribe_entities", "entity_ids": sorted(ids)})
                pend = (next_id, set(ids), time.monotonic())
                next_id += 1

            def switch() -> None:
                """The pending subscription is complete: end the old one, keep only the wanted entities."""
                nonlocal cur_id, pend, next_id, connected
                if pend is None:
                    return
                pid, ids, _ = pend
                if cur_id is not None:
                    ws.send_json({"id": next_id, "type": "unsubscribe_events", "subscription": cur_id})
                    next_id += 1
                cur_id, pend = (pid or None), None
                want.current = ids
                cache.keep_only(ids)
                cache.ready = True
                if not connected:
                    connected = True
                    if on_connected:
                        on_connected()

            subscribe(want.force())
            ws.sock.settimeout(min(2.0, idle_seconds))
            quiet = time.monotonic()
            while not stop.is_set():
                if pend is not None and (pend[0] == 0 or time.monotonic() - pend[2] > 20):
                    if pend[0] == 0 or connected:
                        switch()  # an empty list, or a full answer that never came – go on with the new list
                    else:
                        raise HAError("no answer to subscribe_entities")
                if pend is None:
                    ids = want.due()
                    if ids is not None:
                        subscribe(ids)
                try:
                    msg = ws.recv_json()
                except TimeoutError:
                    if time.monotonic() - quiet >= idle_seconds:
                        ws.send_json({"id": next_id, "type": "ping"})  # keep the connection alive
                        next_id += 1
                        quiet = time.monotonic()
                    continue
                quiet = time.monotonic()
                self.meter.add("stream", getattr(ws, "last_size", 0))
                mid = msg.get("id")
                if msg.get("type") == "result":
                    if pend is not None and mid == pend[0] and not msg.get("success"):
                        raise HAError("subscribe_entities failed")
                    continue
                if msg.get("type") != "event":
                    continue
                ev = msg.get("event")
                if not isinstance(ev, dict):
                    continue
                if mid in event_ids:
                    if on_action and ev.get("event_type") in ACTION_EVENTS:
                        on_action(ev["event_type"], ev.get("data") if isinstance(ev.get("data"), dict) else {})
                    elif on_registry and ev.get("event_type") in REGISTRY_EVENTS:
                        on_registry(ev["event_type"], ev.get("data") if isinstance(ev.get("data"), dict) else {})
                    continue
                if mid != cur_id and (pend is None or mid != pend[0]):
                    continue  # an old subscription that is ending
                wanted = pend[1] if pend is not None and mid == pend[0] else want.current
                for eid, comp in (ev.get("a") or {}).items():
                    if eid not in wanted:
                        continue
                    kind = cache.add(eid, comp)
                    st = cache.get(eid) or {}
                    ts = _ts(st.get("last_changed"))
                    if kind == "seed":
                        if on_seed:
                            on_seed(eid, st.get("state"), ts)
                    elif kind == "change":
                        on_change(eid, st.get("state"), ts, origin=origin_of_ctx(st.get("context")), attrs=_identity(st.get("attributes")))
                for eid, d in (ev.get("c") or {}).items():
                    new = cache.diff(eid, d)
                    if new is not None:
                        on_change(eid, new.get("state"), _ts(new.get("last_changed")), origin=origin_of_ctx(new.get("context")), attrs=_identity(new.get("attributes")))
                for eid in ev.get("r") or []:
                    if cache.remove(eid):
                        on_change(eid, None, datetime.now(UTC), origin="device", attrs={})
                if pend is not None and mid == pend[0] and "a" in ev:
                    switch()
        finally:
            ws.close()

    def _ws_open(self) -> _SimpleWebSocket:
        ws = _SimpleWebSocket(self._ws_url(), self.timeout)
        try:
            if ws.recv_json().get("type") != "auth_required":
                raise HAError("Unexpected WebSocket greeting")
            ws.send_json({"type": "auth", "access_token": self._token})
            if ws.recv_json().get("type") != "auth_ok":
                raise HAError("WebSocket authentication failed")
        except BaseException:
            ws.close()
            raise
        return ws

    def bridge_info(self) -> dict:
        """0.25: ask the Bifrost Bridge integration for its version. Raises HAError(<HA error code>) when it fails,
        e.g. "unknown_command" (not installed), "not_loaded" (installed, not set up) or "unauthorized"."""
        ws = self._ws_open()
        try:
            ws.send_json({"id": 1, "type": "bifrost_bridge/info"})
            msg = ws.recv_json()
            if not msg.get("success"):
                raise HAError(str((msg.get("error") or {}).get("code") or "failed")[:40])
            res = msg.get("result")
            return res if isinstance(res, dict) else {}
        finally:
            ws.close()

    def stream_bridge(self, on_message, stop, on_connected=None, idle_seconds: float = 30, silence_s: float | None = None) -> None:  # noqa: ANN001
        """0.25: the Bifrost Bridge stream – a snapshot, then changes {scanners?, add?, remove?} – until stop is set.

        0.27.4: with silence_s, no message of the stream for that long raises HAError (a stream that went silent,
        e.g. after a reload of an old bridge, must not look connected forever)."""
        ws = self._ws_open()
        try:
            ws.send_json({"id": 1, "type": "bifrost_bridge/subscribe"})
            ws.sock.settimeout(idle_seconds)
            next_id = 2
            heard = time.monotonic()
            while not stop.is_set():
                try:
                    msg = ws.recv_json()
                except TimeoutError:
                    if silence_s and time.monotonic() - heard >= silence_s:
                        raise HAError(f"no data from the bridge for {int(silence_s)} s") from None
                    ws.send_json({"id": next_id, "type": "ping"})
                    next_id += 1
                    continue
                if msg.get("id") != 1:
                    continue
                heard = time.monotonic()
                if msg.get("type") == "result":
                    if not msg.get("success"):
                        raise HAError(str((msg.get("error") or {}).get("code") or "failed")[:40])
                    if on_connected:
                        on_connected()
                    continue
                ev = msg.get("event") if msg.get("type") == "event" else None
                if isinstance(ev, dict):
                    on_message(ev)
        finally:
            ws.close()

    def card_publish(self, payload: dict) -> None:
        """0.27: send map and/or live dots to the Bifrost Bridge for the dashboard card.

        Keeps one WebSocket open for it (only the card thread calls this). Raises HAError(<code>) on a failed answer."""
        ws = getattr(self, "_card_ws", None)
        if ws is None:
            ws = self._card_ws = self._ws_open()
            self._card_id = 0
        self._card_id += 1
        try:
            ws.send_json({"id": self._card_id, "type": "bifrost_bridge/card_publish", **payload})
            for _ in range(10):
                msg = ws.recv_json()
                if msg.get("id") == self._card_id:
                    break
            else:
                raise HAError("no_answer")
        except BaseException:
            self.card_close()
            raise
        if not msg.get("success"):
            raise HAError(str((msg.get("error") or {}).get("code") or "failed")[:40])

    def bridge_entities(self, payload: dict) -> dict:
        """0.27.1: send Bifrost's own entities (and entities to remove) to the Bifrost Bridge.

        One WebSocket stays open for it; a lock keeps the loop and the watchdog from writing at the same time."""
        lock = self.__dict__.setdefault("_ent_lock", threading.Lock())
        with lock:
            ws = getattr(self, "_ent_ws", None)
            if ws is None:
                ws = self._ent_ws = self._ws_open()
                self._ent_id = 0
            self._ent_id += 1
            try:
                ws.send_json({"id": self._ent_id, "type": "bifrost_bridge/entities", **payload})
                for _ in range(20):
                    msg = ws.recv_json()
                    if msg.get("id") == self._ent_id:
                        break
                else:
                    raise HAError("no_answer")
            except BaseException:
                self._ent_ws = None
                ws.close()
                raise
            if not msg.get("success"):
                raise HAError(str((msg.get("error") or {}).get("code") or "failed")[:40])
            res = msg.get("result")
            return res if isinstance(res, dict) else {}

    def card_close(self) -> None:
        ws, self._card_ws = getattr(self, "_card_ws", None), None
        if ws is not None:
            ws.close()

    def _ws_url(self) -> str:
        u = urllib.parse.urlparse(self.base_url)
        path = "/core/websocket" if os.environ.get("SUPERVISOR_TOKEN") and not os.environ.get("HA_URL") else "/api/websocket"
        if u.path and u.path not in ("/", "/core"):
            path = u.path.rstrip("/") + "/api/websocket"
        return urllib.parse.urlunparse((u.scheme, u.netloc, path, "", "", ""))


class _SimpleWebSocket:
    """Just enough RFC 6455 for request/response JSON over ws:// (local only)."""

    def __init__(self, url: str, timeout: float) -> None:
        u = urllib.parse.urlparse(url)
        if u.scheme != "http":
            raise HAError("Only local http WebSocket connections are supported")
        host, port = u.hostname or "localhost", u.port or 80
        self.sock = socket.create_connection((host, port), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        req = f"GET {u.path} HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
        self.sock.sendall(req.encode())
        head = b""
        while b"\r\n\r\n" not in head:
            chunk = self.sock.recv(1024)
            if not chunk:
                raise HAError("WebSocket handshake failed")
            head += chunk
        status, _, rest = head.partition(b"\r\n\r\n")
        if b" 101 " not in status.split(b"\r\n", 1)[0]:
            raise HAError("WebSocket upgrade refused")
        self._buf = rest
        self._in_frame = False

    def _read(self, n: int) -> bytes:
        while len(self._buf) < n:
            try:
                chunk = self.sock.recv(65536)
            except TimeoutError:
                if self._in_frame or self._buf:
                    raise HAError("WebSocket stalled in the middle of a message") from None
                raise
            if not chunk:
                raise HAError("WebSocket closed")
            self._buf += chunk
        data, self._buf = self._buf[:n], self._buf[n:]
        return data

    def send_json(self, obj: dict) -> None:
        self.sock.sendall(encode_frame(json.dumps(obj).encode()))

    def recv_json(self) -> dict:
        payload = b""
        while True:
            self._in_frame = bool(payload)
            b1, b2 = self._read(2)
            self._in_frame = True
            fin, opcode, length = b1 & 0x80, b1 & 0x0F, b2 & 0x7F
            if length == 126:
                length = struct.unpack(">H", self._read(2))[0]
            elif length == 127:
                length = struct.unpack(">Q", self._read(8))[0]
            if b2 & 0x80:
                raise HAError("Server frames must not be masked")
            if len(payload) + length > MAX_FRAME:
                raise HAError("WebSocket message too large")
            data = self._read(length)
            if opcode == 0x8:
                raise HAError("WebSocket closed by server")
            if opcode == 0x9:  # ping → pong
                self.sock.sendall(encode_frame(data, opcode=0xA))
                continue
            payload += data
            if fin:
                self._in_frame = False
                self.last_size = len(payload)  # 0.49: for the traffic meter
                return json.loads(payload)

    def close(self) -> None:
        try:
            self.sock.sendall(encode_frame(b"", opcode=0x8))
        except OSError:
            pass
        self.sock.close()


IDENTITY_ATTRS = ("changed_by", "user", "user_name", "username", "user_id", "code_slot_name", "code_name", "last_user", "name")


def identity_attrs(msg: dict) -> dict:
    """Only the few attributes that can say who unlocked (smart locks, keypads) – nothing else is kept."""
    attrs = (((msg.get("event") or {}).get("data") or {}).get("new_state") or {}).get("attributes") or {}
    return {k: str(attrs[k])[:40] for k in IDENTITY_ATTRS if attrs.get(k) not in (None, "")}


def _identity(attrs: dict | None) -> dict:
    attrs = attrs or {}
    return {k: str(attrs[k])[:40] for k in IDENTITY_ATTRS if attrs.get(k) not in (None, "")}


def _ts(raw: str | None) -> datetime:
    try:
        ts = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except ValueError:
        return datetime.now(UTC)
    return ts if ts.tzinfo else ts.replace(tzinfo=UTC)


def parse_state_changed(msg: dict) -> tuple[str, str | None, datetime] | None:
    """Extract (entity_id, new state, change time) from a state_changed event message."""
    if msg.get("type") != "event":
        return None
    data = (msg.get("event") or {}).get("data") or {}
    eid = data.get("entity_id")
    new = data.get("new_state") or {}
    if not isinstance(eid, str) or not eid:
        return None
    ts_raw = new.get("last_changed") or (msg.get("event") or {}).get("time_fired")
    try:
        ts = datetime.fromisoformat(str(ts_raw).replace("Z", "+00:00"))
    except ValueError:
        ts = datetime.now(UTC)
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=UTC)
    state = new.get("state") if new else None
    return eid, (str(state) if state is not None else None), ts


def encode_frame(payload: bytes, opcode: int = 0x1) -> bytes:
    """Encode one masked client frame (RFC 6455 §5.2)."""
    head = bytes([0x80 | opcode])
    n = len(payload)
    if n < 126:
        head += bytes([0x80 | n])
    elif n < 65536:
        head += bytes([0x80 | 126]) + struct.pack(">H", n)
    else:
        head += bytes([0x80 | 127]) + struct.pack(">Q", n)
    mask = os.urandom(4)
    return head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
