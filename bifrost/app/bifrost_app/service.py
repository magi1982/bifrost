"""Core loop: scan Home Assistant, classify entities, decide, publish."""

from __future__ import annotations

import base64
import json
import logging
import re
import statistics
import threading
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime, timedelta

from . import __version__, calwords, guard, i18n
from . import blefresh as _blefresh
from . import blemoves as _blemoves
from . import bridge as _bridge
from . import everyday as _everyday
from . import house as _house
from . import housemap as _housemap
from . import mapversions as _mv
from . import people as _people
from . import special as _special
from . import transitions as _transitions
from . import windowwatch as _ww
from .balance import signal as _signal
from .blehub import BleHub
from .brain import Brain
from .categories import CATEGORIES, STATUS_IGNORED, STATUS_INCLUDED, derive_role
from .classifier import Classification, EntityInfo, classify
from .engine import ARRIVING, AWAY, HOME, Decision, Settings, Signal, decide, parse_time
from .floorplan import validate_floorplan
from .ha_client import HAClient, HAError
from .housemap import clean as _clean_map
from .live import AUTOMATION, SCHEDULED, LiveBoard, NumericEvents, OriginLearner, classify_origin
from .mqtt import MQTTClient
from .optimize import suggestions as opt_suggestions
from .outlet import AVAIL, Outlet
from .people import is_room_source
from .people import public as person_public
from .preprocess import DuplicateDetector, Edge, EdgeFilter
from .routines import outcomes_from_decisions
from .store import Store

LOG = logging.getLogger(__name__)
POS_S = 2.0  # Bluetooth positions for the map are refreshed this often
REGISTRY_WAIT_S = 10  # 0.25.2: scan again this long after the last rename in HA
POS_FAST_S = 1.0  # 0.25: in "fast" the map follows within about 1–2 s
STATE_LABEL = {"home": "Home", "asleep": "Asleep", "leaving": "Leaving", "away": "Away", "arriving": "Arriving", "unknown": "Unknown"}


@dataclass
class ScannedEntity:
    info: EntityInfo
    guess: Classification
    status: str
    category: str | None
    role: str | None
    user_set: bool = False
    state: str | None = None
    new: bool = False  # found by a scan after the first one and not looked at yet

    def to_dict(self) -> dict:
        return {
            "entity_id": self.info.entity_id,
            "name": self.info.name or self.info.entity_id,
            "domain": self.info.domain,
            "area": self.info.area,
            "integration": self.info.integration,
            "device_class": self.info.device_class,
            "disabled": self.info.disabled,
            "disabled_by": self.info.disabled_by,
            "available": self.info.available,
            "state": self.state,
            "status": self.status,
            "category": self.category,
            "role": self.role,
            "confidence": round(self.guess.confidence * 100),
            "reasons": self.guess.reasons,
            "user_set": self.user_set,
            "new": self.new,
        }


@dataclass
class Snapshot:
    scanned_at: datetime | None = None
    entities: dict[str, ScannedEntity] = field(default_factory=dict)
    decision: Decision | None = None
    decided_at: datetime | None = None
    error: str | None = None
    error_since: datetime | None = None  # 0.24: Home Assistant not reachable since (e.g. while it restarts)


RECENT_CATEGORIES = ("motion", "openings", "manual", "media", "devices", "energy", "climate", "mode_home", "mode_away", "mode_learn", "access", "noise", "proof", "vehicles")
DEV_PUSH_KINDS = ("unexplained", "contradiction", "rare", "expected_missing")
DEV_PUSH_MAX = 5  # pushes for strange moments per day
RETRY_S = 10  # seconds between tries while Home Assistant does not answer
CATALOG_KINDS = ("motion", "openings", "access", "phones", "bluetooth", "light", "media", "air_water", "power", "calendars", "modes", "alarm", "cameras", "robots_cars")
_CAR_WORDS = ("car", "auto", "tesla", "vehicle", "fahrzeug")


def _pretty(name: str) -> str:
    """A readable name: the HA name, or – when there is none – the entity id without domain and underscores."""
    if "." in name and " " not in name and name.split(".", 1)[0].isidentifier():
        rest = name.split(".", 1)[1].replace("_", " ").strip()
        return rest[:1].upper() + rest[1:] if rest else name
    return name


def catalog_kind(info: EntityInfo, category: str | None, source_type: str | None = None) -> str | None:  # noqa: C901
    """Map an entity to a catalogue kind by HA standards only."""
    d, dc, eid = info.domain, (info.device_class or "").lower(), info.entity_id.lower()
    text = eid + " " + (info.name or "").lower()
    st = (source_type or "").lower()
    if d == "alarm_control_panel":
        return "alarm"
    if d in ("vacuum", "lawn_mower") or (d == "device_tracker" and any(w in text for w in _CAR_WORDS)):
        return "robots_cars"
    if d == "device_tracker":
        if st.startswith("bluetooth") or (info.integration or "") in ("private_ble_device", "ibeacon", "bluetooth_le_tracker"):
            return "bluetooth"
        return "phones"
    if d == "person":
        return "phones"
    if (info.integration or "") == "bermuda":
        return "bluetooth"
    if (
        "person" in eid
        and (d == "sensor" and (info.unit in (None, "", "people", "persons")) or (d == "binary_sensor" and dc in ("occupancy", "motion", "")))
        and any(w in (info.integration or "") for w in ("frigate", "unifiprotect", "reolink", "camera", "doods", "deepstack"))
    ):
        return "cameras"
    if d == "binary_sensor" and dc in ("motion", "occupancy", "presence"):
        return "motion"
    if d == "binary_sensor" and dc in ("door", "window", "garage_door", "opening"):
        return "openings"
    if d == "lock" or category == "access":
        return "access"
    if d in ("light",) or (d in ("switch", "event", "button") and category == "manual"):
        return "light"
    if d == "media_player":
        return "media"
    if d == "sensor" and (dc in ("carbon_dioxide", "humidity", "water", "volume_flow_rate") or (info.unit or "") in ("ppm", "L/min", "m³/h")):
        return "air_water"
    if d == "sensor" and dc in ("power", "energy"):
        return "power"
    if d == "calendar":
        return "calendars"
    if category in ("mode_home", "mode_away", "mode_learn"):
        return "modes"
    return None


def _is_number(v: str | None) -> bool:
    try:
        float(v or "x")
    except ValueError:
        return False
    return True


class BifrostService:
    def __init__(self, client: HAClient, store: Store, options: dict) -> None:
        self.client, self.store, self.options = client, store, options
        self.settings = Settings(
            int(options.get("phone_away_minutes", 10)),
            int(options.get("no_motion_minutes", 15)),
            guest_mode=store.get_value("guest_mode") == "on",
            use_learning=bool(options.get("use_learning", True)),
        )
        self._load_pets()
        self.windows = _ww.WindowWatch()
        self.moves = _blemoves.MoveWatch()
        self.ble_move_log: list[dict] = []
        self._bridge_kick = threading.Event()
        self._ble_home_until: dict[str, datetime] = {}
        self._polled: dict[str, str] = {}  # last polled state per signal – events while the live stream is down
        self._last_learn: datetime | None = None
        self.language = self._initial_language()
        self.live = LiveBoard()
        self.numeric = NumericEvents()
        self.origins = OriginLearner()
        try:
            self.origins.load(json.loads(store.get_value("origins") or "{}"))
        except ValueError:
            LOG.warning("Stored origin data unreadable – starting fresh")
        self.floors: dict[str, dict] = {}
        self.scanners: list[dict] = []
        self.out = Outlet(client, store, int(options.get("update_interval", 30)), __version__)
        self._last_ok: datetime | None = None
        self.ble = BleHub(store)
        self.machine = _transitions.StateMachine(store.get_obj("model", "transitions"))  # 0.26: state with a memory
        self.fresh = _blefresh.Freshness(store.get_obj("model", "blefresh"))  # 0.26: Bluetooth trackers by last seen
        self._ble_trackers: dict[str, dict] = {}
        self._fresh_prev: dict[str, str] = {}
        self._fresh_rows: dict[str, dict] = {}
        self._fresh_saved: datetime | None = None
        self._ble_rows: list[dict] = []
        self._ble_zones: list[dict] = []
        self.source_types: dict[str, str | None] = {}
        self._states: dict[str, dict] = {}
        self.snap = Snapshot()
        self._lock = threading.Lock()
        self._scan_requested = threading.Event()
        self._registry_timer: threading.Timer | None = None
        self._stop = threading.Event()
        # 0.4 live event stream
        self.edges = EdgeFilter()
        self.duplicates = DuplicateDetector()
        self.stream = {"connected": False, "events": 0, "since": None, "error": None}
        self._stream_lock = threading.Lock()
        self.brain = Brain(store, options)
        self.brain.inbox.on_new_deviation = self._dev_push  # 0.24: push for strange moments
        self.extra: dict = {}

    # --- scanning --------------------------------------------------------------
    def scan(self) -> None:
        """Read registries + states and classify every entity."""
        states = {s["entity_id"]: s for s in self.client.get_states()}
        try:
            reg = self.client.registries()
        except HAError as err:
            LOG.warning("Registries not available (%s) – using states only", err)
            reg = {"entities": [], "devices": [], "areas": [], "floors": []}
        areas = {a["area_id"]: a.get("name") for a in reg["areas"]}
        floors = {f["floor_id"]: f for f in reg.get("floors") or [] if f.get("floor_id")}
        area_floor: dict[str, dict] = {}
        for a in reg["areas"]:
            f = floors.get(a.get("floor_id") or "")
            if a.get("name"):
                area_floor[a["name"]] = {"floor": f.get("name") if f else None, "level": f.get("level") if f else None, "icon": a.get("icon")}
        devices = {d["id"]: d for d in reg["devices"] if d.get("id")}
        plats: dict[str, set[str]] = {}
        for e in reg["entities"]:
            if e.get("device_id"):
                plats.setdefault(e["device_id"], set()).add(e.get("platform") or "")
        scanners = _housemap.scanner_candidates(list(devices.values()), plats, areas)
        self._ble_trackers = {
            e["entity_id"]: _blefresh.sibling_sensors(e["entity_id"], reg["entities"], states)
            for e in reg["entities"]
            if e.get("entity_id") and _blefresh.is_ble_tracker(e["entity_id"], e.get("platform"), (states.get(e["entity_id"]) or {}).get("attributes"))
        }
        for eid, st in states.items():
            if eid not in self._ble_trackers and _blefresh.is_ble_tracker(eid, None, st.get("attributes")):
                self._ble_trackers[eid] = {"distance": [], "rssi": []}
        overrides = self.store.get_overrides()
        result: dict[str, ScannedEntity] = {}

        regs = {e["entity_id"]: e for e in reg["entities"]}
        for eid in sorted(set(states) | set(regs)):
            re0 = regs.get(eid, {})
            own_mqtt = re0.get("platform") == "mqtt" and str(re0.get("unique_id") or "").startswith("bifrost_")
            if own_mqtt or eid.startswith("sensor.bifrost_") or eid.startswith("binary_sensor.bifrost_"):
                continue  # never classify our own output
            st, re_ = states.get(eid, {}), regs.get(eid, {})
            attrs = st.get("attributes", {})
            dev = devices.get(re_.get("device_id") or "", {})
            area_id = re_.get("area_id") or dev.get("area_id")
            info = EntityInfo(
                entity_id=eid,
                name=attrs.get("friendly_name") or re_.get("name") or re_.get("original_name") or "",
                device_class=attrs.get("device_class") or re_.get("device_class") or re_.get("original_device_class"),
                area=areas.get(area_id) if area_id else None,
                integration=re_.get("platform"),
                unit=attrs.get("unit_of_measurement"),
                manufacturer=dev.get("manufacturer"),
                model=dev.get("model"),
                disabled=bool(re_.get("disabled_by")),
                disabled_by=re_.get("disabled_by"),
                available=st.get("state") not in (None, "unavailable"),
            )
            guess = classify(info)
            ov = overrides.get(eid)
            if ov:
                status, cat = self._migrate_override(eid, ov, guess)
                ent = ScannedEntity(info, guess, status, cat, None, True)
            else:
                ent = ScannedEntity(info, guess, guess.status, guess.category, None)
            ent.state = st.get("state")
            result[eid] = ent
        # ≤ 0.4.2: access entities were chosen in the People tab → now role Identity in Setup
        legacy = self.brain.people.access_entities()
        for eid in legacy:
            e = result.get(eid)
            if e is not None and not e.user_set:
                self.store.set_override(eid, STATUS_INCLUDED, "access", None)
                e.status, e.category, e.user_set = STATUS_INCLUDED, "access", True
        if legacy:
            self.store.set_value("access_entities", "[]")
        self._apply_roles(result)
        self._mark_new(result)
        with self._lock:
            self.snap.entities = result
            self.snap.scanned_at = datetime.now(UTC)
            self.floors = area_floor
            self.scanners = scanners
            self.ble.set_ha_names([d for d in devices.values() if not d.get("disabled_by")], areas)
            self.source_types = {k: (v.get("attributes") or {}).get("source_type") for k, v in states.items() if k.startswith("device_tracker.")}
        self.brain.set_meta(
            {
                eid: {
                    "name": e.info.name,
                    "category": e.category,
                    "device_class": e.info.device_class,
                    "area": e.info.area,
                    "integration": e.info.integration,
                    "role": e.role,
                    "unit": e.info.unit,
                    "source_type": (states.get(eid, {}).get("attributes") or {}).get("source_type"),
                }  # fmt: skip
                for eid, e in result.items()
                if e.status == STATUS_INCLUDED
            }
        )
        LOG.info("Scan finished: %d entities, %d used", len(result), sum(1 for e in result.values() if e.status == STATUS_INCLUDED))

    NOTIFY_RE = re.compile(r"^[a-z0-9_]{1,80}$")

    def _mark_new(self, result: dict[str, ScannedEntity]) -> None:
        """Entities that appeared since the last scan are "new" until the owner has looked at them.

        The very first scan only remembers everything (nothing is new then). New relevant entities are
        announced once through the chosen notify service, so new sensors are never overlooked.
        """
        seen = self.store.get_obj("entities", "seen") or {}
        known: dict[str, dict] = seen.get("ids") or {}
        now = datetime.now(UTC).isoformat()
        first = not seen.get("first_scan")
        fresh = []
        for eid, e in result.items():
            if eid not in known:
                known[eid] = {"first": now, "ack": first}
                if not first and not e.info.disabled and e.status != STATUS_IGNORED:
                    fresh.append(e)
            # only what is worth a look counts as new – the same rule as the notification (not disabled, not ignored)
            e.new = not known[eid].get("ack", True) and not e.info.disabled and e.status != STATUS_IGNORED
        self.store.put_obj("entities", "seen", {"first_scan": seen.get("first_scan") or now, "ids": known})
        new_ids = sorted(eid for eid, e in result.items() if e.new)
        if new_ids:
            LOG.info("New entities waiting for a look in Setup: %s", ", ".join(new_ids[:20]) + (f" (+{len(new_ids) - 20})" if len(new_ids) > 20 else ""))
        if fresh:
            names = ", ".join((e.info.name or e.info.entity_id) for e in fresh[:5]) + (f" (+{len(fresh) - 5})" if len(fresh) > 5 else "")
            self.send_notification(self._new_text(len(fresh), names))

    def _new_text(self, n: int, names: str) -> str:
        if self.language == "de":
            return f"{n} neue Sensoren gefunden: {names}. Im Setup unter „Neu“ anschauen."
        return f"{n} new sensors found: {names}. Have a look in Setup under “New”."

    def mark_seen(self, entity_id: object) -> dict:
        """The owner looked at a new entity (or at all of them with entity_id None)."""
        if entity_id is not None and (not isinstance(entity_id, str) or not re.match(r"^[a-z_]+\.[a-z0-9_]{1,200}$", entity_id)):
            raise ValueError("invalid entity_id")
        seen = self.store.get_obj("entities", "seen") or {"ids": {}}
        n = 0
        for eid, v in (seen.get("ids") or {}).items():
            if (entity_id is None or eid == entity_id) and not v.get("ack"):
                v["ack"] = True
                n += 1
        self.store.put_obj("entities", "seen", seen)
        with self._lock:
            for eid, e in self.snap.entities.items():
                if entity_id is None or eid == entity_id:
                    e.new = False
        return {"seen": n}

    def notify_view(self) -> dict:
        try:
            targets = self.client.notify_services()
        except Exception:  # noqa: BLE001 – no notify services is fine
            targets = []
        return {"targets": targets, "current": self.store.get_value("notify_target") or "", "deviations": self.store.get_value("dev_push") != "off", "dev_max": DEV_PUSH_MAX}

    def set_dev_push(self, on: object) -> dict:
        """Push for strange moments (deviations) – a setting, on by default."""
        if not isinstance(on, bool):
            raise ValueError("on: true/false")
        self.store.set_value("dev_push", "on" if on else "off")
        return {"deviations": on}

    def _dev_push(self, d: dict) -> None:
        """A new deviation that nobody explained yet: a short push. Important kinds always, the others not at night;
        at most DEV_PUSH_MAX a day. Never for what Bifrost itself caused (echo) – those are not deviations."""
        if self.store.get_value("dev_push") == "off" or d.get("kind") not in DEV_PUSH_KINDS:
            return
        now = datetime.now(UTC)
        local = now.astimezone()
        if d["kind"] in ("rare", "expected_missing") and (local.hour >= 22 or local.hour < 7):
            return  # not important enough to wake anybody
        day = local.date().isoformat()
        cnt = self.store.get_obj("dev_push", day) or {"n": 0}
        if cnt["n"] >= DEV_PUSH_MAX:
            return
        f = d.get("facts") or {}
        names = self._names()
        what = names.get(f.get("sensor") or f.get("door") or f.get("routine") or "", f.get("sensor") or f.get("door") or "")
        at = local.strftime("%H:%M")
        de = {
            "unexplained": f"Ungewöhnlich: {what} um {at} – das passt zu keinem bekannten Muster.",
            "contradiction": f"Widerspruch: Bewegung bei {what} um {at}, obwohl alle weg sind und niemand hereinkam.",
            "rare": f"Selten: {what} um {at} – zu dieser Zeit sonst fast nie.",
            "expected_missing": f"Heute fehlt etwas, das sonst um diese Zeit passiert ({what}).",
        }
        en = {
            "unexplained": f"Unusual: {what} at {at} – it fits no known pattern.",
            "contradiction": f"Contradiction: motion at {what} at {at} although everyone is away and nobody came in.",
            "rare": f"Rare: {what} at {at} – hardly ever at this time.",
            "expected_missing": f"Something that usually happens at this time is missing today ({what}).",
        }
        if self.send_notification((de if self.language == "de" else en)[d["kind"]]):
            self.store.put_obj("dev_push", day, {"n": cnt["n"] + 1})

    def set_notify(self, target: object) -> dict:
        if target in ("", None):
            self.store.set_value("notify_target", "")
            return {"current": ""}
        if not isinstance(target, str) or not self.NOTIFY_RE.match(target) or target not in self.notify_view()["targets"]:
            raise ValueError("unknown notify service")
        self.store.set_value("notify_target", target)
        return {"current": target}

    def send_notification(self, message: str, test: bool = False) -> bool:
        target = self.store.get_value("notify_target") or ""
        if not target:
            return False
        try:
            self.client.notify(target, "Bifrost", message)
            return True
        except Exception as err:  # noqa: BLE001 – a failed push must never stop scanning
            LOG.warning("Notification failed: %s", type(err).__name__)
            if test:
                raise ValueError("notification failed") from None
            return False

    def test_notification(self) -> dict:
        msg = "Test von Bifrost ✓" if self.language == "de" else "Test from Bifrost ✓"
        if not self.store.get_value("notify_target"):
            raise ValueError("no notify service chosen")
        return {"sent": self.send_notification(msg, test=True)}

    def _migrate_override(self, eid: str, ov: dict, guess: Classification) -> tuple[str, str | None]:
        """≤ 0.5: users set roles. 0.6 has no roles – they become categories or "off"."""
        status, cat, role = ov["status"], ov["category"] or guess.category, ov.get("role")
        new_status, new_cat = status, cat
        if role == "Noise" and status == STATUS_INCLUDED:
            new_status = STATUS_IGNORED
        if role == "Identity":
            new_cat = "access"
        elif role == "Blocker" or (cat == "modes" and role != "Context"):
            new_cat = "mode_home"
        elif cat == "modes":
            new_cat = "mode_away"
        if role is not None or (new_status, new_cat) != (status, cat):
            self.store.set_override(eid, new_status, new_cat, None)
        return new_status, new_cat

    def _apply_roles(self, entities: dict | None = None) -> None:
        """The engine still thinks in roles – they are derived, never set by the user."""
        learned = ((self.brain.detector.model or {}).get("roles") or {}) if hasattr(self, "brain") else {}
        ents = entities if entities is not None else self.snap.entities
        for eid, e in ents.items():
            e.role = derive_role(e.category, e.guess.category, e.guess.role, (learned.get(eid) or {}).get("role"))

    def request_scan(self) -> None:
        self._scan_requested.set()

    # --- deciding ----------------------------------------------------------------
    def evaluate(self) -> Decision:
        now = datetime.now(UTC)
        states = {s["entity_id"]: s for s in self.client.get_states()}
        self._states = states
        try:
            states, foreign = self._ble_fresh(states, now)
        except Exception:  # noqa: BLE001 – freshness is a correction; without it HA's tracker states stay
            LOG.exception("Bluetooth freshness failed")
            foreign = set()
        signals: list[Signal] = []
        with self._lock:
            ents = list(self.snap.entities.values())
        for e in ents:
            st = states.get(e.info.entity_id)
            e.state = st.get("state") if st else None
            if e.status != STATUS_INCLUDED or not e.category or not e.role or e.info.entity_id in self.brain.echo_ids:
                continue
            if e.info.entity_id in foreign:
                continue  # 0.26: a neighbour's or foreign Bluetooth device never counts for presence
            if not st or not isinstance(st.get("state"), str):
                # Entity vanished or returned garbage: treat as unavailable so data health drops (fail closed)
                signals.append(Signal(e.info.entity_id, e.info.name or e.info.entity_id, e.category, e.role, "unavailable", now))
                continue
            signals.append(Signal(e.info.entity_id, e.info.name or e.info.entity_id, e.category, e.role, st["state"][:255], parse_time(st.get("last_changed"), now)))
        unreliable = self.brain.unreliable() if self.settings.use_learning else set()
        automated = self.live.automated(timedelta(hours=24), now)
        self._special_now(states, now)
        d = decide(signals, self.settings, now, unreliable, automated)
        try:
            self._add_context(d, states, now)
        except Exception:  # noqa: BLE001 – context is optional
            LOG.exception("Pattern/calendar context failed")
        try:
            d, self.extra = self.brain.tick(d, states, now, self.settings.guest_mode)
        except Exception:  # noqa: BLE001 – the guard failed: never fall back to an unchecked "empty"
            LOG.exception("Guard/recognition step failed")
            d, checks = guard.failed(d)
            self.extra = {"checks": checks}
        try:
            d, change = self.machine.apply(d, now)
            if change:
                self.store.put_obj("model", "transitions", self.machine.dump())
        except Exception:  # noqa: BLE001 – the memory is a bonus; the checked decision stays
            LOG.exception("State machine failed")
        if not self.store.get_value("first_decision"):
            self.store.set_value("first_decision", now.isoformat())
        if not self.stream["connected"]:
            self._record_polled(signals, now)
        with self._lock:
            changed = not self.snap.decision or self.snap.decision.state != d.state
            self.snap.decision, self.snap.decided_at, self.snap.error, self.snap.error_since = d, now, None, None
        if changed or now.minute % 15 == 0:
            self.store.add_decision(now, d.state, d.confidence, d.reasons)
        if self.options.get("publish_entities", True):
            self.publish(d)
            self.publish_extra(d, signals, now)
            self.publish_pattern_entities(now)
        try:
            self._ble_tick(states)
        except Exception as err:  # noqa: BLE001 – Bluetooth is a bonus, never break the decision
            LOG.exception("Bluetooth evaluation failed")
            self.ble.status["pos_error"] = f"{type(err).__name__}: {err}"[:120]
        self.out.ok()
        self._last_ok = datetime.now(UTC)
        return d

    # --- Bluetooth trackers by last seen (0.26) ---------------------------------------------------
    def _ble_cfg(self) -> dict[str, dict]:
        return self.store.get_obj("model", "blefresh_cfg") or {}

    def _bridge_seen(self, eid: str, attrs: dict) -> tuple[datetime, str] | None:
        """Last advertisement of this tracker's device in the Bifrost Bridge stream (beacon id or resolved IRK)."""
        bid = _blefresh.beacon_id(attrs)
        tr = self.ble.tracker
        best = None
        for d in list(tr.devices.values()):
            if d.irk != eid and not (bid and d.beacon == bid):
                continue
            if best is None or d.last > best.last:
                best = d
        if best is None:
            return None
        src = max(best.seen, key=best.seen.get) if best.seen else ""
        name = (tr.sources.get(src) or {}).get("name") or src
        return datetime.fromtimestamp(best.last, UTC), str(name)[:80]

    def _ble_fresh(self, states: dict[str, dict], now: datetime) -> tuple[dict[str, dict], set[str]]:
        """Replace the state of Bluetooth trackers by what "last seen" says; returns (states, foreign trackers)."""
        if not self._ble_trackers:
            return states, set()
        cfg, owners = self._ble_cfg(), self._person_of()
        out, foreign = dict(states), set()
        inc = self._included()
        for eid, sib in self._ble_trackers.items():
            st = states.get(eid)
            if st is None:
                continue
            c = cfg.get(eid) or {}
            timeout = int(c.get("timeout", _blefresh.DEFAULT_TIMEOUT))
            self.fresh.observe(eid, states, sib, self._bridge_seen(eid, st.get("attributes") or {}), now, timeout)
            v = self.fresh.verdict(eid, now, timeout, c.get("mark", "auto"), assigned=eid in owners)
            self._fresh_rows[eid] = v
            if v["state"] == _blefresh.FOREIGN:
                foreign.add(eid)
                continue
            new = _blefresh.presence_state(v)
            if new is None:
                continue
            if new != (st.get("state") or ""):
                attrs = {**(st.get("attributes") or {}), "bifrost_freshness": v["state"]}
                out[eid] = {**st, "state": new, "last_changed": v["last_seen"] or st.get("last_changed"), "attributes": attrs}
            prev = self._fresh_prev.get(eid)
            self._fresh_prev[eid] = new
            if prev is not None and prev != new and eid in inc:
                ts = parse_time(v["last_seen"], now) if new == "not_home" and v["last_seen"] else now
                kind = "home" if new == "home" else "away"
                ent = inc[eid]
                self.store.add_event(ts, eid, ent.info.name or eid, ent.category or "", ent.role or "", new, kind=kind)
                try:
                    self.brain.on_edge({"ts": ts, "entity_id": eid, "kind": kind, "state": new})
                except Exception:  # noqa: BLE001 – recognition must never break the decision
                    LOG.exception("Brain could not process a Bluetooth freshness change")
        if self._fresh_saved is None or now - self._fresh_saved >= timedelta(minutes=15):
            self._fresh_saved = now
            self.store.put_obj("model", "blefresh", self.fresh.dump())
        return out, foreign

    def ble_trackers_view(self) -> dict:
        """Setup: every Bluetooth tracker with last seen, distance, gateway, class and its setting."""
        cfg, owners = self._ble_cfg(), self._person_of()
        with self._lock:
            ents = dict(self.snap.entities)
        rows = []
        for eid in sorted(self._ble_trackers):
            v = self._fresh_rows.get(eid) or {}
            e = ents.get(eid)
            c = cfg.get(eid) or {}
            rows.append(
                {
                    "entity_id": eid,
                    "name": (e.info.name if e else "") or eid,
                    "included": bool(e and e.status == STATUS_INCLUDED),
                    "owner": owners.get(eid),
                    "state": v.get("state", "unknown"),
                    "why": v.get("why"),
                    "class": v.get("class", "unclear"),
                    "class_why": v.get("class_why"),
                    "ago_s": v.get("ago_s"),
                    "distance": v.get("distance"),
                    "source": v.get("source", ""),
                    "timeout": int(c.get("timeout", _blefresh.DEFAULT_TIMEOUT)),
                    "mark": c.get("mark", "auto"),
                    "ha_state": (self._states.get(eid) or {}).get("state"),
                }
            )
        return {"trackers": rows, "default_timeout": _blefresh.DEFAULT_TIMEOUT, "min": _blefresh.MIN_TIMEOUT, "max": _blefresh.MAX_TIMEOUT}

    def set_ble_tracker(self, body: object) -> dict:
        eid, change = _blefresh.validate_setting(body)
        if eid not in self._ble_trackers:
            raise ValueError("unknown Bluetooth tracker")
        cfg = self._ble_cfg()
        cfg[eid] = {**(cfg.get(eid) or {}), **change}
        self.store.put_obj("model", "blefresh_cfg", cfg)
        return {"entity_id": eid, **cfg[eid]}

    def _record_polled(self, signals: list[Signal], now: datetime) -> None:
        """Without the live stream: record state changes seen by polling, so hindsight still has events."""
        for s in signals:
            prev = self._polled.get(s.entity_id)
            if prev is not None and prev != s.state:
                kind = "on" if s.active else "off"
                if s.entity_id.startswith(("device_tracker.", "person.")):
                    kind = "home" if s.active else "away"
                self.store.add_event(now, s.entity_id, s.name, s.category, s.role, s.state, kind=kind)
            self._polled[s.entity_id] = s.state

    def publish(self, d: Decision) -> None:
        """Expose Bifrost's result as Home Assistant entities."""
        common = {"attribution": "Bifrost (shadow mode)" if self.options.get("shadow_mode", True) else "Bifrost"}
        try:
            self.out.set_state(
                "sensor.bifrost_home_status",
                d.state,
                {
                    **common,
                    "friendly_name": "Bifrost home status",
                    "icon": "mdi:home-account",
                    "label": STATE_LABEL.get(d.state, d.state),
                    "confidence": d.confidence,
                    "reasons": [self.tr(r) for r in d.reasons],
                    "people_home": d.people_home,
                    "data_health": d.data_health,
                },
            )
            self.out.set_state(
                "binary_sensor.bifrost_house_empty",
                "on" if d.house_empty else "off",
                {
                    **common,
                    "friendly_name": "Bifrost house empty",
                    "device_class": "occupancy",
                    "icon": "mdi:home-export-outline",
                },
            )
            self.out.set_state(
                "sensor.bifrost_confidence",
                str(d.confidence),
                {
                    **common,
                    "friendly_name": "Bifrost confidence",
                    "unit_of_measurement": "%",
                    "state_class": "measurement",
                    "icon": "mdi:gauge",
                },
            )
            self.out.set_state(
                "sensor.bifrost_reason",
                self.tr(d.reasons[0] if d.reasons else "")[:250],
                {
                    **common,
                    "friendly_name": "Bifrost reason",
                    "all_reasons": d.reasons,
                    "icon": "mdi:comment-text-outline",
                },
            )
            self.out.set_state(
                "sensor.bifrost_data_health",
                str(d.data_health),
                {
                    **common,
                    "friendly_name": "Bifrost data health",
                    "unit_of_measurement": "%",
                    "state_class": "measurement",
                    "icon": "mdi:heart-pulse",
                },
            )
        except HAError as err:
            LOG.warning("Publishing entities failed: %s", err)

    def expected_return(self, now: datetime) -> datetime | None:
        """Typical return time on this weekday, learned from the last 8 weeks of decisions."""
        hist = self.store.decisions_since(now - timedelta(days=56))
        times: list[int] = []
        prev = None
        for h in hist:
            if prev == AWAY and h["state"] in (HOME, ARRIVING):
                t = parse_time(h["ts"], now)
                if t.weekday() == now.weekday():
                    times.append(t.hour * 60 + t.minute)
            prev = h["state"]
        later = [m for m in times if m > now.hour * 60 + now.minute]
        if len(times) < 2 or not later:
            return None
        m = int(statistics.median(later))
        return now.replace(hour=m // 60, minute=m % 60, second=0, microsecond=0)

    def publish_extra(self, d: Decision, signals: list[Signal], now: datetime) -> None:
        """v0.2 entities: expected return, anomaly, guest mode, one sensor per person."""
        common = {"attribution": "Bifrost"}
        try:
            ret = self.expected_return(now) if d.state == AWAY else None
            self.out.set_state(
                "sensor.bifrost_expected_return",
                ret.isoformat() if ret else "unknown",
                {
                    **common,
                    "friendly_name": "Bifrost expected return",
                    "device_class": "timestamp",
                    "icon": "mdi:home-clock",
                },
            )
            self.out.set_state(
                "binary_sensor.bifrost_anomaly",
                "on" if d.anomaly else "off",
                {
                    **common,
                    "friendly_name": "Bifrost anomaly",
                    "icon": "mdi:alert-decagram",
                    "description": "Activity while every tracked phone is away – a guest, a person without phone, or something unusual",
                },
            )
            self.out.set_state(
                "binary_sensor.bifrost_guest_mode",
                "on" if self.settings.guest_mode else "off",
                {
                    **common,
                    "friendly_name": "Bifrost guest mode",
                    "icon": "mdi:account-multiple",
                },
            )
            ex = self.extra or {}
            sus = ex.get("suspicion")
            self.out.set_state(
                "binary_sensor.bifrost_suspicious_entry",
                "on" if (sus and int(self.options.get("suspicious_entry_level", 2)) >= 2) or self.moves.suspicion else "off",
                {
                    **common,
                    "friendly_name": "Bifrost suspicious entry",
                    "device_class": "safety",
                    "icon": "mdi:shield-alert",
                    "door": (sus or {}).get("door"),
                    **({"source": "bluetooth", "device": self.moves.suspicion.get("name"), "room": self.moves.suspicion.get("room")} if self.moves.suspicion and not sus else {}),
                },
            )
            q = ex.get("questions") or {}
            self.out.set_state(
                "sensor.bifrost_open_questions",
                str(q.get("question", 0) + q.get("suggestion", 0)),
                {**common, "friendly_name": "Bifrost open questions", "icon": "mdi:help-circle-outline", "questions": q.get("question", 0), "suggestions": q.get("suggestion", 0)},
            )
            sc = (self.brain.hind or {}).get("score") or {}
            if sc.get("right_pct") is not None:
                m = sc.get("minutes") or {}
                self.out.set_state(
                    "sensor.bifrost_score_24h",
                    str(sc["right_pct"]),
                    {
                        **common,
                        "friendly_name": "Bifrost right in the last 24 h",
                        "unit_of_measurement": "%",
                        "icon": "mdi:check-decagram",
                        "wrong_empty_min": m.get("wrong_empty", 0),
                        "wrong_home_min": m.get("wrong_home", 0),
                        "unclear_min": m.get("unclear", 0),
                        "no_truth_min": m.get("no_truth", 0),
                        "period_end": sc.get("to"),
                    },
                )
            self.out.set_state(
                "sensor.bifrost_unknown_people",
                str(ex.get("unknown_min", 0)),
                {**common, "friendly_name": "Bifrost unknown people (at least)", "icon": "mdi:account-question"},
            )
            for row in (ex.get("ledger") or {}).get("people", []):
                if self.options.get("person_entities", True):
                    self.out.set_state(
                        f"sensor.bifrost_person_{row['id']}",
                        row["state"],
                        {**common, "friendly_name": f"Bifrost {row['name']}", "icon": "mdi:account", "reason": row["reason"], "strength": row.get("strength")},
                    )
            bal = self.brain.balance_view(now, d.data_health, self._departures(now))
            pr = ex.get("probabilities") or {}
            for k in ("home", "asleep", "away"):
                if k in pr:
                    self.out.set_state(
                        f"sensor.bifrost_p_{k}",
                        str(pr[k]),
                        {**common, "friendly_name": f"Bifrost probability {k}", "unit_of_measurement": "%", "state_class": "measurement", "icon": "mdi:percent", "source": pr.get("source")},
                    )
            checks = ex.get("checks") or []
            guard_ok = bool(checks) and all(c["ok"] for c in checks)  # no checks = the guard did not run = not ok
            self.out.set_state(
                "binary_sensor.bifrost_empty_confirmed",
                "on" if _signal(bal["signal_option"], bal["gate"]["passed"], d.state, d.confidence, guard_ok) else "off",
                {**common, "friendly_name": "Bifrost house empty confirmed", "icon": "mdi:shield-home", "gate_passed": bal["gate"]["passed"], "option": bal["signal_option"]},
            )
            for s in signals:
                if s.entity_id.startswith("person.") and s.available:
                    obj = re.sub(r"[^a-z0-9_]", "_", s.entity_id.split(".", 1)[1])[:60]
                    self.out.set_state(
                        f"sensor.bifrost_person_{obj}",
                        "home" if s.active else "away",
                        {
                            **common,
                            "friendly_name": f"Bifrost {s.name}",
                            "icon": "mdi:account",
                            "since": s.last_changed.isoformat(),
                        },
                    )
        except HAError as err:
            LOG.warning("Publishing extra entities failed: %s", err)

    # --- v0.3 patterns and calendars --------------------------------------------
    def _names(self) -> dict[str, str]:
        with self._lock:
            return {e.info.entity_id: e.info.name or e.info.entity_id for e in self.snap.entities.values()}

    def learn_job(self, now: datetime) -> None:
        """Mine patterns and learn calendars (every few hours). Never raises."""
        self._last_learn = now
        cal_entries: dict[str, list[dict]] = {}
        if self.options.get("learn_calendars", True):
            try:
                start, end = calwords.window(now, days=56)
                with self._lock:
                    cids = [e.info.entity_id for e in self.snap.entities.values() if e.info.domain == "calendar" and e.status == STATUS_INCLUDED]
                stats: dict[str, dict] = {}
                counts: dict[str, int] = {}
                for cid in cids:
                    try:
                        cal_entries[cid] = self.client.get_calendar(cid, start.isoformat(), end.isoformat())
                        stats[cid] = {"entries": len(cal_entries[cid]), "ok": True}
                        for e in cal_entries[cid]:
                            for w in set(calwords.words(str(e.get("summary") or ""))):
                                counts[w] = counts.get(w, 0) + 1
                    except Exception:  # noqa: BLE001 – one broken calendar must not stop the others
                        stats[cid] = {"entries": 0, "ok": False}
                        LOG.warning("Reading calendar %s failed", cid)
                # diagnostics for the UI: how much was read, which words are almost learned (words only, never titles)
                almost = sorted(((n, w) for w, n in counts.items() if n < calwords.MIN_WORD), reverse=True)[:8]
                self.store.put_obj("model", "calread", {"at": now.isoformat(), "calendars": stats, "almost": [[w, n] for n, w in almost]})
            except Exception:  # noqa: BLE001
                LOG.exception("Reading calendars failed")
        try:
            with self._lock:
                current = {k: e.state for k, e in self.snap.entities.items()}
            res = self.brain.learn(now, cal_entries, self.duplicates.candidates(), current)
            with self._lock:
                self._apply_roles()  # learned entrances change which doors trigger a check
            LOG.info("Recognition learned: %s", res)
        except Exception:  # noqa: BLE001
            LOG.exception("Recognition learning failed")
        try:
            evs = self.store.events_since(now - timedelta(days=_everyday.DAYS), limit=120000)
            model = _everyday.mine(evs, self._area_of(), now)
            self.store.put_obj("model", "everyday", model)
            LOG.info("Everyday life: %d patterns from %d days", len(model["patterns"]), model["days"])
        except Exception:  # noqa: BLE001
            LOG.exception("Everyday life learning failed")

    def _add_context(self, d: Decision, states: dict, now: datetime) -> None:
        """Add calendar hints to the reasons (context only – never changes the state)."""
        if self.options.get("learn_calendars", True):
            active = [str((st.get("attributes") or {}).get("message", "")) for eid, st in states.items() if eid.startswith("calendar.") and st.get("state") == "on"]
            d.reasons.extend(calwords.hints(active, self.brain.words))

    def calendars_view(self) -> dict:
        """Calendar words Bifrost learned (only words and counters, never titles)."""
        names = self._names()
        with self._lock:
            used = [e.info.entity_id for e in self.snap.entities.values() if e.info.domain == "calendar" and e.status == STATUS_INCLUDED]
        words = self.brain.words.get("words", {})
        read = self.store.get_obj("model", "calread") or {}
        return {
            "read": {"at": read.get("at"), "calendars": [{"name": names.get(c, c), **v} for c, v in (read.get("calendars") or {}).items()], "almost": read.get("almost", [])},
            "next_learn": (self._last_learn + timedelta(hours=6)).isoformat() if self._last_learn else None,
            "hindsight_empty_h": ((self.brain.hind or {}).get("stats") or {}).get("empty_h"),
            "used": [{"entity_id": c, "name": names.get(c, c)} for c in used],
            "enabled": bool(self.options.get("learn_calendars", True)),
            "min_word": calwords.MIN_WORD,
            "words": [{"word": w, **v, "calendars": [names.get(c, c) for c in v.get("calendars", [])]} for w, v in words.items()],
        }

    def _initial_language(self) -> str:
        """Stored choice, otherwise the Home Assistant language on first start."""
        stored = self.store.get_value("language")
        if stored in i18n.LANGUAGES:
            return stored
        try:
            cfg = self.client.get_config()
            lang = i18n.normalize(cfg.get("language") if isinstance(cfg, dict) else None)
        except Exception as err:  # noqa: BLE001
            LOG.info("Home Assistant language not available (%s) – using English", err)
            lang = "en"
        self.store.set_value("language", lang)
        return lang

    def set_language(self, lang: str) -> dict:
        if lang not in i18n.LANGUAGES:
            raise ValueError("language must be de or en")
        self.store.set_value("language", lang)
        self.language = lang
        return {"language": lang}

    def i18n_view(self) -> dict:
        return {"language": self.language, "de": i18n.DE}

    def tr(self, text: str) -> str:
        return i18n.tr(text, self.language)

    PETS = ("none", "cat", "dog", "other")

    def _load_pets(self) -> None:
        try:
            v = json.loads(self.store.get_value("pets") or "{}")
        except ValueError:
            v = {}
        kind = v.get("kind") if isinstance(v, dict) and v.get("kind") in self.PETS else "none"
        free = [x for x in (v.get("pet_free") or []) if isinstance(x, str)] if isinstance(v, dict) else []
        self.settings.pets, self.settings.pet_free = kind, frozenset(free[:500])

    def pets_view(self) -> dict:
        marks = self.store.get_obj("pets", "marks") or {}
        return {"kind": self.settings.pets, "pet_free": sorted(self.settings.pet_free), "marks": marks}

    def set_pets(self, body: object) -> dict:
        """{kind} and/or {entity_id, reach: true/false} – whether pets reach a motion sensor."""
        if not isinstance(body, dict):
            raise ValueError("expected an object")
        free = set(self.settings.pet_free)
        kind = self.settings.pets
        if "kind" in body:
            if body["kind"] not in self.PETS:
                raise ValueError("kind: none, cat, dog or other")
            kind = body["kind"]
        if "entity_id" in body:
            eid = body.get("entity_id")
            if not isinstance(eid, str) or not re.match(r"^binary_sensor\.[a-z0-9_]{1,200}$", eid) or not isinstance(body.get("reach"), bool):
                raise ValueError("expected {entity_id: binary_sensor…, reach: true/false}")
            (free.discard if body["reach"] else free.add)(eid)
        self.store.set_value("pets", json.dumps({"kind": kind, "pet_free": sorted(free)[:500]}))
        self._load_pets()
        return self.pets_view()

    def mark_pet(self) -> dict:
        """The 🐾 after "That's wrong": the motion that fooled Bifrost was a pet – the motion sensors of the last
        15 minutes get the blame of the last correction (they learn faster) and a pet mark."""
        now = datetime.now(UTC)
        since = now - timedelta(minutes=15)
        sensors = sorted(
            {
                e["entity_id"]
                for e in self.store.events_since(since, limit=2000)
                if e.get("kind") == "on" and (self.brain.meta.get(e["entity_id"]) or {}).get("category") == "motion" and e["entity_id"] not in self.settings.pet_free
            }
        )[:10]
        res = self.brain.mark_pet(sensors, now)
        if res.get("marked"):
            marks = self.store.get_obj("pets", "marks") or {}
            for s in sensors:
                marks[s] = int(marks.get(s, 0)) + 1
            self.store.put_obj("pets", "marks", marks)
        return {**res, "sensors": sensors}

    # --- noise sources and proofs (0.24) ---------------------------------------------------------------
    def _special_now(self, states: dict[str, dict], now: datetime) -> None:
        """Which noise sources run right now (and the sensors they trigger), and which proof is in its proving state."""
        with self._lock:
            ents = {k: e for k, e in self.snap.entities.items() if e.status == STATUS_INCLUDED}
        running = [k for k, e in ents.items() if e.category == "noise" and _special.is_active((states.get(k) or {}).get("state"))]
        mask: set[str] = set()
        for k in running:
            mask |= set(self.brain.noise_mask.get(k, []))
        self.settings.noise_active = bool(running)
        self.settings.noise_mask = frozenset(mask)
        self.settings.proof = None
        for p in self.store.list_objs("proof"):
            e = ents.get(p.get("entity_id", ""))
            st = states.get(p.get("entity_id", "")) or {}
            if e is None or e.category != "proof" or p["entity_id"] in self.brain.echo_ids or str(st.get("state")) != p.get("state"):
                continue
            self.settings.proof = {"name": e.info.name or p["entity_id"], "means": p["means"], "since": parse_time(st.get("last_changed"), now)}
            if p["means"] == "away":
                break  # an "away" proof is the one that matters for the decision

    def set_proof(self, body: object) -> dict:
        """{entity_id, state, means} – the owner says which state of this signal proves away or home (state None: remove)."""
        with self._lock:
            known = {k for k, e in self.snap.entities.items() if e.category == "proof"}
        eid, state, means = _special.validate_proof(body, known)
        if state is None:
            self.store.del_obj("proof", eid)
            return {"entity_id": eid, "state": None}
        self.store.put_obj("proof", eid, {"entity_id": eid, "state": state, "means": means})
        return {"entity_id": eid, "state": state, "means": means}

    def proof_options(self, eid: str) -> list[str]:
        st = (getattr(self, "_states", {}) or {}).get(eid) or {}
        opts = (st.get("attributes") or {}).get("options")
        if isinstance(opts, list) and opts:
            return [str(o)[:64] for o in opts[:30]]
        dom = eid.split(".", 1)[0]
        if dom == "lock":
            return ["locked", "unlocked"]
        if dom == "alarm_control_panel":
            return ["armed_away", "armed_home", "armed_night", "disarmed"]
        return ["on", "off"]

    # --- window while everybody sleeps (0.23) ------------------------------------------------------
    def _window_edge(self, entity_id: str, cat: str | None, ent, ts: datetime) -> None:  # noqa: ANN001
        model = self.brain.detector.model or {}
        if cat == "motion":
            if (model.get("sides", {}).get(entity_id) or {}).get("side") != "outside":
                self._window_events(self.windows.motion_inside(entity_id, ts))
            return
        if cat != "openings":
            return
        kind = _mv.contact_kind(entity_id.split(".", 1)[0], ent.info.device_class)
        entrance = any(x.get("door") == entity_id for x in model.get("entrances", []))
        if kind in ("window", "opening") or (kind == "door" and not entrance):
            with self._lock:
                asleep = bool(self.snap.decision) and self.snap.decision.state == "asleep"
            pets = None
            if self.settings.pets != "none":
                pets = {e for e, m in self.brain.meta.items() if m.get("category") == "motion" and e not in self.settings.pet_free}
            self._window_events(self.windows.window_open(entity_id, ts, asleep, pets))

    def _window_events(self, events: list[dict]) -> None:
        names = self._names()
        for ev in events:
            w = names.get(ev["window"], ev["window"])
            at = ev["ts"].astimezone().strftime("%H:%M")
            if ev["kind"] == "entry":
                LOG.warning("Window entry while asleep: %s at %s, then motion at %s", ev["window"], at, ev["sensor"])
                self.brain.inbox.deviation(
                    "unexplained",
                    f"window|{ev['window']}|{ev['ts'].isoformat()[:16]}",
                    {"door": ev["window"], "sensor": ev["sensor"], "ts": ev["ts"].isoformat(), "detail": "window opened in a quiet house, then motion inside"},
                    ev["ts"],
                )
                txt = (
                    f"Alarm: {w} wurde um {at} geöffnet, während alle schlafen – danach Bewegung im Haus ({names.get(ev['sensor'], ev['sensor'])})."
                    if self.language == "de"
                    else f"Alarm: {w} opened at {at} while everyone sleeps – then motion inside ({names.get(ev['sensor'], ev['sensor'])})."
                )
                self.send_notification(txt)
            elif ev["kind"] == "quiet_open":
                txt = f"{w} wurde um {at} geöffnet, während alle schlafen." if self.language == "de" else f"{w} opened at {at} while everyone sleeps."
                self.send_notification(txt)

    def window_tick(self, now: datetime) -> None:
        self._window_events(self.windows.tick(now))
        a = self.windows.alarm
        on = self.windows.alarm_on(now)
        self.out.set_state(
            "binary_sensor.bifrost_window_entry",
            "on" if on else "off",
            {
                "friendly_name": "Bifrost window entry while asleep",
                "device_class": "safety",
                "icon": "mdi:window-open-variant",
                **({"window": a["window"], "opened": a["ts"].isoformat(), "motion": a["sensor"]} if on and a else {}),
            },
        )

    def set_guest_mode(self, on: bool) -> dict:
        self.store.set_value("guest_mode", "on" if on else "off")
        self.settings.guest_mode = on
        return {"guest_mode": on}

    # --- user changes ----------------------------------------------------------
    def update_entity(self, entity_id: str, status: str, category: str | None, role: str | None) -> dict:
        with self._lock:
            e = self.snap.entities.get(entity_id)
            if not e:
                raise KeyError(entity_id)
        self.store.set_override(entity_id, status, category, None)  # roles are derived since 0.6 – a sent role is ignored
        with self._lock:
            e.status, e.user_set = status, True
            e.category = category or e.guess.category
            self._apply_roles({entity_id: e})
            return e.to_dict()

    # --- views for the web UI ------------------------------------------------------
    def status_view(self) -> dict:
        with self._lock:
            d, at, err, err_since = self.snap.decision, self.snap.decided_at, self.snap.error, self.snap.error_since
        return {
            "error_since": err_since.isoformat() if err_since else None,
            "bridge": self._bridge_state(),
            "version": __version__,
            "language": self.language,
            "shadow_mode": bool(self.options.get("shadow_mode", True)),
            "decided_at": at.isoformat() if at else None,
            "error": err,
            "decision": None if not d else {**asdict(d), "label": STATE_LABEL.get(d.state, d.state), "last_activity": d.last_activity.isoformat() if d.last_activity else None},
            "history": self.store.history(24),
            "guest_mode": self.settings.guest_mode,
            "stream": self.stream_view(),
            "guard": {k: (self.extra or {}).get(k) for k in ("checks", "suspicion", "unknown_min", "people_inside_min", "in_progress", "learning", "questions")},
            "ledger": (self.extra or {}).get("ledger"),
            "probabilities": (self.extra or {}).get("probabilities"),
            "score": (self.brain.hind or {}).get("score"),
            "state_since": self.machine.view(),
            "new_entities": sum(1 for e in self.snap.entities.values() if e.new),
            "work": self._work(),
            "capability": self.brain.detector.model.get("capability", {}),
        }

    def _work(self) -> dict:
        """What Bifrost processes: events per hour/day, live stream, learning runs."""
        now = datetime.now(UTC)
        with self._stream_lock:
            stream = {"connected": bool(self.stream.get("connected")), "since": self.stream.get("since"), "events": self.stream.get("events", 0)}
        return {
            "events_1h": self.store.count_events_since(now - timedelta(hours=1)),
            "events_24h": self.store.count_events_since(now - timedelta(hours=24)),
            "stream": stream,
            "signals": sum(1 for e in self.snap.entities.values() if e.status == STATUS_INCLUDED),
            "last_learn": self._last_learn.isoformat() if self._last_learn else None,
            "next_learn": (self._last_learn + timedelta(hours=6)).isoformat() if self._last_learn else None,
            "hindsight": (self.brain.hind or {}).get("stats"),
            "evidence": (self.brain.evidence or {}).get("samples"),
        }

    def optimizations_view(self) -> dict:
        """Where category or role of a signal differs from what works best – one suggestion per entity."""
        with self._lock:
            ents = [{**e.to_dict(), "guess_category": e.guess.category, "guess_role": e.guess.role} for e in self.snap.entities.values()]
        model = self.brain.detector.model or {}
        try:
            dismissed = set(json.loads(self.store.get_value("opt_dismissed") or "[]"))
        except ValueError:
            dismissed = set()
        items = opt_suggestions(ents, model.get("roles", {}), model.get("doctor", []), dismissed, self.brain.value)
        return {"items": items, "dismissed": len(dismissed)}

    def dismiss_optimization(self, entity_id: str, key: str) -> dict:
        try:
            cur = set(json.loads(self.store.get_value("opt_dismissed") or "[]"))
        except ValueError:
            cur = set()
        cur.add(f"{entity_id}|{key}")
        self.store.set_value("opt_dismissed", json.dumps(sorted(cur)[-500:]))
        return {"dismissed": len(cur)}

    def reset_optimizations(self) -> dict:
        self.store.set_value("opt_dismissed", "[]")
        return {"dismissed": 0}

    def entities_view(self) -> dict:
        with self._lock:
            floors = dict(self.floors)
            vals = self.brain.value or {}
            echo_ids = set(self.brain.echo_ids)
            proofs = {p["entity_id"]: p for p in self.store.list_objs("proof")}
            masks = self.brain.noise_mask
            ents = [
                {
                    **e.to_dict(),
                    "floor": (floors.get(e.info.area) or {}).get("floor") if e.info.area else None,
                    "value": vals.get(e.info.entity_id),
                    "echo": e.info.entity_id in echo_ids,
                    **({"proof": proofs.get(e.info.entity_id), "proof_options": self.proof_options(e.info.entity_id)} if e.category == "proof" else {}),
                    **({"noise_mask": masks.get(e.info.entity_id, [])} if e.category == "noise" else {}),
                }
                for e in self.snap.entities.values()
            ]
            at = self.snap.scanned_at
        status = Counter(e["status"] for e in ents)
        by_domain: dict[str, list[int]] = {}
        for e in ents:
            v = by_domain.setdefault(e["domain"], [0, 0])
            v[0] += 1
            v[1] += e["status"] == STATUS_INCLUDED
        by_cat = Counter(e["category"] for e in ents if e["status"] == STATUS_INCLUDED and e["category"])
        return {
            "scanned_at": at.isoformat() if at else None,
            "summary": {
                "new": sum(1 for e in ents if e.get("new")),
                "total": len(ents),
                "relevant": sum(1 for e in ents if e["status"] != STATUS_IGNORED),
                "by_status": dict(status),
                "disabled_in_ha": sum(1 for e in ents if e["disabled"] and e["status"] != STATUS_IGNORED),
                "unavailable": sum(1 for e in ents if not e["available"] and not e["disabled"] and e["status"] != STATUS_IGNORED),
                "by_domain": dict(sorted(by_domain.items(), key=lambda x: -x[1][0])),
                "by_category": {k: by_cat.get(k, 0) for k in CATEGORIES},
            },
            "categories": CATEGORIES,
            "entities": ents,
        }

    # --- 0.4–1.0 views and actions --------------------------------------------------
    def _departures(self, now: datetime) -> int:
        hind = self.brain.hind or {}
        if "departures" in hind:
            return int(hind["departures"])  # 0.8: departures confirmed in hindsight (exit … entry), not decisions
        dec = self.store.decisions_since(now - timedelta(days=60))
        return sum(1 for g, _ in outcomes_from_decisions(dec, lambda v: parse_time(v, now)) if g == "departure")

    SECRET_KEYS = ("token", "password", "secret", "api_key", "apikey", "access", "code", "pin", "key")

    def entity_detail(self, entity_id: str) -> dict:
        """Everything about one entity for the Setup pop-up: HA state, attributes, 24 h history, what Bifrost makes of it."""
        with self._lock:
            e = self.snap.entities.get(entity_id)
        if e is None:
            raise KeyError(entity_id)
        now = datetime.now(UTC)
        st = self._states.get(entity_id) or next((x for x in self._safe_states() if x.get("entity_id") == entity_id), {})
        attrs = {}
        for k, v in (st.get("attributes") or {}).items():
            if any(w in str(k).lower() for w in self.SECRET_KEYS):
                continue  # never show tokens, codes or keys (e.g. camera access tokens)
            if k == "entity_picture":
                continue
            attrs[str(k)[:60]] = v if isinstance(v, (int, float, bool)) or v is None else str(v)[:200]
        history: list[list] = []
        try:
            for h in self.client.get_history(entity_id, (now - timedelta(hours=24)).isoformat(), now.isoformat())[-500:]:
                history.append([h.get("last_changed") or h.get("last_updated"), str(h.get("state"))[:60]])
        except Exception as err:  # noqa: BLE001 – the history is a nice-to-have
            LOG.info("History for %s not available: %s", entity_id, type(err).__name__)
        events = [
            {"ts": x["ts"], "kind": x.get("kind"), "state": x.get("state")}
            for x in self.store.events_since(now - timedelta(hours=24), limit=3000) if x["entity_id"] == entity_id
        ][:100]  # fmt: skip
        ev = (self.brain.evidence or {}).get("weights", {}).get(entity_id)
        return {
            "entity": {**e.to_dict(), "value": (self.brain.value or {}).get(entity_id)},
            "state": st.get("state"),
            "last_changed": st.get("last_changed"),
            "attributes": dict(list(attrs.items())[:40]),
            "history": history,
            "events": events,
            "weight": ev,
            "owner": self.brain.people.owner_of(entity_id),
        }

    def _safe_states(self) -> list[dict]:
        try:
            return self.client.get_states()
        except HAError:
            return []

    def catalog_view(self) -> dict:
        """ "What Bifrost sees in your home": per kind of signal how many entities exist and how many are used.

        Recognised only by Home Assistant standards (domain, device_class, source_type, unit) – never by vendor.
        """
        with self._lock:
            ents = list(self.snap.entities.values())
            stypes = dict(self.source_types)
        counts = {k: {"kind": k, "found": 0, "used": 0, "valuable": 0} for k in CATALOG_KINDS}
        vals = self.brain.value or {}
        for e in ents:
            if e.info.disabled:
                continue
            k = catalog_kind(e.info, e.category, stypes.get(e.info.entity_id))
            if k:
                counts[k]["found"] += 1
                counts[k]["used"] += e.status == STATUS_INCLUDED
                counts[k]["valuable"] += (vals.get(e.info.entity_id) or {}).get("verdict") == "valuable"
        return {"kinds": list(counts.values())}

    def people_view(self) -> dict:
        led = (self.extra or {}).get("ledger") or {}
        rows = {r["id"]: r for r in led.get("people", [])}
        names = self._names()
        irks = self.brain.people.irks()
        stats = self.store.get_obj("stats", "access_users") or {}
        out = []
        for p in self.brain.people.all():
            vis = self.brain.visibility(p)
            out.append({
                **person_public(p), "now": rows.get(p.id), "visibility": vis["level"],
                "source_kinds": [{**k, "name": _pretty(names.get(k["entity_id"], k["entity_id"]))} for k in vis["sources"]],
                "tracker_names": [names.get(e, e) for e in p.trackers + p.tags],
                "hint_names": [{"entity_id": e, "name": _pretty(names.get(e, e))} for e in p.hints],
                "calendar_names": [_pretty(names.get(e, e)) for e in p.calendars],
                "irks": [k["label"] for k in irks if k.get("owner") == p.id],
                "unlocks": stats.get(p.id, 0),
                "moves": self.ble.moves.get(p.name, []),
            })  # fmt: skip
        return {
            "people": out,
            "unknown_min": led.get("unknown_min", 0),
            "household_calendars": [names.get(e, e) for e in self.brain.people.household_calendars()],
            "shared_access": self.brain.people.shared_access(),
            "timing": {k: v for k, v in self.brain.timing.items() if not k.startswith("_")},
        }

    def sources_view(self) -> dict:
        """Everything Setup needs to assign sources: owners, identity entities with reported values, IRK keys."""
        ids = self._identity_ids()
        since = datetime.now(UTC) - timedelta(days=60)
        amap = self.brain.people.access_map()
        names = self._names()
        return {
            "people": [{"id": p.id, "name": p.name} for p in self.brain.people.all()],
            "owners": self.brain.people.owners(),
            "identity": [{"entity_id": e, "name": names.get(e, e), "seen": [{"value": v, "target": amap.get(v, "")} for v in self.store.distinct_states([e], since, kind="access_raw")]} for e in ids],
            "irks": self.brain.people.irks(),
        }

    def save_person(self, body: dict) -> dict:
        p = self.brain.people.save(body)
        return person_public(p)

    def set_owner(self, entity_id: object, owner: object) -> dict:
        """Assign a source to a person (or the household) – assigning means using it, so it is switched on."""
        with self._lock:
            ent = self.snap.entities.get(entity_id) if isinstance(entity_id, str) else None
        # a phone, watch or room sensor says home and away; any other signal (a sleep mode, a bed, a room light) is
        # only a hint: on = home, off = nothing (it must never make a person "away")
        room = ent is not None and _people.is_room_source(str(entity_id), {"integration": ent.info.integration, "name": ent.info.name, "unit": ent.info.unit})
        tracker = isinstance(entity_id, str) and (entity_id.startswith(("device_tracker.", "person.", "calendar.")) or room or (ent is not None and (ent.category or ent.guess.category) == "devices"))
        res = self.brain.people.set_owner(entity_id, owner, hint=not tracker)
        if owner:
            with self._lock:
                e = self.snap.entities.get(entity_id)
            if e is not None and e.status != STATUS_INCLUDED:
                self.update_entity(entity_id, STATUS_INCLUDED, e.category or e.guess.category, e.role or e.guess.role)
                res["switched_on"] = True
        return res

    def delete_person(self, pid: str) -> dict:
        return {"deleted": self.brain.people.delete(pid)}

    def house_view(self) -> dict:
        return {**self.brain.house_view(self._names()), "people_inside_min": (self.extra or {}).get("people_inside_min", 0)}

    def live_view(self) -> dict:
        """The house right now: floors and areas from Home Assistant, every used signal with its last change."""
        now = datetime.now(UTC)
        names = self._names()
        house = self.brain.house_view(names)
        house_mod = _house
        unreliable = self.brain.unreliable()
        with self._lock:
            ents = {k: e for k, e in self.snap.entities.items() if e.status == STATUS_INCLUDED}
            floors_of = dict(self.floors)
        with self._stream_lock:
            last = dict(self.live.last)
            path = self.live.last_path(now)
        walk = [x for x in house["map"].get("links", []) if x.get("kind") == "walk"]
        neigh: dict[str, list[dict]] = {}
        for x in walk:
            neigh.setdefault(x["a"], []).append({"entity_id": x["b"], "typical": x.get("typical"), "count": x.get("count")})
            neigh.setdefault(x["b"], []).append({"entity_id": x["a"], "typical": x.get("typical"), "count": x.get("count")})
        sides = house.get("sides", {})
        areas: dict[str | None, list[dict]] = {}
        for eid, e in ents.items():
            if e.category in ("calendar", "devices") or eid.startswith(("calendar.", "person.", "device_tracker.", "zone.", "weather.")):
                continue  # not in a room: shown under People
            lv = last.get(eid)
            st = self._states.get(eid) or {}
            ts = lv.ts if lv else parse_time(st.get("last_changed"), now) if st.get("last_changed") else None
            noise = e.role == "Noise" or eid in unreliable
            sig = {
                "entity_id": eid, "name": e.info.name or eid, "category": e.category, "role": e.role,
                "icon": (CATEGORIES.get(e.category or "") or {}).get("icon", ""),
                "state": (lv.state if lv else st.get("state") or e.state or "")[:64],
                "ts": ts.isoformat() if ts else None, "origin": lv.origin if lv else None, "event": lv.event if lv else "",
                "trend": self.numeric.trend(eid), "noise": noise,
                "side": (sides.get(eid) or {}).get("side"),
                "neighbours": sorted(neigh.get(eid, []), key=lambda n: -(n.get("count") or 0))[:3],
            }  # fmt: skip
            # a room is "active" only through what people do – energy, water and air values only add context
            person_kind = e.category in ("motion", "openings", "manual", "media", "access", "mode_home")
            sig["active"] = bool(person_kind and ts and (now - ts).total_seconds() < 60 and not noise and sig["origin"] not in (AUTOMATION, SCHEDULED))
            vv = (self.brain.value or {}).get(eid) or {}
            sig["value"] = vv.get("verdict")
            sig["archived"] = vv.get("verdict") in ("nothing", "slow")
            areas.setdefault(e.info.area, []).append(sig)
        floors: dict[str | None, dict] = {}
        for area, sigs in areas.items():
            if area is None:
                continue
            fl = floors_of.get(area) or {}
            f = floors.setdefault(fl.get("floor"), {"name": fl.get("floor"), "level": fl.get("level"), "areas": []})
            sigs.sort(key=lambda x: x["ts"] or "", reverse=True)
            f["areas"].append({"name": area, "icon": fl.get("icon"), "signals": sigs, "active": any(x["active"] for x in sigs), "last": sigs[0]["ts"] if sigs else None})
        for f in floors.values():
            f["areas"].sort(key=lambda a: (not a["active"], a["name"].lower()))
        empty_areas = sorted(a for a in floors_of if a not in areas)
        for a in empty_areas:
            fl = floors_of[a]
            floors.setdefault(fl.get("floor"), {"name": fl.get("floor"), "level": fl.get("level"), "areas": []})["areas"].append(
                {"name": a, "icon": fl.get("icon"), "signals": [], "active": False, "last": None}
            )
        floor_list = sorted(floors.values(), key=lambda f: (f["level"] is None, f["level"] if isinstance(f["level"], int) else 0, f["name"] or ""))
        all_sigs = [x for v in areas.values() for x in v]
        latest = max((x for x in all_sigs if x["origin"] and not x["noise"] and x["origin"] not in (AUTOMATION, SCHEDULED)), key=lambda x: x["ts"], default=None)
        area_of = {x["entity_id"]: a for a, v in areas.items() for x in v}
        gaps = [{"kind": "door_no_direction", "entity_id": en["door"]} for en in house.get("entrances", []) if not en.get("direction")]
        gaps += [{"kind": "area_without_signal", "area": a} for a in empty_areas]
        gaps += [{"kind": "signal_without_area", "entity_id": x["entity_id"]} for x in areas.get(None, [])]
        led = (self.extra or {}).get("ledger") or {}
        layouts = {}
        for f in floor_list:
            key = house_mod.floor_key(f["name"])
            names_f = [a["name"] for a in f["areas"]]
            saved = (self.store.get_obj("layout", key) or {}).get("cells")
            cells = {k: v for k, v in (saved or {}).items() if v in names_f} if saved else house_mod.auto_layout(names_f, self.brain.paths)
            if self.migrate_contacts(f["name"] or ""):
                LOG.info("Door/window contacts of %s are now contacts on walls", f["name"])
            stored = self.store.get_obj("map", key)
            hmap = _clean_map(stored, names_f) if stored else _housemap.from_cells(cells)
            layouts[f["name"] or ""] = {
                "key": key,
                "cells": cells,
                "saved": bool(saved),
                "plan": self.brain.has_floorplan(key),
                "map": hmap,
                "map_saved": bool(stored),
                "plans": [
                    {"n": n, "key": _housemap.layer_key(key, n), "v": self.brain.floorplan_version(_housemap.layer_key(key, n))}
                    for n in range(_housemap.MAX_LAYERS)
                    if self.brain.has_floorplan(_housemap.layer_key(key, n))
                ],
            }
        lane = self._lane(now, ents)
        room_src = {p.id: [e for e in p.sources if is_room_source(e, self.brain.meta.get(e))] for p in self.brain.people.all()}
        known_areas = {a["name"] for f in floor_list for a in f["areas"]}
        return {
            **house,
            "now": now.isoformat(),
            "floors": floor_list,
            "layouts": layouts,
            "devinfo": self.device_info(),
            "lane": lane,
            "avatars": house_mod.avatars(self.brain.people.all(), room_src, self._states, known_areas, now),
            "unassigned": areas.get(None, []),
            "gaps": gaps,
            "people": [{"name": r.get("name"), "state": r.get("state")} for r in led.get("people", [])],
            "unknown_min": led.get("unknown_min", 0),
            "kpis": {
                "people_home": sum(1 for r in led.get("people", []) if r.get("state") == "home"),
                "active_areas": sum(1 for f in floor_list for a in f["areas"] if a["active"]),
                "last": {"entity_id": latest["entity_id"], "area": area_of.get(latest["entity_id"]), "ts": latest["ts"]} if latest else None,
                "health": self.snap.decision.data_health if self.snap.decision else None,
            },
            "last_path": [{**p, "ts": p["ts"].isoformat(), "area": area_of.get(p["entity_id"]), "category": (ents.get(p["entity_id"]) and ents[p["entity_id"]].category) or ""} for p in path],
            "in_progress": (self.extra or {}).get("in_progress", []),
            "links": [{**x, "a_area": area_of.get(x["a"]), "b_area": area_of.get(x["b"])} for x in walk],
            "names": names,
            "people_inside_min": (self.extra or {}).get("people_inside_min", 0),
            "placeable": self._placeable(ents),
            "ble": [r for r in self._ble_rows if r["pos"] and not r["hidden"]],
            "ble_check": self.ble.check([r for r in self._ble_rows if not r["hidden"]]),  # 0.25.4
            "ble_moves": self.ble.moves,
            "zones_state": self._ble_zones,
        }

    LANE_KINDS = ("on", "auto", "access", "home", "away", "block", "event")

    def _lane(self, now: datetime, ents: dict) -> dict:
        """The last hour as an event lane: every edge with its area, plus detected entries/exits."""
        since = now - timedelta(hours=1)
        rows = []
        stamp = now.isoformat()
        for e in reversed(self.store.events_since(since, limit=3000)):
            if e.get("kind") not in self.LANE_KINDS or e["ts"] > stamp:
                continue
            ent = ents.get(e["entity_id"])
            if e.get("kind") == "block":
                res, _, door = str(e.get("state", "")).partition(":")
                rows.append({"ts": e["ts"], "kind": "block", "result": res, "entity_id": door})
                continue
            if ent is None:
                continue
            lane = "people" if e.get("kind") in ("home", "away") else (ent.info.area or "")
            rows.append({"ts": e["ts"], "entity_id": e["entity_id"], "lane": lane, "kind": e["kind"], "category": ent.category, "state": str(e.get("state", ""))[:40]})
        return {"from": since.isoformat(), "to": now.isoformat(), "events": rows[-400:]}

    def _floor_areas(self) -> dict[str, list[str]]:
        with self._lock:
            floors_of = dict(self.floors)
        out: dict[str, list[str]] = {}
        for area, f in floors_of.items():
            out.setdefault(f.get("floor") or "", []).append(area)
        return out

    def set_layout(self, body: object) -> dict:
        floor, cells = _house.validate_layout(body, self._floor_areas())
        key = _house.floor_key(floor)
        self.store.put_obj("layout", key, {"floor": floor, "cells": cells})
        return {"floor": floor, "cells": len(cells)}

    def _placeable(self, ents: dict) -> dict:
        """What can be put on the house map: Bluetooth scanners and the sensors Bifrost uses."""
        with self._lock:
            scanners = list(self.scanners)
        sensors = [
            {"id": eid, "name": e.info.name or eid, "area": e.info.area, "category": e.category}
            for eid, e in sorted(ents.items())
            if e.status == STATUS_INCLUDED and e.category in ("motion", "openings", "access") and eid.split(".", 1)[0] in ("binary_sensor", "lock", "event", "sensor", "cover")
        ]
        # 0.25.2: one entry per real receiver – a receiver that matches an HA device is that device (alias: its ble: ID)
        owner = self.ble.owners(scanners)
        alias: dict[str, list[str]] = {}
        for src, c in owner.items():
            alias.setdefault(c["id"], []).append(f"ble:{src}")
        scanners = [{**c, "alias": alias.get(c["id"], [])} for c in scanners]
        extra = [{"id": f"ble:{s}", "name": v.get("name") or s, "model": "Bluetooth", "area": None} for s, v in sorted(self.ble.tracker.sources.items()) if s not in owner]
        # 0.25.4: fixed devices to place – HA name and HA room first, sorted by room
        ble = [
            {"id": f"ble:{r['address']}", "name": r["label"] + ("≈" if r["guess"] else ""), "model": r["short"], "area": r.get("ha_area") or r["room"], "ha": bool(r.get("ha_area"))}
            for r in self._ble_rows
            if r["fixed"]
        ]
        ble.sort(key=lambda x: (not x["ha"], x["area"] or "~", x["name"]))
        return {"scanners": scanners + extra, "sensors": sensors[:200], "ble": ble[:200]}

    def set_map(self, body: object) -> dict:
        floor, m = _housemap.validate_map(body, self._floor_areas())
        shift = body.get("shift") if isinstance(body, dict) else None
        if shift is not None:
            dx, dy = (shift or {}).get("dx", 0), (shift or {}).get("dy", 0)
            if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and -80 <= v <= 80 for v in (dx, dy)):
                raise ValueError("shift: dx/dy in metres")
            if dx or dy:
                self.ble.shift_samples(floor, float(dx), float(dy))
        v = self._save_map(floor, m, "save")
        return {"floor": floor, "rooms": len(m["rooms"]), "devices": len(m["devices"]), "version": v}

    # --- house configuration with versions (0.18) ----------------------------------------------------
    def _floor(self, floor: object) -> str:
        if not isinstance(floor, str) or floor not in self._floor_areas():
            raise ValueError("unknown floor")
        return floor

    def _save_map(self, floor: str, m: dict, source: str) -> int:
        """Every change of a floor's map is a new version (nothing is ever overwritten without a way back)."""
        key = _house.floor_key(floor)
        old = self.store.get_obj("map", key)
        if old and not self.store.list_versions("map", key):
            self.store.add_version("map", key, old, "before", keep=_mv.KEEP)  # the drawing from before 0.18
        self.store.put_obj("map", key, {"floor": floor, **m})
        return self.store.add_version("map", key, {"floor": floor, **m}, source, _mv.diff(old, m), keep=_mv.KEEP)

    def _base_map(self, floor: str, body: dict) -> dict:
        """The map being edited (validated) if the client sends it, else the stored one."""
        if isinstance(body.get("map"), dict):
            _, m = _housemap.validate_map({**body["map"], "floor": floor}, self._floor_areas())
            return m
        return self._current_map(floor)

    def _current_map(self, floor: str) -> dict:
        names = self._floor_areas().get(floor, [])
        stored = self.store.get_obj("map", _house.floor_key(floor))
        return _clean_map(stored, names) if stored else _housemap.from_cells(_house.auto_layout(names, self.brain.paths))

    def suggest_map(self, body: object) -> dict:
        """Bifrost's suggestion: "add" only adds rooms that are not drawn yet (default); "replace" replaces the drawing
        (only on request). preview=true changes nothing. Never deletes: the result is a new version."""
        if not isinstance(body, dict):
            raise ValueError("invalid body")
        floor = self._floor(body.get("floor"))
        mode = body.get("mode", "add")
        if mode not in ("add", "replace"):
            raise ValueError("mode: add or replace")
        cur = self._base_map(floor, body)
        sug = _housemap.from_cells(_house.auto_layout(self._floor_areas().get(floor, []), self.brain.paths))
        new = _mv.add_missing(cur, sug) if mode == "add" else {**sug, "layers": cur.get("layers", [])}
        _, new = _housemap.validate_map({"floor": floor, **new}, self._floor_areas())
        summary = _mv.diff(cur, new)
        if body.get("preview", True) is not False:
            return {"floor": floor, "mode": mode, "map": new, "summary": summary, "preview": True}
        v = self._save_map(floor, new, "suggestion")
        return {"floor": floor, "mode": mode, "map": new, "summary": summary, "version": v}

    def reset_map(self, floor: object) -> dict:
        """Older clients: no longer deletes – replaces with the suggestion as a new version."""
        return self.suggest_map({"floor": floor, "mode": "replace", "preview": False})

    def reset_layout(self, floor: object) -> dict:
        floor = self._floor(floor)
        key = _house.floor_key(floor)
        old = self.store.get_obj("layout", key)
        if old:
            self.store.add_version("layout", key, old, "before", keep=_mv.KEEP)
        return {"deleted": self.store.del_obj("layout", key), "kept_as_version": bool(old)}

    def map_versions(self, floor: object) -> dict:
        floor = self._floor(floor)
        return {"floor": floor, "keep": _mv.KEEP, "versions": self.store.list_versions("map", _house.floor_key(floor))}

    def map_version(self, floor: object, version: object) -> dict:
        floor = self._floor(floor)
        if not isinstance(version, int) or isinstance(version, bool) or version < 1:
            raise ValueError("version: number")
        data = self.store.get_version("map", _house.floor_key(floor), version)
        if data is None:
            raise ValueError("unknown version")
        return {"floor": floor, "version": version, "map": _clean_map(data, self._floor_areas().get(floor, []))}

    def _fit_areas(self, floor: str, m: dict) -> tuple[dict, list[str]]:
        """Rooms whose HA area no longer exists on this floor are kept as outside areas and reported (never dropped)."""
        names = set(self._floor_areas().get(floor, []))
        unknown = []
        rooms = []
        if not isinstance(m.get("rooms", []), list) or not all(isinstance(r, dict) for r in m.get("rooms", [])):
            raise ValueError("rooms must be a list of rooms")
        for r in m.get("rooms", []):
            if not r.get("outside") and r.get("area") not in names:
                unknown.append(r.get("area"))
                r = {**r, "outside": True}
            rooms.append(r)
        return {**m, "rooms": rooms}, [u for u in unknown if isinstance(u, str)]

    def restore_map(self, body: object) -> dict:
        if not isinstance(body, dict):
            raise ValueError("invalid body")
        floor = self._floor(body.get("floor"))
        version = body.get("version")
        if not isinstance(version, int) or isinstance(version, bool):
            raise ValueError("version: number")
        data = self.store.get_version("map", _house.floor_key(floor), version)
        if data is None:
            raise ValueError("unknown version")
        fitted, unknown = self._fit_areas(floor, {k: v for k, v in data.items() if k != "floor"})
        _, m = _housemap.validate_map({"floor": floor, **fitted}, self._floor_areas())
        v = self._save_map(floor, m, "restore")
        return {"floor": floor, "version": v, "restored_from": version, "unknown_areas": unknown}

    def pin_map_version(self, body: object) -> dict:
        if not isinstance(body, dict):
            raise ValueError("invalid body")
        floor = self._floor(body.get("floor"))
        version, pinned, label = body.get("version"), body.get("pinned"), body.get("label")
        if not isinstance(version, int) or isinstance(version, bool) or not isinstance(pinned, bool):
            raise ValueError("expected {floor, version, pinned, label}")
        if label is not None and (not isinstance(label, str) or len(label) > 40 or not _housemap.OUTSIDE_NAME.match(label)):
            raise ValueError("label: up to 40 letters")
        if not self.store.pin_version("map", _house.floor_key(floor), version, pinned, label or None):
            raise ValueError("unknown version")
        return {"ok": True}

    # devices into their areas – one button per kind
    PLACE_KINDS = ("gateways", "motion", "presence", "openings", "buttons", "lights", "covers", "access", "media", "climate")

    def _place_items(self, kind: str) -> tuple[list[dict], bool]:
        if kind == "gateways":
            with self._lock:
                cands = list(self.scanners)
            return [{"id": c["id"], "kind": "scanner", "area": c.get("area"), "name": c.get("name")} for c in cands], False
        presence = ("occupancy", "presence")
        with self._lock:
            ents = [(eid, e) for eid, e in self.snap.entities.items() if e.status == STATUS_INCLUDED]

        def match(e) -> bool:  # noqa: ANN001
            dom, cat, dc = e.info.domain, e.category, (e.info.device_class or "")
            return {
                "motion": cat == "motion" and dc not in presence,
                "presence": cat == "motion" and dc in presence,
                "openings": cat == "openings" and dom != "cover",
                "buttons": cat == "manual" and dom in ("event", "button", "input_button", "sensor", "binary_sensor"),
                "lights": cat == "manual" and dom in ("light", "switch"),
                "covers": dom == "cover",
                "access": cat == "access",
                "media": cat == "media",
                "climate": cat == "climate",
            }.get(kind, False)

        items = [{"id": eid, "kind": "sensor", "area": e.info.area, "name": e.info.name or eid} for eid, e in ents if match(e)]
        return sorted(items, key=lambda x: x["name"]), kind in ("openings", "covers")

    def _contacts(self) -> list[dict]:
        """Door/window contacts in use: id, area, contact kind (from device_class), name."""
        with self._lock:
            ents = [(eid, e) for eid, e in self.snap.entities.items() if e.status == STATUS_INCLUDED]
        out = []
        for eid, e in ents:
            dom = e.info.domain
            if (e.category == "openings" and dom in ("binary_sensor", "sensor", "event")) or (dom == "cover" and (e.info.device_class or "") in ("garage", "gate")):
                out.append({"id": eid, "area": e.info.area, "contact": _mv.contact_kind(dom, e.info.device_class), "name": e.info.name or eid})
        return sorted(out, key=lambda x: x["name"])

    def _wall_hints(self) -> tuple[set[str], dict[str, list[str]]]:
        """Entrance doors (learned) and, per room, the neighbours with the most learned paths."""
        model = self.brain.detector.model or {}
        entrances = {e.get("door") for e in model.get("entrances", []) if e.get("door")}
        paths = self.brain.paths or {}
        areas, cells = paths.get("areas") or [], paths.get("cells") or []
        prefer = {}
        for i, a in enumerate(areas):
            row = cells[i] if i < len(cells) else []

            def n(c) -> int:  # noqa: ANN001 – a path cell is {"n": count, "s": seconds}
                return int(c.get("n") or 0) if isinstance(c, dict) else int(c or 0)

            score = {areas[j]: n(row[j] if j < len(row) else 0) + n(cells[j][i] if j < len(cells) and i < len(cells[j]) else 0) for j in range(len(areas)) if j != i}
            prefer[a] = [b for b, v in sorted(score.items(), key=lambda kv: -kv[1]) if v]
        return entrances, prefer

    def _place_contacts(self, cur: dict, floor: str, replace_placed: bool, ids: set[str] | None = None) -> dict:
        items = [c for c in self._contacts() if ids is None or c["id"] in ids]
        here = set(self._floor_areas().get(floor, [])) | {r["area"] for r in cur.get("rooms", [])}
        maps = self._maps()
        elsewhere = {k.get("entity_id") for f, mm in maps.items() if f != floor for k in mm.get("marks", [])}
        mine = [i for i in items if i["id"] not in elsewhere and (not i.get("area") or i["area"] in here)]
        entrances, prefer = self._wall_hints()
        res = _mv.place_contacts(cur, mine, entrances, prefer, replace_placed)
        res["other_floor"] = sum(1 for i in items if i.get("area") and i["area"] not in here)
        return res

    def migrate_contacts(self, floor: str) -> bool:
        """Before 0.19 placed door/window contacts were free devices – turn them into contacts on a wall (new version)."""
        key = _house.floor_key(floor)
        stored = self.store.get_obj("map", key)
        if not stored:
            return False
        contact_ids = {c["id"] for c in self._contacts()}
        old = {d["id"] for d in stored.get("devices", [])} & contact_ids
        if not old:
            return False
        cur = _clean_map(stored, self._floor_areas().get(floor, []))
        res = self._place_contacts({**cur, "devices": [d for d in cur["devices"] if d["id"] not in old]}, floor, False, old)
        new = {**cur, "marks": res["marks"], "devices": [d for d in cur["devices"] if d["id"] not in old]}
        try:
            _, new = _housemap.validate_map({"floor": floor, **new}, self._floor_areas())
        except ValueError:
            LOG.warning("Could not move door/window contacts of %s onto walls", floor)
            return False
        self._save_map(floor, new, "migrate")
        return True

    def device_info(self) -> dict:
        """Name, entity, HA area, kind and state of everything placed on a map – for the info strip and the list."""
        names = self._names()
        contacts = {c["id"]: c["contact"] for c in self._contacts()}
        with self._lock:
            ents = dict(self.snap.entities)
            scanners = {c["id"]: c for c in self.scanners}
        gw_lbl = self.ble.labels(list(scanners.values()))
        out = {}
        placeable = [eid for eid, e in ents.items() if e.status == STATUS_INCLUDED and (e.category in ("motion", "openings", "manual", "access", "media", "climate") or e.info.domain == "cover")]
        on_maps = [i for m in self._maps().values() for i in [d["id"] for d in m.get("devices", [])] + [k["entity_id"] for k in m.get("marks", []) if k.get("entity_id")]]
        for eid in on_maps + list(scanners) + placeable:  # also what is not placed yet – the editor names it right away
            if eid in out:
                continue
            if eid in scanners:
                c = scanners[eid]
                out[eid] = {"name": c.get("name") or eid, "entity": eid, "area": c.get("area"), "kind": "gateway", "state": None, "since": None}
                continue
            if eid.startswith("ble:") and eid[4:] in gw_lbl:  # 0.25.2: a receiver placed under its ble: ID shows the HA name
                g = gw_lbl[eid[4:]]
                out[eid] = {"name": g["name"], "entity": eid, "area": g.get("area"), "kind": "gateway", "state": None, "since": None}
                continue
            e = ents.get(eid)
            st = self._states.get(eid) or {}
            out[eid] = {
                "name": names.get(eid) or (e.info.name if e else None) or eid,
                "entity": eid,
                "area": e.info.area if e else None,
                "kind": contacts.get(eid) or (e.category if e else "device"),
                "state": st.get("state"),
                "since": st.get("last_changed"),
            }
        return out

    def place_devices(self, body: object) -> dict:
        """Put the devices of one kind into the room of their HA area on this floor's map (preview by default)."""
        if not isinstance(body, dict):
            raise ValueError("invalid body")
        floor = self._floor(body.get("floor"))
        kind = body.get("kind")
        if kind == "auto":  # single devices from the list: find their kind
            ids = body.get("ids")
            if not isinstance(ids, list) or not ids or len(ids) > 50 or not all(isinstance(x, str) for x in ids):
                raise ValueError("ids: list of entity ids")
            contact_ids = {c["id"] for c in self._contacts()}
            if all(i in contact_ids for i in ids):
                return self.place_devices({**body, "kind": "openings"})
            for k in self.PLACE_KINDS:
                if k != "openings" and {i["id"] for i in self._place_items(k)[0]} & set(ids):
                    return self.place_devices({**body, "kind": k})
            raise ValueError("cannot place these devices")
        if kind not in self.PLACE_KINDS:
            raise ValueError("unknown kind")
        replace_placed = body.get("replace_placed", False) is True
        cur = self._base_map(floor, body)
        only = body.get("ids")
        if only is not None and (not isinstance(only, list) or len(only) > 200 or not all(isinstance(x, str) for x in only)):
            raise ValueError("ids: list of entity ids")
        if kind == "openings":
            res = self._place_contacts(cur, floor, replace_placed, set(only) if only else None)
            if body.get("preview", True) is not False:
                return {"floor": floor, "kind": kind, **res, "preview": True}
            new = {**cur, "marks": res["marks"], "devices": res["devices"]}
            _, new = _housemap.validate_map({"floor": floor, **new}, self._floor_areas())
            return {"floor": floor, "kind": kind, **res, "version": self._save_map(floor, new, "auto_place")}
        items, wall = self._place_items(kind)
        if only:
            items = [i for i in items if i["id"] in set(only)]
        here = set(self._floor_areas().get(floor, [])) | {r["area"] for r in cur.get("rooms", [])}
        maps = self._maps()
        elsewhere = {d["id"] for f, m in maps.items() if f != floor for d in m.get("devices", [])}
        mine = [i for i in items if i.get("area") in here]
        other_floor = [i for i in items if i.get("area") and i["area"] not in here]
        res = _mv.place(cur, [i for i in mine + [i for i in items if not i.get("area")] if i["id"] not in elsewhere], replace_placed, wall)
        res["cannot"] = [c for c in res["cannot"] if c["reason"] != "no_area" or c["id"] not in elsewhere]
        res["other_floor"] = len(other_floor)
        if body.get("preview", True) is not False:
            return {"floor": floor, "kind": kind, **res, "preview": True}
        new = {**cur, "devices": res["devices"]}
        _, new = _housemap.validate_map({"floor": floor, **new}, self._floor_areas())
        v = self._save_map(floor, new, "auto_place")
        return {"floor": floor, "kind": kind, **res, "version": v}

    def place_counts(self, floor: object) -> dict:
        """How many devices of each kind could be placed on this floor right now (for the buttons)."""
        floor = self._floor(floor)
        out = {}
        for k in self.PLACE_KINDS:
            r = self.place_devices({"floor": floor, "kind": k, "preview": True})
            out[k] = {"place": len(r["placed"]), "cannot": len(r["cannot"])}
        return {"floor": floor, "kinds": out}

    # export / import of the whole house configuration
    def export_house(self, with_plans: bool = True) -> dict:
        floors = {}
        for floor in self._floor_areas():
            key = _house.floor_key(floor)
            m = self.store.get_obj("map", key)
            if not m:
                continue
            entry = {"map": {k: v for k, v in m.items() if k != "floor"}, "plans": {}}
            if with_plans:
                for n in range(_housemap.MAX_LAYERS):
                    fp = self.brain.floorplan_bytes(_housemap.layer_key(key, n))
                    if fp:
                        entry["plans"][str(n)] = base64.b64encode(fp[0]).decode()
            floors[floor] = entry
        return {"bifrost": __version__, "kind": "house", "created": datetime.now(UTC).isoformat(timespec="seconds"), "floors": floors, "calibration": list(self.ble.samples)}

    def import_house(self, body: object) -> dict:
        """Check everything first, then write: each floor as a new version, unknown areas kept as outside areas."""
        if not isinstance(body, dict) or body.get("kind") != "house" or not isinstance(body.get("floors"), dict):
            raise ValueError("not a Bifrost house export")
        areas = self._floor_areas()
        todo, report = [], {"floors": [], "unknown_floors": [], "unknown_areas": {}}
        for floor, entry in body["floors"].items():
            if not isinstance(floor, str) or not isinstance(entry, dict) or not isinstance(entry.get("map"), dict):
                raise ValueError("invalid floor entry")
            if floor not in areas:
                report["unknown_floors"].append(floor[:60])
                continue
            fitted, unknown = self._fit_areas(floor, entry["map"])
            _, m = _housemap.validate_map({"floor": floor, **fitted}, areas)
            plans = entry.get("plans") or {}
            if not isinstance(plans, dict) or any(k not in {str(n) for n in range(_housemap.MAX_LAYERS)} or not isinstance(v, str) for k, v in plans.items()):
                raise ValueError("invalid plans")
            for v in plans.values():
                validate_floorplan(v)  # PNG/JPEG only, size-checked – before anything is written
            todo.append((floor, m, plans))
            if unknown:
                report["unknown_areas"][floor] = unknown
        cal = body.get("calibration")
        if cal is not None and not isinstance(cal, list):
            raise ValueError("invalid calibration")
        for floor, m, plans in todo:
            self._save_map(floor, m, "import")
            for n, img in plans.items():
                self.brain.floorplan(img, _housemap.layer_key(_house.floor_key(floor), int(n)))
            report["floors"].append(floor)
        if cal:
            report["calibration"] = self.ble.import_samples(cal, set(areas))
        return report

    def set_floorplan(self, body: object) -> dict:
        if not isinstance(body, dict) or not isinstance(body.get("floor"), str) or body["floor"] not in self._floor_areas():
            raise ValueError("unknown floor")
        img = body.get("image")
        if not isinstance(img, str) or not img:
            raise ValueError("image missing")
        n = body.get("layer", 0)
        if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n < _housemap.MAX_LAYERS:
            raise ValueError("layer: 0..3")
        self.brain.floorplan(img, _housemap.layer_key(_house.floor_key(body["floor"]), n))
        return {"ok": True, "layer": n, "key": _housemap.layer_key(_house.floor_key(body["floor"]), n)}

    def delete_floorplan(self, floor: object, layer: object = 0) -> dict:
        if not isinstance(floor, str) or floor not in self._floor_areas():
            raise ValueError("unknown floor")
        if not isinstance(layer, int) or isinstance(layer, bool) or not 0 <= layer < _housemap.MAX_LAYERS:
            raise ValueError("layer: 0..3")
        self.brain.delete_floorplan(_housemap.layer_key(_house.floor_key(floor), layer))
        return {"ok": True}

    def incidents_view(self) -> dict:
        return {"items": self.brain.incidents_view(datetime.now(UTC)), "names": self._names(), "questions": self.questions_view()}

    def _pattern_items(self) -> dict[str, dict]:
        items = {x["id"]: x for x in self.brain.recognition_view(self._names())["items"]}
        # 0.23: every everyday pattern (sequence, phase, weekly, coupling, timer) can become an entity as well
        model = self.store.get_obj("model", "everyday") or {}
        user = self.store.get_obj("model", "everyday_user") or {}
        for p in model.get("patterns", []):
            name = (user.get(p["id"]) or {}).get("name")
            title = name or f"{p['kind']} {p.get('area') or ''} {p.get('from', p.get('at', ''))}".strip()
            items[p["id"]] = {**p, "type": "everyday", "title": title}
        return items

    def pattern_entities(self) -> dict[str, str]:
        """pattern id → slug of the patterns the owner publishes as entities."""
        return {o["id"]: o["slug"] for o in self.store.list_objs("pattern_entity") if o.get("id") and o.get("slug")}

    def set_pattern_entity(self, body: object) -> dict:
        items = self._pattern_items()
        cur = self.pattern_entities()
        taken = {slug: pid for pid, slug in cur.items()}
        pid, on, slug = _house.validate_pattern_entity(body, set(items), taken)
        if not on:
            self.store.del_obj("pattern_entity", pid)
            return {"id": pid, "on": False}
        slug = slug or cur.get(pid) or _house.default_slug(items[pid])
        if taken.get(slug) not in (None, pid):
            slug = (slug[:34] + "_" + pid[-5:]).strip("_")
        self.store.put_obj("pattern_entity", pid, {"id": pid, "slug": slug})
        return {"id": pid, "on": True, "slug": slug, "entity_id": f"binary_sensor.bifrost_{slug}"}

    def publish_pattern_entities(self, now: datetime) -> None:
        chosen = self.pattern_entities()
        if not chosen:
            return
        items = self._pattern_items()
        today: list[dict] | None = None
        prog = self.brain.routine_progress(now)
        led = {r["id"]: r for r in ((self.extra or {}).get("ledger") or {}).get("people", [])}
        for pid, slug in chosen.items():
            it = items.get(pid)
            attrs = {"attribution": "Bifrost", "icon": "mdi:timeline-check", "pattern_id": pid, "friendly_name": f"Bifrost pattern {slug}"}
            if it is None:
                state, attrs = "unavailable", {**attrs, "reason": "pattern no longer recognised"}
            elif it["type"] == "routine":
                pr = prog.get(pid, 0.0)
                state = "on" if pr >= 1 else "off"
                attrs.update(progress=pr, goal=it.get("goal"), who=it.get("who"), precision=it.get("precision"), seen=it.get("seen"))
            elif it["type"] == "everyday":
                if today is None:
                    midnight = now.astimezone().replace(hour=0, minute=0, second=0, microsecond=0)
                    today = self.store.events_since(midnight, limit=20000)
                on, extra = _everyday.active_now(it, now, today)
                state = "on" if on else "off"
                attrs.update(extra, name=it.get("title"))
            elif it["type"] == "person":
                row = led.get(pid[2:]) or {}
                state = "on" if row.get("state") == "home" else "off"
                attrs.update(goal="arriving", who=it.get("who"))
            else:
                door = pid.split("_", 1)[1] if "_" in pid else ""
                want = {"in": "entry", "out": "exit", "io": "inside_only"}.get(pid.split("_", 1)[0])
                last = self.brain.last_openings.get(door) or {}
                state = "on" if last.get("result") == want and now - last.get("at", now - _house.PULSE * 2) <= _house.PULSE else "off"
                attrs.update(goal=it.get("goal"), door=door)
            try:
                self.out.set_state(f"binary_sensor.bifrost_{slug}", state, attrs)
            except HAError as err:
                LOG.warning("Publishing pattern entity failed: %s", err)

    def recognition_view(self) -> dict:
        return {
            **self.brain.recognition_view(self._names()),
            "in_progress": (self.extra or {}).get("in_progress", []),
            "names": self._names(),
            "entities": self.pattern_entities(),
            "calendars": self.calendars_view(),
        }

    def questions_view(self) -> dict:
        return {
            "items": [q for q in self.brain.inbox.all() if q["status"] in ("open", "waiting")][:60],
            "done": [q for q in self.brain.inbox.all() if q["status"] == "answered"][:30],
            "names": self._names(),
        }

    def answer(self, qid: str, answer: str, label: str | None) -> dict:
        q = self.brain.answer(qid, answer, label, datetime.now(UTC), self.store.set_override)
        if q.get("type") == "ble_moved" and answer == "yes":
            # 0.25.4: the placed device was moved – no longer a reference until it is placed again
            self.ble.set_reference({"address": (q.get("facts") or {}).get("address", ""), "on": False})
        if q.get("type") == "ble_fixed" and answer == "yes":
            # a fixed device (TV, sensor): hidden on the live map, never a move – can be shown again in the list
            self.ble.set_settings({"address": (q.get("facts") or {}).get("address", ""), "hidden": True})
        return q

    def correct(self, actual: str, culprit: str | None = None, person: str | None = None) -> dict:
        with self._lock:
            said = self.snap.decision.state if self.snap.decision else "unknown"
        person_said = None
        if person:
            row = next((r for r in ((self.extra or {}).get("ledger") or {}).get("people", []) if r.get("id") == person), None)
            person_said = row.get("state") if row else None
        now = datetime.now(UTC)
        parts = ((self.extra or {}).get("probabilities") or {}).get("parts") or []
        changed = [c["entity_id"] for c in self.correct_candidates()["items"]] if not person and not culprit else None
        return self.brain.correct(said, actual, now, culprit=culprit, person=person, person_said=person_said, parts=parts, changed=changed)

    def corrections_view(self) -> dict:
        return self.brain.corrections_view(self._names())

    def correct_candidates(self) -> dict:
        """Signals that may have fooled Bifrost: what changed in the last 30 minutes (newest first)."""
        now = datetime.now(UTC)
        names = self._names()
        inc = self._included()
        seen: dict[str, dict] = {}
        for e in self.store.events_since(now - timedelta(minutes=30), limit=500):
            eid = e["entity_id"]
            ent = inc.get(eid)
            if ent is None or eid in seen or ent.category not in RECENT_CATEGORIES:
                continue
            seen[eid] = {"entity_id": eid, "name": names.get(eid, eid), "category": ent.category, "ts": e["ts"], "state": e["state"]}
        return {"items": list(seen.values())[:12], "said": self.snap.decision.state if self.snap.decision else None}

    def balance_view(self) -> dict:
        now = datetime.now(UTC)
        with self._lock:
            health = self.snap.decision.data_health if self.snap.decision else 0
        return self.brain.balance_view(now, health, self._departures(now))

    # --- live event stream (0.4) -------------------------------------------------
    def _included(self) -> dict[str, ScannedEntity]:
        with self._lock:
            return {k: e for k, e in self.snap.entities.items() if e.status == STATUS_INCLUDED}

    def _seed_edges(self) -> None:
        """After (re)connecting: learn the current state of every used signal without creating edges."""
        inc = self._included()
        try:
            states = self.client.get_states()
        except HAError:
            states = []
        now = datetime.now(UTC)
        with self._stream_lock:
            for st in states:
                eid = st.get("entity_id")
                if eid in inc:
                    self.edges.feed(eid, st.get("state"), parse_time(st.get("last_changed"), now))
            self.stream.update(connected=True, since=now.isoformat(), error=None)
        LOG.info("Live event stream connected")

    def _identity_ids(self) -> list[str]:
        """Entities that say who it was: role Identity, plus smart locks (who unlocked is an attribute)."""
        return sorted(k for k, e in self._included().items() if e.role == "Identity" or e.info.domain == "lock")

    def _on_identity(self, ent: ScannedEntity, state: str | None, ts: datetime, attrs: dict | None) -> None:
        eid, domain = ent.info.entity_id, ent.info.domain
        attrs = attrs or {}
        user = next((attrs[k] for k in ("changed_by", "user", "user_name", "username", "code_slot_name", "code_name", "last_user", "user_id", "name") if attrs.get(k)), "")
        if domain == "lock":
            if (state or "").lower() not in ("unlocked", "open", "opening", "unlocking"):
                return  # locking is an ordinary signal; only an unlock says who came in
            reported = user
        elif domain == "event":
            reported = user or ""
        else:
            reported = (state or "").strip()
            if not reported or reported.lower() in ("unknown", "unavailable", "none", "-", "0"):
                return  # value was cleared after the last unlock
        reported = reported[:40]
        target = self.brain.people.access_target(reported) if reported else None
        target = target or "unknown"
        name = ent.info.name or eid
        if reported:
            self.store.add_event(ts, eid, name, ent.category or "", ent.role or "", reported, kind="access_raw")
        self.store.add_event(ts, eid, name, ent.category or "", ent.role or "", target, kind="access")
        with self._stream_lock:
            self.live.note(eid, ts, reported or target, "person", "access_denied" if target == "denied" else "access_ok")
        try:
            self.brain.on_edge({"ts": ts, "entity_id": eid, "kind": "access", "state": target})
        except Exception:  # noqa: BLE001 – recognition must never break the stream
            LOG.exception("Brain could not process an access event")

    def registry_changed(self, event_type: str) -> None:
        """0.25.2: HA renamed or moved a device, entity or area – scan again once things are quiet for REGISTRY_WAIT_S."""
        LOG.debug("HA registry changed (%s) – new scan in %d s", event_type, REGISTRY_WAIT_S)
        old = self._registry_timer
        if old is not None:
            old.cancel()  # a burst of changes (e.g. at an HA start) gives one scan
        t = threading.Timer(REGISTRY_WAIT_S, self._scan_requested.set)
        t.daemon = True
        self._registry_timer = t
        t.start()

    def on_state_changed(self, entity_id: str, state: str | None, ts: datetime, origin: str = "device", attrs: dict | None = None) -> None:
        ent = self._included().get(entity_id)
        if ent is None:
            return
        if ent.role == "Identity" or ent.info.domain == "lock":
            self._on_identity(ent, state, ts, attrs)
            if ent.role == "Identity":
                return
        cat = ent.category or ""
        with self._stream_lock:
            edges = self.edges.feed(entity_id, state, ts)
            event = self.numeric.feed(entity_id, state, ts, ent.info.device_class, ent.info.unit)
            for e in edges:
                self.duplicates.feed(e)
                self.stream["events"] += 1
            scheduled = False
            if origin == "device" and any(e.kind == "on" for e in edges) and cat in ("manual", "media", "energy", "mode_home", "mode_away", "mode_learn"):
                scheduled = self.origins.scheduled(entity_id, ts)
                self.origins.record(entity_id, ts)
                self.store.set_value("origins", json.dumps(self.origins.dump()))
            how = classify_origin(origin, cat, scheduled)
            if edges or event:
                self.live.note(entity_id, ts, (state or "")[:64], how, event or "")
        if event:
            edges = [*edges, Edge(ts, entity_id, "event", event)]
        for e in edges:
            # 0.24 "who set it": a change made by an automation or a timer is marked – a mode set that way is never
            # learned from (evidence, patterns); only a person's change counts
            kind = "auto" if how in (AUTOMATION, SCHEDULED) and e.kind in ("on", "off", "change") else e.kind
            self.store.add_event(e.ts, entity_id, ent.info.name or entity_id, cat, ent.role or "", e.state, kind=kind)
            if not self.store.get_value("first_edge"):
                self.store.set_value("first_edge", e.ts.isoformat())
            try:
                self.brain.on_edge({"ts": e.ts, "entity_id": entity_id, "kind": kind, "state": e.state})
            except Exception:  # noqa: BLE001 – recognition must never break the stream
                LOG.exception("Brain could not process an edge")
            if kind == "on":
                try:
                    self._window_edge(entity_id, cat, ent, e.ts)
                except Exception:  # noqa: BLE001 – the window watch must never break the stream
                    LOG.exception("Window watch could not process an edge")

    def _stream_loop(self) -> None:
        backoff = 5
        while not self._stop.is_set():
            try:
                self.client.stream_state_changes(self.on_state_changed, self._stop, on_connected=self._seed_edges, on_registry=self.registry_changed)
                backoff = 5
            except Exception as err:  # noqa: BLE001 – reconnect on any connection problem
                with self._stream_lock:
                    self.stream.update(connected=False, error=str(err)[:200])
                LOG.warning("Live event stream lost (%s) – retry in %d s", err, backoff)
                self._stop.wait(backoff)
                backoff = min(backoff * 2, 120)
        with self._stream_lock:
            self.stream["connected"] = False

    # --- Bluetooth nearby (0.11c) ------------------------------------------------------------
    def _maps(self) -> dict[str, dict]:
        out = {}
        for floor, areas in self._floor_areas().items():
            stored = self.store.get_obj("map", _house.floor_key(floor))
            if stored:
                out[floor] = _clean_map(stored, areas)
        return out

    def _person_of(self) -> dict[str, str]:
        return {eid: p.name for p in self.brain.people.all() for eid in p.sources}

    def _ble_tick(self, states: dict) -> None:
        if not self.ble.settings.get("on", True) or (self.ble.status.get("bridge") or {}).get("state") != _bridge.OK:  # 0.25: no bridge, no Bluetooth
            self._ble_rows = []
            return
        maps = self._maps()
        with self._lock:
            cands = list(self.scanners)
        rows = self.ble.positions(maps, cands, states, self._person_of())
        self._ble_rows = rows
        irk_trackers = {i["entity_id"] for i in self.ble.irk_addresses(states).values()}
        people = [p for p in self.brain.people.all() if irk_trackers & set(p.sources)]  # only people with an IRK phone get a location
        res = self.ble.evaluate(rows, maps, people)
        self._ble_zones = res["zones"]
        common = {"attribution": "Bifrost"}
        for z in res["zones"]:
            self.out.set_state(
                f"binary_sensor.bifrost_zone_{z['slug']}",
                "on" if z["on"] else "off",
                {**common, "friendly_name": f"Bifrost zone {z['name']}", "device_class": "occupancy", "people": z["people"], "floor": z["floor"]},
            )
        for name, loc in res["people"].items():
            self.out.set_state(f"sensor.bifrost_{loc['slug']}_location", loc["where"], {**common, "friendly_name": f"Bifrost {name} location", "icon": "mdi:map-marker-account", "floor": loc["floor"]})
        self.ble.persist(keep={v["id"][4:] for m in maps.values() for v in m.get("devices", []) if v["id"].startswith("ble:")})

    def _bridge_state(self) -> str | None:
        """For the hints in Overview and Setup: the bridge state while Bluetooth is on, else None."""
        if not self.options.get("bluetooth", True) or not self.ble.settings.get("on", True):
            return None
        return (self.ble.status.get("bridge") or {}).get("state")

    def bridge_check(self) -> dict:
        """0.25: ask the Bifrost Bridge for its version. Bluetooth runs only while the answer is "ok"."""
        try:
            st = _bridge.from_info(self.client.bridge_info())
        except HAError as err:
            st = _bridge.from_error(str(err))
        except Exception as err:  # noqa: BLE001 – HA not reachable: say so, try again later
            st = _bridge.from_error(type(err).__name__)
        st["checked"] = datetime.now(UTC).isoformat(timespec="seconds")
        self.ble.status["bridge"] = st
        if st["state"] != _bridge.OK:
            self.ble.status.update(connected=False)
        return st

    def bridge_recheck(self, _body: object = None) -> dict:
        """The "Check again" button: check now and wake the Bluetooth loop."""
        st = self.bridge_check()
        self._bridge_kick.set()
        return st

    def _ble_loop(self) -> None:
        backoff = 5
        while not self._stop.is_set():
            if not self.ble.settings.get("on", True):
                self._stop.wait(30)
                continue
            if self.bridge_check()["state"] != _bridge.OK:
                self._bridge_kick.clear()
                for _ in range(_bridge.CHECK_S // 5):  # "Check again" wakes it at once
                    if self._bridge_kick.wait(5) or self._stop.is_set():
                        break
                continue
            try:
                self.client.stream_bridge(self.ble.tracker.apply_bridge, self._stop, on_connected=self._ble_connected)
                backoff = 5
            except Exception as err:  # noqa: BLE001 – reconnect on any problem
                msg = str(err)[:200]
                self.ble.status.update(connected=False, error=msg, reconnects=self.ble.status.get("reconnects", 0) + 1)
                LOG.warning("Bluetooth bridge stream: %s – retry in %d s", msg, backoff)
                self._stop.wait(backoff)
                backoff = min(backoff * 2, 300)
        self.ble.status["connected"] = False

    def _ble_pos_loop(self) -> None:
        """Positions every POS_S seconds (the decision runs only every update_interval) – small steps for the map."""
        while not self._stop.wait(POS_FAST_S if self.ble.settings.get("calm") == "fast" else POS_S):
            if not self.ble.settings.get("on", True) or not self.ble.status.get("connected"):
                continue
            try:
                with self._lock:
                    cands = list(self.scanners)
                self._ble_rows = self.ble.positions(self._maps(), cands, self._states, self._person_of())
                self._ble_moves(self._ble_rows, datetime.now(UTC))
                self.ble.status["pos_error"] = None
            except Exception as err:  # noqa: BLE001 – Bluetooth is a bonus, never stop the loop
                text = f"{type(err).__name__}: {err}"[:120]
                if self.ble.status.get("pos_error") != text:  # 0.25.1: visible and logged once, not hidden in debug
                    LOG.warning("Bluetooth positions failed: %s", text, exc_info=True)
                self.ble.status["pos_error"] = text

    def _ble_moves(self, rows: list[dict], now: datetime) -> None:
        """0.24: what a Bluetooth device moving inside means while everybody is away (see blemoves.py)."""
        with self._lock:
            away = bool(self.snap.decision) and self.snap.decision.state in ("away", "leaving")
        motion = [t for t, _s in self.windows.motion]
        mode = self.ble.settings.get("moves", "normal")
        for ev in self.moves.update(rows, now, away, motion, mode):
            r = ev["row"]
            entry = {"kind": ev["kind"], "name": r.get("person") or r.get("label"), "from": ev["from"], "to": ev["to"], "ts": now.isoformat(timespec="seconds")}
            self.ble_move_log = [entry, *self.ble_move_log][:20]
            self.ble.move_log = self.ble_move_log
            LOG.info("Bluetooth move while away: %s", entry)
            if ev["kind"] == "known":
                self._ble_home_until[entry["name"]] = now + timedelta(minutes=10)
                household = any(p.name == r.get("person") and p.kind == "household" for p in self.brain.people.all())
                if household and entry["name"] not in self.moves.pushed_away:
                    self.moves.pushed_away.add(entry["name"])
                    de = f"{entry['name']}: Handy oder Uhr bewegt sich im Haus ({ev['from']} → {ev['to']}), obwohl alle weg sind."
                    en = f"{entry['name']}: a phone or watch moves inside ({ev['from']} → {ev['to']}) although everyone is away."
                    self.send_notification(de if self.language == "de" else en)
            elif ev["kind"] == "unknown":
                de = f"Unbekanntes Bluetooth-Gerät bewegt sich im Haus ({ev['from']} → {ev['to']}), obwohl alle weg sind."
                en = f"Unknown Bluetooth device moves inside ({ev['from']} → {ev['to']}) although everyone is away."
                self.send_notification(de if self.language == "de" else en)
        self.settings.ble_home = tuple(n for n, until in self._ble_home_until.items() if until > now)
        # a device that stayed on one spot for 24 h: ask once whether it is fixed (recommend hiding it on the map)
        for a in sorted(self.ble.moved):  # 0.25.4: a placed device measured far from its spot for an hour
            r = next((x for x in rows if x["address"] == a), {})
            self.brain.inbox.ask("ble_moved", a, {"address": a, "detail": r.get("label"), "count": r.get("placed_err")}, now)
        self.ble.moved.clear()
        for r in self.moves.still_devices(rows, now):
            self.brain.inbox.ask("ble_fixed", r["address"], {"address": r["address"], "detail": r.get("label"), "count": 24}, now)

    def _ble_connected(self) -> None:
        self.ble.status.update(connected=True, error=None, since=datetime.now(UTC).isoformat(timespec="seconds"))

    def start_ble(self) -> None:
        if self.options.get("bluetooth", True) and hasattr(self.client, "stream_bridge"):
            threading.Thread(target=self._ble_loop, name="bifrost-ble", daemon=True).start()
            threading.Thread(target=self._ble_pos_loop, name="bifrost-ble-pos", daemon=True).start()

    # --- everyday life (0.14) ---------------------------------------------------------------
    def _area_of(self) -> dict[str, str | None]:
        with self._lock:
            return {eid: e.info.area for eid, e in self.snap.entities.items()}

    def everyday_view(self) -> dict:
        model = self.store.get_obj("model", "everyday") or {"patterns": [], "durations": {}, "days": 0, "updated": None}
        user = self.store.get_obj("model", "everyday_user") or {}
        now = datetime.now(UTC)
        midnight = now.astimezone().replace(hour=0, minute=0, second=0, microsecond=0)
        today = self.store.events_since(midnight, limit=20000)
        brk = _everyday.breaks(model, today, getattr(self, "_states", {}), self._area_of(), now)
        pats = [{**p, "name": (user.get(p["id"]) or {}).get("name"), "hidden": bool((user.get(p["id"]) or {}).get("hidden"))} for p in model.get("patterns", [])]
        return {"updated": model.get("updated"), "days": model.get("days", 0), "min_days": 14, "patterns": pats, "breaks": brk, "names": self._names(), "entities": self.pattern_entities()}

    def set_everyday(self, body: object) -> dict:
        if not isinstance(body, dict) or not isinstance(body.get("id"), str) or not re.fullmatch(r"ed_[0-9a-f]{10}", body["id"]):
            raise ValueError("invalid pattern id")
        user = self.store.get_obj("model", "everyday_user") or {}
        cur = dict(user.get(body["id"]) or {})
        if "name" in body:
            name = body["name"]
            if name is not None and (not isinstance(name, str) or len(name.strip()) > 60):
                raise ValueError("name: at most 60 characters")
            cur["name"] = (name or "").strip() or None
        if "hidden" in body:
            if not isinstance(body["hidden"], bool):
                raise ValueError("hidden: true/false")
            cur["hidden"] = body["hidden"]
        user[body["id"]] = cur
        if len(user) > 500:
            raise ValueError("too many entries")
        self.store.put_obj("model", "everyday_user", user)
        return {"id": body["id"], **cur}

    def bluetooth_view(self) -> dict:
        with self._lock:
            cands = list(self.scanners)
        return self.ble.view(self._ble_rows, self.ble.scanner_positions(self._maps(), cands), candidates=cands)

    def set_ble_reference(self, body: object) -> dict:
        if not isinstance(body, dict):
            raise ValueError("invalid body")
        return self.ble.set_reference(body)

    def set_bluetooth(self, body: object) -> dict:
        if not isinstance(body, dict):
            raise ValueError("invalid body")
        return self.ble.set_settings(body)

    def calib_view(self) -> dict:
        return self.ble.cal_view(self._maps(), getattr(self, "_states", {}))

    def calib_start(self, body: object) -> dict:
        if not isinstance(body, dict):
            raise ValueError("invalid body")
        if not self.ble.status.get("connected"):
            raise ValueError("Bluetooth needs the Bifrost Bridge")
        return self.ble.cal_start(body, self._maps(), getattr(self, "_states", {}))

    def calib_delete(self, body: object) -> dict:
        return self.ble.cal_delete(body.get("index") if isinstance(body, dict) else None)

    def start_stream(self) -> threading.Thread | None:
        if not self.options.get("event_stream", True) or not hasattr(self.client, "stream_state_changes"):
            return None
        t = threading.Thread(target=self._stream_loop, name="bifrost-stream", daemon=True)
        t.start()
        return t

    def stream_view(self) -> dict:
        with self._stream_lock:
            return {**self.stream, "flicker_ignored": self.edges.flicker_count(), "duplicates": self.duplicates.candidates()}

    # --- loop --------------------------------------------------------------------
    def start_outlet(self) -> None:
        """MQTT when a broker is available, safety entities off until the first good evaluation."""
        try:
            svc = self.client.mqtt_service() if hasattr(self.client, "mqtt_service") else None
        except Exception:  # noqa: BLE001
            svc = None
        if svc:
            m = MQTTClient(svc["host"], int(svc.get("port") or 1883), svc.get("username"), svc.get("password"), client_id="bifrost-app", will=(AVAIL, b"offline", True))
            self.out.attach_mqtt(m, f"{svc['host']}:{svc.get('port') or 1883}")
            m.start()
            for _ in range(50):  # give the broker a moment, so the first writes already go via MQTT
                if m.connected:
                    break
                self._stop.wait(0.1)
            LOG.info("MQTT broker found at %s – entities via MQTT Discovery", self.out.broker)
        else:
            LOG.info("No MQTT broker – entities via /api/states")
        if self.options.get("publish_entities", True):
            self.out.fail_safe("Bifrost started")

    def _watchdog(self, interval: int) -> None:
        """A hung loop must not leave "house empty confirmed" on."""
        limit = timedelta(seconds=3 * max(5, interval))
        started = datetime.now(UTC)
        while not self._stop.wait(10):
            last = self._last_ok or started
            if datetime.now(UTC) - last > limit and not self.out.failed_safe:
                self.out.fail_safe("no evaluation for too long")

    def run_forever(self) -> None:
        interval = int(self.options.get("update_interval", 30))
        last_scan_day = None
        stream_started = False
        self.start_outlet()
        self.start_ble()
        threading.Thread(target=self._watchdog, args=(interval,), name="bifrost-watchdog", daemon=True).start()
        while not self._stop.is_set():
            try:
                today = datetime.now(UTC).date()
                if self._scan_requested.is_set() or not self.snap.entities or last_scan_day != today:
                    self._scan_requested.clear()
                    self.scan()
                    last_scan_day = today
                    self.store.prune()
                if not stream_started:
                    stream_started = True
                    self.start_stream()
                self.evaluate()
                now = datetime.now(UTC)
                try:
                    self.window_tick(now)
                except Exception:  # noqa: BLE001 – the window watch must never stop the loop
                    LOG.exception("Window watch tick failed")
                if self._last_learn is None or now - self._last_learn > timedelta(hours=6):
                    self.learn_job(now)
            except HAError as err:
                LOG.error("Home Assistant not reachable: %s", err)
                with self._lock:
                    self.snap.error = str(err)
                    self.snap.error_since = self.snap.error_since or datetime.now(UTC)
                self.out.fail_safe("Home Assistant not reachable")
            except Exception:  # noqa: BLE001 – keep the loop alive, log the details
                LOG.exception("Unexpected error in main loop")
                self.out.fail_safe("error in the evaluation")
            # while Home Assistant does not answer (it restarts, its integrations still load) try again every 10 s
            self._scan_requested.wait(timeout=RETRY_S if self.snap.error else interval)

    def stop(self) -> None:
        self._stop.set()
        self._scan_requested.set()
        try:
            self.out.stop()
        except Exception:  # noqa: BLE001 – stopping must always finish
            LOG.exception("Could not stop the outlet cleanly")

    # --- own entities (Setup card) ----------------------------------------------------
    def own_entities_view(self) -> dict:
        return {**self.out.view(), "leftovers": self.out.leftovers() if self.out.mode == "mqtt" else []}

    def set_own_entity(self, body: object) -> dict:
        if not isinstance(body, dict) or not isinstance(body.get("on"), bool):
            raise ValueError("expected {entity_id, on}")
        return self.out.set_enabled(str(body.get("entity_id") or ""), body["on"], bool(body.get("confirm")))

    def remove_leftover(self, body: object) -> dict:
        eid = body.get("entity_id") if isinstance(body, dict) else None
        if eid is not None and not isinstance(eid, str):
            raise ValueError("invalid entity id")
        return {"removed": self.out.remove_leftovers(eid)}
