"""Core loop: scan Home Assistant, classify entities, decide, publish."""

from __future__ import annotations

import inspect
import json
import logging
import math
import re
import threading
import time
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime, timedelta

from . import __version__, calwords, guard, history24, i18n
from . import airwatch as _air
from . import alarm as _alarm
from . import blefresh as _blefresh
from . import blemoves as _blemoves
from . import everyday as _everyday
from . import exits as _exits
from . import hotwater as _hotwater
from . import house as _house
from . import housemap as _housemap
from . import mapversions as _mv
from . import normal as _normal
from . import outages as _outages
from . import people as _people
from . import ratings as _ratings
from . import returns as _returns
from . import sides as _sides
from . import special as _special
from . import transitions as _transitions
from . import visit as _visit
from . import windowwatch as _ww
from .blehub import BleHub
from .brain import Brain
from .categories import CATEGORIES, STATUS_IGNORED, STATUS_INCLUDED, STATUS_SUGGESTED, STATUS_UNKNOWN, derive_role
from .classifier import KW_DOORBELL, Classification, EntityInfo, classify, is_window
from .engine import ACTIVITY_CATEGORIES, AWAY, HOME, UNKNOWN, Decision, Settings, Signal, decide, parse_time
from .ha_client import HAClient, HAError
from .live import AUTOMATION, PERSON, SCHEDULED, LiveBoard, NumericEvents, OriginLearner, classify_origin
from .optimize import blockers as opt_blockers
from .optimize import suggestions as opt_suggestions
from .optimize import timer_modes as opt_timers
from .outlet import Outlet
from .people import AWAY as AWAY_P
from .people import HOME as HOME_P
from .people import person_sleep_switches
from .people import public as person_public
from .preprocess import DuplicateDetector, Edge, EdgeFilter
from .routines import outcomes_from_decisions
from .store import Store
from .svc_backup import BackupMixin
from .svc_ble import BleMixin
from .svc_blefresh import BleFreshMixin
from .svc_bridge import LinkMixin
from .svc_card import CardMixin
from .svc_const import REGISTRY_WAIT_S, STATE_LABEL
from .svc_house import HouseMixin
from .svc_publish import PublishMixin
from .svc_traffic import TrafficMixin

LOG = logging.getLogger(__name__)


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
# 0.48: push topics the owner can switch off one by one (Settings → Notifications); all on by default.
# "patterns" = unusual moments (the old "dev_push" switch), the others group the pushes below.
PUSH_TOPICS = ("security", "patterns", "windows", "doorbell", "visitors", "bluetooth", "signals", "sources", "gateways")
RETRY_S = 10  # seconds between tries while Home Assistant does not answer


def _pattern_uid(pid: str) -> str:
    """0.27.1: the fixed key of a pattern entity – from the pattern id, never from its name."""
    return "pattern_" + re.sub(r"[^a-z0-9_]", "_", str(pid).lower())[:100]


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


def _age_days(iso: object, now: datetime) -> float:
    """Age of an ISO time stamp in days (very old when it cannot be read)."""
    try:
        return (now - datetime.fromisoformat(str(iso))).total_seconds() / 86400
    except (TypeError, ValueError):
        return 1e9


class BifrostService(HouseMixin, BleFreshMixin, PublishMixin, BleMixin, CardMixin, LinkMixin, TrafficMixin, BackupMixin):
    def __init__(self, client: HAClient, store: Store, options: dict) -> None:
        self.client, self.store, self.options = client, store, options
        self.settings = Settings(
            int(options.get("phone_away_minutes", 10)),
            int(options.get("no_motion_minutes", 15)),
            use_learning=True,  # 0.27.1: the option is gone – Bifrost always learns (an old value is ignored)
        )
        self._load_pets()
        self.windows = _ww.WindowWatch()
        self.exits = _exits.ExitWatch(int(options.get("short_exit_minutes", _exits.WINDOW_MIN)))  # 0.33: short way out
        self.moves = _blemoves.MoveWatch()
        self.ble_move_log: list[dict] = []
        self._bridge_kick = threading.Event()
        self._link_init()  # 0.27.4: one link to the Bifrost Bridge
        # 0.28.1: outages of a source (Loxone restart, HA restart …), the last good value of each entity, access memory
        self.visit = _visit.VisitWatch(int(options.get("visit_quiet_minutes", 10)))  # 0.30: holiday mode and visitors
        self._hw_cfg: dict = store.get_obj("settings", "hotwater") or {}  # 0.32: hot water and showers
        self.hw = _hotwater.HotWater(int(self._hw_cfg.get("min_minutes", _hotwater.MIN_MINUTES)), int(self._hw_cfg.get("window_min", _hotwater.WINDOW_MIN)))
        self._hw_baths: tuple[int, dict[str, str]] = (-1, {})
        self.air = _air.AirWatch()  # 0.29: fresh air (CO₂ / eCO₂) and windows left open
        self.outages = _outages.OutageWatch()
        self._apply_outage_settings()
        self._last_good: dict[str, str] = {}
        self._id_last: dict[str, str] = {}
        self._id_recent: dict[tuple, datetime] = {}
        self._int_total: dict[str, int] = {}
        self._ble_home_until: dict[str, datetime] = {}
        self._polled: dict[str, str] = {}  # last polled state per signal – events while the live stream is down
        self._last_learn: datetime | None = None
        self._learn_lock = threading.Lock()  # 0.26.2: one learning run at a time, outside the decision loop
        self.language = self._initial_language()
        self.live = LiveBoard()
        self.numeric = NumericEvents()
        self.normal = _normal.NormalLearner()  # 0.26: numbers relative to their own normal
        self.normal.load(store.get_obj("model", "normal"))
        self.normal.sensitivity = store.get_obj("model", "normal_sensitivity") or {}
        self._normal_saved: datetime | None = None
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
        self.alarm_rec = "off"  # 0.26: last recommendation for the alarm system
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
        self.brain.pets, self.brain.pet_free = self.settings.pets, self.settings.pet_free  # 0.26.2
        self.brain.inbox.on_new_deviation = self._dev_push  # 0.24: push for strange moments
        self.extra: dict = {}
        self._traffic_init()  # 0.49: state cache, wanted entities, registry events, nightly sync

    # --- scanning --------------------------------------------------------------
    def scan(self) -> None:
        """Read registries + states and classify every entity.

        0.49: with the live stream the states come from the cache and the last snapshot; only entities that are
        not known yet get one single read (svc_traffic). Old clients and test doubles read all states."""
        with self._scan_lock:
            live = self._stream_mode()
            states = None
            if not live:
                states = {s["entity_id"]: s for s in self.client.get_states()}
                self._full_reads += 1
            try:
                reg = self.client.registries()
            except HAError as err:
                LOG.warning("Registries not available (%s) – using states only", err)
                reg = self._reg or {"entities": [], "devices": [], "areas": [], "floors": []}
            if states is None:
                states = self._scan_states(reg)
            self._reg = reg
            self._classify(reg, states)
            if live:
                self._save_snapshot(states)
        self.want.touch()

    def _rebuild(self) -> None:
        """0.49: classify again with what Bifrost already has (an answer changed a status) – no read from HA."""
        if self._reg is None:
            return
        with self._scan_lock:
            self._classify(self._reg, self._all_states())
        self.want.touch()

    def _classify(self, reg: dict, states: dict[str, dict]) -> None:
        areas = {a["area_id"]: a.get("name") for a in reg["areas"]}
        floors = {f["floor_id"]: f for f in reg.get("floors") or [] if f.get("floor_id")}
        area_floor: dict[str, dict] = {}
        for a in reg["areas"]:
            f = floors.get(a.get("floor_id") or "")
            if a.get("name"):
                area_floor[a["name"]] = {
                    "floor": f.get("name") if f else None,
                    "level": f.get("level") if f else None,
                    "icon": a.get("icon"),
                    "floor_icon": f.get("icon") if f else None,  # 0.33: a floor for outside (mdi:tree)
                    "labels": [str(x)[:40] for x in (a.get("labels") or [])][:20],  # 0.33: labels inside/outside/transition
                }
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
                    "window": e.category == "openings" and is_window(eid, e.info.name, e.info.device_class),
                }  # fmt: skip
                for eid, e in result.items()
                if e.status == STATUS_INCLUDED
            }
        )
        # 0.27.1: windows are safety only – never activity for home / away
        self.settings.windows = frozenset(eid for eid, m in self.brain.meta.items() if m.get("window"))
        try:
            self.apply_sides()  # 0.33: inside / outside / transition from the house map
        except Exception:  # noqa: BLE001 – learned sides stay
            LOG.exception("Sides from the map failed")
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
            quiet = (e.info.device_class or "") == "data_rate" or (e.info.unit or "").lower().endswith(("bit/s", "b/s"))  # rx/tx per client come and go
            if eid not in known:
                known[eid] = {"first": now, "ack": first or quiet}
                if not first:
                    known[eid]["late"] = True  # 0.49: found after the first scan
                if not first and not quiet and not e.info.disabled and e.status != STATUS_IGNORED:
                    fresh.append(e)
            # 0.49: a new entity never becomes Suggested or Active by itself – only "Activate" or a person does that
            if known[eid].get("late") and not e.user_set and e.status in (STATUS_INCLUDED, STATUS_SUGGESTED):
                e.status = STATUS_UNKNOWN
            # only what is worth a look counts as new – the same rule as the notification (not disabled, not ignored)
            e.new = not known[eid].get("ack", True) and not e.info.disabled and e.status != STATUS_IGNORED
        self.store.put_obj("entities", "seen", {"first_scan": seen.get("first_scan") or now, "ids": known})
        if fresh:  # 0.49: the log names only entities found for the first time, not every waiting one at each scan
            ids = sorted(e.info.entity_id for e in fresh)
            LOG.info("New entities waiting for a look in Setup: %s", ", ".join(ids[:20]) + (f" (+{len(ids) - 20})" if len(ids) > 20 else ""))
        if fresh:
            names = ", ".join((e.info.name or e.info.entity_id) for e in fresh[:5]) + (f" (+{len(fresh) - 5})" if len(fresh) > 5 else "")
            self.send_notification(self._new_text(len(fresh), names), topic="signals")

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
        return {
            "targets": targets,
            "current": self.store.get_value("notify_target") or "",
            "deviations": self.store.get_value("dev_push") != "off",
            "dev_max": DEV_PUSH_MAX,
            "topics": self.push_topics(),
        }

    def push_topics(self) -> dict:
        """0.48: which kinds of push are on – every topic is on unless the owner switched it off."""
        saved = self.store.get_obj("push", "topics") or {}
        out = {k: saved.get(k) is not False for k in PUSH_TOPICS}
        out["patterns"] = self.store.get_value("dev_push") != "off"  # one switch, kept where 0.20 stored it
        return out

    def set_push_topic(self, body: object) -> dict:
        """0.48: switch one kind of push on or off. Only the fixed topics; the value must be true or false."""
        if not isinstance(body, dict) or body.get("topic") not in PUSH_TOPICS or not isinstance(body.get("on"), bool):
            raise ValueError("topic: one of " + ", ".join(PUSH_TOPICS) + "; on: true/false")
        topic, on = body["topic"], body["on"]
        if topic == "patterns":
            self.store.set_value("dev_push", "on" if on else "off")
        else:
            saved = {k: v for k, v in (self.store.get_obj("push", "topics") or {}).items() if k in PUSH_TOPICS and isinstance(v, bool)}
            saved[topic] = on
            self.store.put_obj("push", "topics", saved)
        return {"topics": self.push_topics()}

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
        if d["kind"] in ("rare", "expected_missing", "contradiction") and _ratings.false_alarms(self._ratings(), now)["quieter"]:
            return  # 0.33: most rated incidents were false alarms – the guard is quieter (only the app shows these)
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
        if self.send_notification((de if self.language == "de" else en)[d["kind"]], topic="patterns"):
            self.store.put_obj("dev_push", day, {"n": cnt["n"] + 1})

    def set_notify(self, target: object) -> dict:
        if target in ("", None):
            self.store.set_value("notify_target", "")
            return {"current": ""}
        if not isinstance(target, str) or not self.NOTIFY_RE.match(target) or target not in self.notify_view()["targets"]:
            raise ValueError("unknown notify service")
        self.store.set_value("notify_target", target)
        return {"current": target}

    def send_notification(self, message: str, test: bool = False, actions: list[dict] | None = None, topic: str | None = None) -> bool:
        target = self.store.get_value("notify_target") or ""
        if not target:
            return False
        if topic and not test and not self.push_topics().get(topic, True):
            return False  # 0.48: the owner switched this kind of push off
        try:
            if actions:
                self.client.notify(target, "Bifrost", message, actions=actions)
            else:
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
        if self._cache_live():
            states = self._all_states()  # 0.49: the live cache – never GET /api/states
        else:
            states = {s["entity_id"]: s for s in self.client.get_states()}  # no live stream: the old full read
            self._full_reads += 1
        self._states = states
        try:
            states, foreign = self._ble_fresh(states, now)
        except Exception:  # noqa: BLE001 – freshness is a correction; without it HA's tracker states stay
            LOG.exception("Bluetooth freshness failed")
            foreign = set()
        signals: list[Signal] = []
        with self._lock:
            ents = list(self.snap.entities.values())
        tot: dict[str, int] = {}
        for e in ents:
            if e.status == STATUS_INCLUDED and e.info.integration:
                tot[e.info.integration] = tot.get(e.info.integration, 0) + 1
        self._int_total = tot
        held = 0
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
            val = st["state"][:255]
            if val in ("unavailable", "unknown") and self.outages.holding(e.info.entity_id, now) and e.info.entity_id in self._last_good:
                val, held = self._last_good[e.info.entity_id][:255], held + 1  # 0.28.1: its source restarts – the last value holds
            signals.append(Signal(e.info.entity_id, e.info.name or e.info.entity_id, e.category, e.role, val, parse_time(st.get("last_changed"), now)))
        try:
            signals += self._numbers_tick(now)
        except Exception:  # noqa: BLE001 – numbers are a bonus, never break the decision
            LOG.exception("Numbers relative to normal failed")
        unreliable = self.brain.unreliable() if self.settings.use_learning else set()
        automated = self.live.automated(timedelta(hours=24), now)
        # 0.26.2: a sleep switch of one person or a group ("children sleep") is a hint for them, not the house's sleep
        # mode; a mode switched by an automation or a schedule never counts (maintainer: only a person's switch counts)
        person_sleep = person_sleep_switches([(s.entity_id, s.name) for s in signals if s.role == "Blocker"], self.brain.people.all())
        for s in signals:
            if s.role == "Blocker" and (s.entity_id in person_sleep or s.entity_id in automated):
                s.role = "Context"
        self.brain.person_sleep, self.brain.automated = person_sleep, automated
        # 0.27.1: a mode "away" that a person switched on (never one switched by a schedule or an automation)
        away = [s for s in signals if s.category == "mode_away" and s.active and s.entity_id not in automated]
        self.settings.away_mode = away[0].name if away else None
        self.settings.away_mode_since = away[0].last_changed if away else None
        # 0.30: holiday mode – a visit that has ended starts the "empty" time again; entries are visits, never suspicious
        self.visit.holiday(bool(away))
        self.brain.holiday = self.visit.on
        if self.visit.left_at and self.settings.away_mode_since and self.visit.left_at > self.settings.away_mode_since:
            self.settings.away_mode_since = self.visit.left_at
        self._special_now(states, now)
        d = decide(signals, self.settings, now, unreliable, automated)
        try:
            self._add_context(d, states, now)
        except Exception:  # noqa: BLE001 – context is optional
            LOG.exception("Pattern/calendar context failed")
        try:
            self._awake_inputs(states, now)  # 0.33: lights switched by hand, somebody briefly outside
        except Exception:  # noqa: BLE001 – a help only
            LOG.exception("Awake hints failed")
        try:
            d, self.extra = self.brain.tick(d, states, now)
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
        try:
            d = self._visit_tick(d, now)
        except Exception:  # noqa: BLE001 – the visit watch is a help only
            LOG.exception("Visit watch failed")
        try:
            d = self._hw_tick(d, now)
        except Exception:  # noqa: BLE001 – a help only
            LOG.exception("Shower check failed")
        try:
            self._air_tick(states, d, now)
        except Exception:  # noqa: BLE001 – a hint only
            LOG.exception("Air / window check failed")
        try:
            d = self._hold_for_outage(d, held, now)
        except Exception:  # noqa: BLE001 – the hold is a correction only
            LOG.exception("Outage hold failed")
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

    # --- alarm system in both directions (0.26) -------------------------------------------------
    def _alarm_cfg(self) -> dict:
        return self.store.get_obj("model", "alarm_cfg") or {}

    def alarm_live(self, states: dict[str, dict] | None = None) -> dict:
        cfg = self._alarm_cfg()
        if not cfg.get("state_entity"):
            return {"configured": False}
        ids = {cfg.get("state_entity"), cfg.get("by_entity")} - {None}
        recent = [e for e in self.store.events_since(datetime.now(UTC) - timedelta(hours=12), limit=2000) if e["entity_id"] in ids]
        return _alarm.live_view(cfg, states if states is not None else self._states, recent)

    def alarm_view(self) -> dict:
        with self._lock:
            cands = sorted(
                (
                    {"entity_id": k, "name": e.info.name or k}
                    for k, e in self.snap.entities.items()
                    if k.split(".", 1)[0] in _alarm.ENTITY_DOMAINS and not k.startswith(("sensor.bifrost_", "binary_sensor.bifrost_"))
                ),
                key=lambda x: x["name"].lower(),
            )
        return {"recommendation": self.alarm_rec, "actual": self.alarm_live(), "config": self._alarm_cfg(), "candidates": cands[:800]}

    def set_alarm(self, body: object) -> dict:
        cfg = _alarm.validate_cfg(body)
        with self._lock:
            known = set(self.snap.entities)
        for k in ("state_entity", "by_entity"):
            if cfg[k] and cfg[k] not in known:
                raise ValueError(f"{k}: unknown entity")
        self.store.put_obj("model", "alarm_cfg", cfg)
        for k in ("state_entity", "by_entity"):  # they must be recorded, so hindsight can use who switched
            if cfg[k]:
                self.update_entity(cfg[k], STATUS_INCLUDED, "proof", None)
        return self.alarm_view()

    # --- numbers relative to their own normal (0.26) ---------------------------------------
    def _numbers_tick(self, now: datetime) -> list[Signal]:
        """Close the minute for every number, record "in use" changes; with the live switch on, numbers that are in use
        for a person's device count like media (they can only keep Bifrost from saying "empty")."""
        inc = self._included()
        for key, r in self.normal.tick(now):
            tr = self.normal.tracks.get(key)
            eid = next(iter(tr.members), key) if tr else key
            ent = inc.get(eid)
            if ent is None:
                continue
            self.store.add_event(now, eid, ent.info.name or eid, ent.category or "", ent.role or "", "in_use", kind=r)
            try:
                self.brain.on_edge({"ts": now, "entity_id": eid, "kind": r, "state": "in_use"})
            except Exception:  # noqa: BLE001
                LOG.exception("Brain could not process an in-use edge")
        if self._normal_saved is None or now - self._normal_saved >= timedelta(minutes=10):
            self._normal_saved = now
            self.store.put_obj("model", "normal", self.normal.dump())
        if self.store.get_value("numbers_live") != "on":
            return []
        out = []
        for key in self.normal.in_use_now():
            tr = self.normal.tracks[key]
            eid = next(iter(tr.members), key)
            ent = inc.get(eid)
            if ent is not None:
                out.append(Signal(eid, ent.info.name or eid, "media", "Evidence", "playing", tr.since or now))
        return out

    def numbers_view(self) -> dict:
        now = datetime.now(UTC)
        names = self._names()
        rows = []
        for key, tr in sorted(self.normal.tracks.items()):
            eid = next(iter(tr.members), key)
            row = self.normal.row(eid, now)
            if row:
                rows.append({**row, "entity_id": eid, "name": names.get(eid, eid), "members": sorted(tr.members)})
        return {"live": self.store.get_value("numbers_live") == "on", "sensitivity": {k: self.normal.sensitivity.get(k, "normal") for k in _normal.KINDS}, "numbers": rows}

    def set_numbers(self, body: object) -> dict:
        if not isinstance(body, dict):
            raise ValueError("invalid body")
        if "live" in body:
            if not isinstance(body["live"], bool):
                raise ValueError("live: true/false")
            self.store.set_value("numbers_live", "on" if body["live"] else "off")
        if "sensitivity" in body:
            self.normal.sensitivity.update(_normal.validate_sensitivity(body["sensitivity"]))
            self.store.put_obj("model", "normal_sensitivity", self.normal.sensitivity)
        return {"live": self.store.get_value("numbers_live") == "on", "sensitivity": self.normal.sensitivity}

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

    # --- v0.3 patterns and calendars --------------------------------------------
    def _names(self) -> dict[str, str]:
        with self._lock:
            return {e.info.entity_id: e.info.name or e.info.entity_id for e in self.snap.entities.values()}

    def request_learn(self, now: datetime | None = None) -> bool:
        """Start learning in its own thread (0.26.2). Learning never runs in the decision loop, and never twice at
        the same time. Returns False when a run is already going."""
        if not self._learn_lock.acquire(blocking=False):
            return False
        self._last_learn = now or datetime.now(UTC)  # also when it fails: the next try comes in 6 h, not every tick

        def run() -> None:
            try:
                self.learn_job(self._last_learn or datetime.now(UTC))
            finally:
                self._learn_lock.release()

        threading.Thread(target=run, name="bifrost-learn", daemon=True).start()
        return True

    def learning_running(self) -> bool:
        return self._learn_lock.locked()

    def learn_job(self, now: datetime) -> None:
        """Mine patterns and learn calendars (every few hours). Never raises."""
        self._last_learn = now
        try:
            self._reconstruct_outages(now)  # 0.32: outages from before 0.28.1, from the stored gap events
        except Exception:  # noqa: BLE001 – a help only
            LOG.exception("Could not rebuild old outages")
        self.brain.outage_log = self.store.get_obj("model", "outages") or []  # 0.28.1: for the sensor doctor
        self.brain.origin_seen = self.origins.dump()  # 0.28.2: timers for the sensor check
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
            # 0.26.2: like the other learners – never learn from Bifrost's own entities, from signals that follow them
            # (echo), or from the motion a running robot causes
            own = ("binary_sensor.bifrost_", "sensor.bifrost_")
            evs = [e for e in evs if e["entity_id"] not in self.brain.echo_ids and not str(e["entity_id"]).startswith(own)]
            try:
                robot = _special.masked_times(evs, self.brain.meta, self.brain.noise_mask, now)
                if robot:
                    evs = [e for e in evs if (e["entity_id"], str(e["ts"])) not in robot]
            except Exception:  # noqa: BLE001 – the robot filter is a help; everyday still learns without it
                LOG.exception("Robot filter for everyday life failed")
            model = _everyday.mine(evs, self._area_of(), now, self.store.get_obj("model", "everyday"))
            self.store.put_obj("model", "everyday", model)
            LOG.info("Everyday life: %d patterns from %d days", len(model["patterns"]), model["days"])
        except Exception:  # noqa: BLE001
            LOG.exception("Everyday life learning failed")

    def _add_context(self, d: Decision, states: dict, now: datetime) -> None:
        """Add calendar hints to the reasons (context only – never changes the state)."""
        if self.options.get("learn_calendars", True):
            active = [str((st.get("attributes") or {}).get("message", "")) for eid, st in states.items() if eid.startswith("calendar.") and st.get("state") == "on"]
            self.brain.cal_active = active[:20]  # 0.50: for the day type (workday / weekend / holiday); kept in memory only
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
            # 0.51: not stored – retry_language() asks Home Assistant again later, so a slow start never fixes English
            LOG.info("Home Assistant language not available (%s) – English until Home Assistant answers", err)
            return "en"
        self.store.set_value("language", lang)
        return lang

    def retry_language(self) -> None:
        """0.51: when the first start had no answer from Home Assistant, take its language once it answers."""
        if self.store.get_value("language") in i18n.LANGUAGES:
            return
        try:
            cfg = self.client.get_config()
        except Exception:  # noqa: BLE001 – try again next time
            return
        lang = i18n.normalize(cfg.get("language") if isinstance(cfg, dict) else None)
        self.store.set_value("language", lang)
        self.language = lang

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

    PETS = ("none", "yes")  # 0.48: pets yes or no – the kind of pet makes no difference
    PETS_OLD = ("cat", "dog", "other")  # stored before 0.48: means "yes"

    def _load_pets(self) -> None:
        try:
            v = json.loads(self.store.get_value("pets") or "{}")
        except ValueError:
            v = {}
        old = v.get("kind") if isinstance(v, dict) else None
        kind = "yes" if old in self.PETS_OLD else old if old in self.PETS else "none"
        free = [x for x in (v.get("pet_free") or []) if isinstance(x, str)] if isinstance(v, dict) else []
        self.settings.pets, self.settings.pet_free = kind, frozenset(free[:500])
        if hasattr(self, "brain"):  # at start the brain is built later and reads the settings itself
            self.brain.pets, self.brain.pet_free = kind, self.settings.pet_free  # 0.26.2: hindsight and sleep know the pets

    def _motion_floors(self) -> dict[str, list[str]]:
        """Motion sensors (category motion, included) per floor – for "pets reach this floor"."""
        out: dict[str, list[str]] = {}
        area_floor = {a: f for f, areas in self._floor_areas().items() for a in areas} if hasattr(self, "_floor_areas") else {}
        with self._lock:
            ents = list(self.snap.entities.values())
        for e in ents:
            if e.category == "motion" and e.info.entity_id.startswith("binary_sensor."):
                out.setdefault(area_floor.get(e.info.area or "", "") or "", []).append(e.info.entity_id)
        return out

    def pets_view(self) -> dict:
        marks = self.store.get_obj("pets", "marks") or {}
        floors = {f or "–": {"sensors": len(s), "pet_free": sum(1 for x in s if x in self.settings.pet_free)} for f, s in self._motion_floors().items()}
        return {"kind": self.settings.pets, "pet_free": sorted(self.settings.pet_free), "marks": marks, "floors": floors}

    def set_pets(self, body: object) -> dict:
        """{on: true/false} (pets yes or no) and/or {entity_id, reach: true/false} – whether pets reach a motion sensor."""
        if not isinstance(body, dict):
            raise ValueError("expected an object")
        free = set(self.settings.pet_free)
        kind = self.settings.pets
        if "on" in body:
            if not isinstance(body["on"], bool):
                raise ValueError("on: true or false")
            kind = "yes" if body["on"] else "none"
        if "kind" in body:  # before 0.48 – a kind of pet still means "yes"
            if body["kind"] not in (*self.PETS, *self.PETS_OLD):
                raise ValueError("kind: none or yes")
            kind = "none" if body["kind"] == "none" else "yes"
        if "entity_id" in body:
            eid = body.get("entity_id")
            if not isinstance(eid, str) or not re.match(r"^binary_sensor\.[a-z0-9_]{1,200}$", eid) or not isinstance(body.get("reach"), bool):
                raise ValueError("expected {entity_id: binary_sensor…, reach: true/false}")
            (free.discard if body["reach"] else free.add)(eid)
        if "floor" in body:
            # 0.26.2: "pets reach this floor" yes/no for all motion sensors of a floor at once
            fl = body.get("floor")
            floors = self._motion_floors()
            if not isinstance(fl, str) or fl not in floors or not isinstance(body.get("reach"), bool):
                raise ValueError("expected {floor: <floor name>, reach: true/false}")
            for eid in floors[fl]:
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
        # 0.26 alarm system → Bifrost: armed by a person is proof "away", switched off by a person proof "home" (30 min)
        av = self.alarm_live(states)
        if av.get("configured") and av.get("by") == _alarm.BY_PERSON and av.get("entity") not in self.brain.echo_ids and not self.settings.proof:
            since = parse_time(av.get("since"), now) if av.get("since") else now
            if av.get("state") == _alarm.ARMED:
                self.settings.proof = {"name": "Alarm system armed by a person", "means": "away", "since": since}
            elif av.get("state") == _alarm.OFF and now - since <= _alarm.HOME_PROOF:
                self.settings.proof = {"name": "Alarm system switched off by a person", "means": "home", "since": since}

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
            if (model.get("sides", {}).get(entity_id) or {}).get("side") not in ("outside", "transition"):
                self._window_events(self.windows.motion_inside(entity_id, ts))
            return
        if cat != "openings":
            return
        kind = _mv.contact_kind(entity_id.split(".", 1)[0], ent.info.device_class)
        entrance = any(x.get("door") == entity_id for x in model.get("entrances", []))
        if entrance:
            self._last_entry = {"door": entity_id, "ts": ts}  # 0.37: where a visitor stands on the map
        with self._lock:
            state = self.snap.decision.state if self.snap.decision else None
        if (self.brain.meta.get(entity_id) or {}).get("window") and state in ("away", "probably_away"):
            # 0.27.1 (maintainer): a window that opens while the house is empty is an incident (high). Bifrost only
            # reports it – it never switches anything.
            self._window_events([{"kind": "empty_open", "window": entity_id, "ts": ts}])
            return
        if kind in ("window", "opening") or (kind == "door" and not entrance):
            asleep = state == "asleep"
            pets = None
            if self.settings.pets != "none":
                pets = {e for e, m in self.brain.meta.items() if m.get("category") == "motion" and e not in self.settings.pet_free}
            self._window_events(self.windows.window_open(entity_id, ts, asleep, pets))

    # --- 0.33: short way out and awake hints --------------------------------------------------------
    def _side(self, eid: str) -> str | None:
        return ((self.brain.detector.model or {}).get("sides", {}).get(eid) or {}).get("side")

    def _exit_edge(self, entity_id: str, cat: str | None, kind: str, ts: datetime) -> None:
        if not self.options.get("short_exit", True):
            return
        if cat == "motion" and kind in ("on", "off"):
            self.exits.motion(entity_id, self._side(entity_id), ts, kind == "on")
        elif cat == "openings" and kind == "on":
            self.exits.opening(entity_id, ts)

    def short_exit_for(self, opening: str, ts: datetime) -> dict | None:
        return self.exits.explained(opening, ts) if self.options.get("short_exit", True) else None

    def _awake_inputs(self, states: dict, now: datetime) -> None:
        manual = {}
        for eid, sig in list(self.live.last.items()):
            if sig.origin != PERSON or ((states.get(eid) or {}).get("state") or "").lower() != "on":
                continue
            if eid.startswith("light.") or (self.brain.meta.get(eid) or {}).get("category") == "manual":
                manual[eid] = sig.ts
        self.brain.manual_on = manual
        self.exits.tick(now)
        self.brain.outside = self.exits.outside_now(now) if self.options.get("short_exit", True) else None
        self.brain.exit_explain = self.short_exit_for

    def _window_events(self, events: list[dict]) -> None:
        names = self._names()
        for ev in events:
            w = names.get(ev["window"], ev["window"])
            at = ev["ts"].astimezone().strftime("%H:%M")
            if ev["kind"] == "entry" and (ex := self.short_exit_for(ev["window"], ev["ts"])):
                # 0.33: the same opening was used to go out a few minutes ago – info only, no alarm
                self.windows.alarm = None
                out_at = ex["at"].astimezone().strftime("%H:%M")
                LOG.info("Window entry explained by a short way out at %s through %s", out_at, ev["window"])
                self.store.add_event(ev["ts"], "bifrost.short_exit", f"Short way out at {out_at} through {w} – the same person came back", "info", "", "back", kind="info")
                continue
            if ev["kind"] == "entry" and (exc := self._known_exception(ev["window"], ev["ts"])):
                self.windows.alarm = None
                LOG.info("Window entry explained by the known exception %s", exc.get("name"))
                self.store.add_event(ev["ts"], "bifrost.known_exception", f"Known exception: {exc.get('name')}", "info", "", "back", kind="info")
                continue
            if ev["kind"] == "entry":
                LOG.warning("Window entry while asleep: %s at %s, then motion at %s", ev["window"], at, ev["sensor"])
                dev = self.brain.inbox.deviation(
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
                self.send_notification(txt, actions=self._rate_actions(dev["id"]), topic="security")
            elif ev["kind"] == "empty_open":
                LOG.warning("Window opened while the house is empty: %s at %s", ev["window"], at)
                self.brain.inbox.deviation(
                    "unexplained",
                    f"window_empty|{ev['window']}|{ev['ts'].isoformat()[:16]}",
                    {"door": ev["window"], "ts": ev["ts"].isoformat(), "detail": "window opened while the house is empty", "level": "high"},
                    ev["ts"],
                )
                txt = f"Vorfall: {w} wurde um {at} geöffnet, während niemand daheim ist." if self.language == "de" else f"Incident: {w} opened at {at} while nobody is home."
                self.send_notification(txt, topic="security")
            elif ev["kind"] == "quiet_open":
                txt = f"{w} wurde um {at} geöffnet, während alle schlafen." if self.language == "de" else f"{w} opened at {at} while everyone sleeps."
                self.send_notification(txt, topic="security")

    def window_tick(self, now: datetime) -> None:
        self._window_events(self.windows.tick(now))
        a = self.windows.alarm
        on = self.windows.alarm_on(now)
        if not self.options.get("publish_entities", True):
            return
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
            out = e.to_dict()
        self.want.touch()  # 0.49: Activate → read live, Off → no longer read (after 2 s of quiet)
        return out

    # --- views for the web UI ------------------------------------------------------
    def status_view(self) -> dict:
        with self._lock:
            d, at, err, err_since = self.snap.decision, self.snap.decided_at, self.snap.error, self.snap.error_since
        return {
            "error_since": err_since.isoformat() if err_since else None,
            "bridge": self._bridge_state(),
            "bridge_link": self.link_view(),  # 0.27.4: the status banner
            "visit": self.visit.view(),  # 0.30
            "version": __version__,
            "daylight": daylight(self._states, self.weather_cfg() if hasattr(self, "weather_cfg") else None),  # 0.36.4: design "time of day"
            "language": self.language,
            "shadow_mode": bool(self.options.get("shadow_mode", True)),
            "decided_at": at.isoformat() if at else None,
            "error": err,
            "decision": None if not d else {**asdict(d), "label": STATE_LABEL.get(d.state, d.state), "last_activity": d.last_activity.isoformat() if d.last_activity else None},
            "history": self.store.history(24, with_start=True),  # 0.51: with the state at the left edge
            "moves": self.moves_24h(),  # 0.48: doors used and people who left or came, for the 24 h bar
            "lanes": self.history_lanes(),  # 0.51: one lane per household person
            "unassigned_home": list(getattr(self.brain, "unassigned_home", []))[:10],
            "stream": self.stream_view(),
            "guard": {k: (self.extra or {}).get(k) for k in ("checks", "suspicion", "unknown_min", "people_inside_min", "in_progress", "learning", "questions")},
            "ledger": (self.extra or {}).get("ledger"),
            "probabilities": (self.extra or {}).get("probabilities"),
            "score": (self.brain.hind or {}).get("score"),
            "state_since": self.machine.view(),
            "alarm": {"recommendation": self.alarm_rec, "actual": self.alarm_live()},
            "new_entities": sum(1 for e in self.snap.entities.values() if e.new),
            "work": self._work(),
            "capability": self.brain.detector.model.get("capability", {}),
        }

    def moves_24h(self) -> list[dict]:
        """0.48: who left or came in the last 24 h (a person's phone or tracker) and every door the house map knows
        was used to go out or come in – also by people without a phone, so a child that left shows on the bar."""
        now = datetime.now(UTC)
        owners = self.brain._tracker_owner()
        out: list[dict] = []
        for e in self.store.events_of([*owners, "bifrost.block"], now - timedelta(hours=24), limit=400):
            if e["entity_id"] == "bifrost.block":
                kind, _, door = (e.get("state") or "").partition(":")
                if kind in ("exit", "entry", "door_used") and door:
                    name = (self.brain.meta.get(door) or {}).get("name") or door
                    out.append({"ts": e["ts"], "kind": "out" if kind != "entry" else "in", "door": name, "who": None})
            elif e.get("kind") in ("home", "away"):
                out.append({"ts": e["ts"], "kind": "in" if e["kind"] == "home" else "out", "door": None, "who": owners[e["entity_id"]][1]})
        out = sorted(out, key=lambda x: x["ts"])[-400:]
        no_dev = [r["name"] for r in history24.lanes(((self.extra or {}).get("ledger") or {}).get("people", [])) if not r["device"]]
        return history24.guess_names(out, no_dev)  # 0.51: a name for door moves – display only

    def history_lanes(self) -> list[dict]:
        """0.51: household people for the lanes of the 24 h history (name, has a device, state now)."""
        return history24.lanes(((self.extra or {}).get("ledger") or {}).get("people", []))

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
            "learning": self.learning_running(),
            "learn_steps": self.brain.learn_steps,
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
        outside = {e for e, v in (model.get("sides") or {}).items() if v.get("side") == "outside"}
        blockers_in = [(e["entity_id"], e["name"]) for e in ents if e.get("category") == "mode_home"]
        person_sleep = person_sleep_switches(blockers_in, self.brain.people.all())
        items = opt_suggestions(ents, model.get("roles", {}), model.get("doctor", []), dismissed, self.brain.value, outside, person_sleep, self._floor_groups())
        try:
            red = opt_blockers(self._blocker_context(ents, model, dismissed, person_sleep), datetime.now(UTC))
        except Exception:  # noqa: BLE001 – the red list is a help; the normal suggestions still show
            LOG.exception("Building the blocker suggestions failed")
            red = []
        return {"items": red + items, "blockers": len(red), "dismissed": len(dismissed)}

    def _floor_groups(self) -> set[str]:
        try:
            v = json.loads(self.store.get_value("floor_groups") or "[]")
        except ValueError:
            v = []
        return {x for x in v if isinstance(x, str)}

    def set_floor_group(self, body: object) -> dict:
        """0.26.2: a motion signal that is a whole floor or zone (stays on long) – it still says "somebody is home",
        but it never keeps the night awake (sleep quiet)."""
        if not isinstance(body, dict) or not isinstance(body.get("entity_id"), str) or not re.match(r"^binary_sensor\.[a-z0-9_]{1,200}$", body["entity_id"]) or not isinstance(body.get("on"), bool):
            raise ValueError("expected {entity_id: binary_sensor…, on: true/false}")
        cur = self._floor_groups()
        (cur.add if body["on"] else cur.discard)(body["entity_id"])
        self.store.set_value("floor_groups", json.dumps(sorted(cur)[:500]))
        self.brain.floor_groups = frozenset(cur)
        return {"floor_groups": sorted(cur)}

    def _blocker_context(self, ents: list[dict], model: dict, dismissed: set[str], person_sleep: set[str]) -> dict:
        """Everything the red suggestions need, from what Bifrost already knows."""
        now = datetime.now(UTC)
        states = getattr(self, "_states", {}) or {}
        names = {e["entity_id"]: e["name"] for e in ents}
        used = [e for e in ents if e.get("status") == STATUS_INCLUDED]

        def hours_since(eid: str) -> float | None:
            lc = (states.get(eid) or {}).get("last_changed")
            return round((now - parse_time(lc, now)).total_seconds() / 3600, 1) if lc else None

        # people: how long their sources said "home" in the last 4 days
        people = []
        since = now - timedelta(days=4)
        evs = [e for e in self.store.events_since(since, limit=60000) if e.get("kind") in ("on", "off", "home", "away")]
        first = min((parse_time(e["ts"], now) for e in evs), default=now)
        span = max(1.0, (now - max(first, since)).total_seconds())
        for p in self.brain.people.all():
            if not p.sources:
                continue
            on_s = 0.0
            for src in p.sources:
                cur = None
                mine = sorted((e for e in evs if e["entity_id"] == src), key=lambda e: parse_time(e["ts"], now))
                if not mine:
                    # no change in the window: the current state held the whole time
                    if str((states.get(src) or {}).get("state")) in ("on", "home"):
                        on_s += span
                    continue
                if mine[0]["kind"] in ("off", "away"):
                    cur = max(since, first)  # it was "home" before its first change
                for e in mine:
                    t = min(now, max(since, parse_time(e["ts"], now)))  # only the window, never the future
                    if e["kind"] in ("on", "home"):
                        cur = cur or t
                    elif cur is not None:
                        on_s += max(0.0, (t - cur).total_seconds())
                        cur = None
                if cur is not None:
                    on_s += max(0.0, (now - cur).total_seconds())
            people.append(
                {
                    "id": p.id,
                    "name": p.name,
                    "kind": p.kind,
                    "source": ", ".join(names.get(s, s) for s in p.sources[:2]),
                    "home_share": min(1.0, on_s / span / max(1, len(p.sources))),
                    "home_min": round(on_s / 60 / max(1, len(p.sources))),
                    "days": round(span / 86400, 1),
                }
            )
        timers = opt_timers(self.origins.dump(), self.brain.meta, names)
        ps_block = [{"entity_id": e["entity_id"], "name": e["name"], "category": e.get("category")} for e in used if e["entity_id"] in person_sleep and e.get("role") == "Blocker"]
        long_b = []
        stuck = []
        for e in used:
            st = (states.get(e["entity_id"]) or {}).get("state")
            h = hours_since(e["entity_id"])
            if h is None or st != "on":
                continue
            if e.get("role") == "Blocker" and h >= 24:
                long_b.append({"entity_id": e["entity_id"], "name": e["name"], "hours": h, "state": st})
            if e.get("category") == "motion" and h >= 12 and e["entity_id"] not in self._floor_groups():
                stuck.append({"entity_id": e["entity_id"], "name": e["name"], "hours": h, "area": e.get("area"), "category": e.get("category")})
        pets = self.pets_view()
        pet_free = set(self.settings.pet_free)
        act_no_pet = sum(1 for e in used if e.get("category") in ("manual", "media", "openings") or (e.get("category") == "motion" and e["entity_id"] in pet_free))
        d = self.snap.decision
        return {
            "dismissed": dismissed,
            "learn_steps": self.brain.learn_steps,
            "pets": pets,
            "people": people,
            "timers": timers,
            "person_sleep_blockers": ps_block,
            "long_blockers": long_b,
            "stuck": stuck,
            "entrances": {"doors": len(model.get("doors", [])), "with_direction": sum(1 for x in model.get("entrances", []) if x.get("direction")), "days": self.brain.learning_phase(now)["days"]},
            "activity_without_pets": act_no_pet,
            "bridge_entities": getattr(self, "bridge_entities_ok", None) if self.options.get("publish_entities", True) else None,
            "outlet_mode": self.out.mode,
            "health": d.data_health if d else None,
            "missing": [names.get(e, e) for e in (getattr(d, "missing", None) or [])],
        }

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

    def _usage(self, e: ScannedEntity, now: datetime, live_on: bool = False) -> dict:
        """0.26: in plain words how Bifrost uses this signal (shown in the Signals list)."""
        if e.status != STATUS_INCLUDED or not e.category:
            return {"how": "off"}
        kind, _counter = _normal.kind_of(e.info.domain, e.info.device_class, e.info.unit, e.info.entity_id)
        if kind:
            row = self.normal.row(e.info.entity_id, now) or {}
            keys = ("unit", "median", "threshold", "learning_days", "silent", "in_use", "role", "merged")
            live = live_on and bool(row.get("live"))
            return {"how": "number", "kind": kind, **{k: row.get(k) for k in keys}, "live": live}
        direct = e.category in ACTIVITY_CATEGORIES or e.info.domain in ("device_tracker", "person") or e.role in ("Blocker", "Truth", "Trigger") or e.category == "proof"
        return {"how": "decision" if direct else "patterns", "onoff": e.info.domain in ("binary_sensor", "switch", "input_boolean", "light", "fan", "cover", "lock")}

    def entities_view(self) -> dict:
        now = datetime.now(UTC)
        live_on = self.store.get_value("numbers_live") == "on"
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
                    "use": self._usage(e, now, live_on),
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
        st = self.state_of(entity_id)  # 0.49: cache or snapshot, else one single read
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
        today = self.brain.day_type(datetime.now(UTC))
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
                "back": _returns.view(self.brain.returns, p.name, today),  # 0.50: usual return today
            })  # fmt: skip
        return {
            "people": out,
            "unknown_min": led.get("unknown_min", 0),
            "household_calendars": [names.get(e, e) for e in self.brain.people.household_calendars()],
            "shared_access": self.brain.people.shared_access(),
            "timing": {k: v for k, v in self.brain.timing.items() if not k.startswith("_")},
            "located": sorted({r["person"] for r in (self._ble_rows or []) if r.get("whyhere")}),  # 0.51: "Why here?" button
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

    def incidents_view(self) -> dict:
        now = datetime.now(UTC)
        items = self.brain.incidents_view(now)
        ratings = self._ratings()
        by_id = {r["incident"]: r for r in ratings}
        fa = _ratings.false_alarms(ratings, now)
        for it in items:
            r = by_id.get(it["id"])
            if r:  # 0.33: rated by the owner – explained, with its label
                it.update(status="explained" if r["verdict"] != "suspicious" else it["status"], rating={k: r.get(k) for k in ("verdict", "person", "name", "at")})
                if r.get("name"):
                    it["label"] = r["name"]
                continue
            sig = _ratings.signature(it, self._had_way_out(it))
            ll = _ratings.looks_like(sig, ratings)
            if ll:  # the same harmless pattern again – lower score
                it["looks_like"] = ll
                it["score"] = max(0, it["score"] - min(30, 10 * ll["n"]))
            if fa["quieter"]:
                it["score"] = max(0, it["score"] - 15)
        return {
            "items": items,
            "names": self._names(),
            "questions": self.questions_view(),
            "people": [{"id": p.id, "name": p.name} for p in self.brain.people.all()],
            "false_alarms": fa,
            "proposals": _ratings.proposals(ratings, self._incident_exceptions()),
            "exceptions": self._incident_exceptions(),
        }

    # --- 0.33: rate incidents and learn from them -----------------------------------------------------
    VERDICT_LABEL = {"me": "one of us", "visitor": "visitor", "pet": "pet / disturbance", "unknown": "don't know", "suspicious": "really suspicious"}

    def _ratings(self) -> list[dict]:
        return self.store.list_objs("incident_rating")

    def _incident_exceptions(self) -> list[dict]:
        return self.store.list_objs("incident_exc")

    def _had_way_out(self, incident: dict) -> bool:
        """Somebody went out from inside through the incident's opening within 60 min before (from the stored events)."""
        door = next((s["entity"] for s in incident.get("stages", []) if s.get("stage") == "access" and s.get("entity")), None)
        try:
            t0 = datetime.fromisoformat(incident["ts"])
        except (KeyError, TypeError, ValueError):
            return False
        if not door:
            return False
        evs = sorted(self.store.events_since(t0 - timedelta(minutes=65), limit=5000), key=lambda e: e["ts"])
        sides = (self.brain.detector.model or {}).get("sides", {})
        inside = [
            parse_time(e["ts"], t0)
            for e in evs
            if e.get("kind") == "on" and (self.brain.meta.get(e["entity_id"]) or {}).get("category") == "motion" and (sides.get(e["entity_id"]) or {}).get("side") not in ("outside", "transition")
        ]
        for e in evs:
            t = parse_time(e["ts"], t0)
            if e["entity_id"] == door and e.get("kind") == "on" and timedelta(minutes=1) < t0 - t <= timedelta(minutes=60):
                if any(timedelta(0) <= t - x <= timedelta(minutes=2) for x in inside):
                    return True
        return False

    def rate_incident(self, body: object) -> dict:
        iid, verdict, person, name = _ratings.validate(body)
        now = datetime.now(UTC)
        inc = next((x for x in self.brain.incidents_view(now) if x["id"] == iid or any(d["id"] == iid for d in x.get("items", []))), None)
        if inc is None:
            raise ValueError("unknown incident")
        if person and self.brain.people.get(person) is None:
            raise ValueError("unknown person")
        sig = _ratings.signature(inc, self._had_way_out(inc))
        rec = {"incident": inc["id"], "verdict": verdict, "person": person, "name": name, "at": now.isoformat(), "ts": inc["ts"], "sig": sig}
        self.store.put_obj("incident_rating", inc["id"], rec)
        label = name or self.VERDICT_LABEL[verdict]
        for d in inc.get("items", []):  # the deviations of this incident are explained (or stay open when really suspicious)
            dev = self.store.get_obj("deviation", d["id"]) or d
            dev.update(status="open" if verdict == "suspicious" else "explained", label=label)
            self.store.put_obj("deviation", d["id"], dev)
        if verdict in ("me", "visitor"):  # a learning label like an inbox answer: somebody was home at that time
            self.store.put_obj(
                "label", f"{inc['ts']}_{iid[-6:]}", {"ts": inc["ts"], "said": "home", "actual": "home", "source": "incident", "learned": ["incident"], **({"person": person} if person else {})}
            )
            self.brain._corr_cache = (None, None)
        ratings = self._ratings()
        return {"incident": inc["id"], "verdict": verdict, "label": label, "false_alarms": _ratings.false_alarms(ratings, now), "proposals": _ratings.proposals(ratings, self._incident_exceptions())}

    def incident_exception(self, body: object) -> dict:
        """Accept a proposed narrow exception (name, door, night) or delete one."""
        if not isinstance(body, dict) or not isinstance(body.get("on"), bool):
            raise ValueError("expected {name, door, night, on}")
        name, door, night = body.get("name"), body.get("door"), body.get("night")
        if not isinstance(name, str) or not _ratings.NAME_RE.match(name) or not isinstance(door, str) or not re.match(r"^[a-z_]+\.[a-z0-9_]+$", door) or not isinstance(night, bool):
            raise ValueError("invalid exception")
        key = f"{name}|{door}|{int(night)}"
        if body["on"]:
            if not any(p["name"] == name and p["door"] == door and p["night"] == night for p in _ratings.proposals(self._ratings(), self._incident_exceptions())):
                raise ValueError("only a proposed exception can be added")
            self.store.put_obj("incident_exc", key, {"name": name, "door": door, "night": night, "since": datetime.now(UTC).isoformat()})
        else:
            self.store.del_obj("incident_exc", key)
        return {"exceptions": self._incident_exceptions()}

    def _known_exception(self, door: str, ts: datetime) -> dict | None:
        """A known exception explains an entry only after a way out from inside (never without one)."""
        for exc in self._incident_exceptions():
            way_out = self.exits.explained(door, ts, loose=True) is not None
            if _ratings.exception_applies(exc, door, ts, way_out):
                return exc
        return None

    # --- 0.33: inside, outside, transition – the house map is the truth ---------------------------------
    def _area_side_override(self) -> dict[str, str]:
        return self.store.get_obj("model", "area_side") or {}

    def apply_sides(self) -> dict[str, dict]:
        with self._lock:
            sensors = {eid: e.info.area for eid, e in self.snap.entities.items() if e.status == STATUS_INCLUDED and e.category == "motion"}
            areas = dict(self.floors)
        geo = _sides.geo_sides(sensors, self._maps(), areas, self._area_side_override())
        self.brain.set_geo_sides(geo, datetime.now(UTC))
        return geo

    def set_area_side(self, body: object) -> dict:
        """The owner's side per area: inside / outside / transition, or auto (the map and the area decide)."""
        if not isinstance(body, dict) or not isinstance(body.get("area"), str) or body.get("side") not in (*_sides.SIDES, "auto"):
            raise ValueError("expected {area, side: inside|outside|transition|auto}")
        with self._lock:
            known = set(self.floors)
        if body["area"] not in known:
            raise ValueError("unknown area")
        cur = self._area_side_override()
        if body["side"] == "auto":
            cur.pop(body["area"], None)
        else:
            cur[body["area"]] = body["side"]
        self.store.put_obj("model", "area_side", dict(list(cur.items())[-300:]))
        self.apply_sides()
        return {"area_side": cur}

    def sides_view(self) -> dict:
        names = self._names()
        sides = (self.brain.detector.model or {}).get("sides", {})
        with self._lock:
            areas = sorted(a for a in self.floors if a)
            area_of = {eid: e.info.area for eid, e in self.snap.entities.items() if e.status == STATUS_INCLUDED and e.category == "motion"}
        rows = [
            {"entity_id": eid, "name": names.get(eid, eid), "area": area_of.get(eid), "side": v.get("side"), "source": v.get("source") or "learned", "learned": v.get("learned")}
            for eid, v in sides.items()
            if eid in area_of
        ]
        return {"sensors": sorted(rows, key=lambda r: (r["area"] or "~", r["name"])), "areas": areas, "override": self._area_side_override()}

    def _rate_actions(self, dev_id: str) -> list[dict]:
        de = self.language == "de"
        return [
            {"action": f"BIFROST_RATE|{dev_id}|me", "title": "Das war ich / wir" if de else "It was us"},
            {"action": f"BIFROST_RATE|{dev_id}|visitor", "title": "Besuch" if de else "Visitor"},
            {"action": f"BIFROST_RATE|{dev_id}|suspicious", "title": "Verdächtig" if de else "Suspicious"},
        ]

    def _action_kw(self) -> dict:
        """0.33: rating actions from HA – only for a client that knows them (older clients and test doubles do not)."""
        try:
            ok = "on_action" in inspect.signature(self.client.stream_state_changes).parameters
        except (TypeError, ValueError):
            ok = False
        return {"on_action": self.on_action} if ok else {}

    def on_action(self, event_type: str, data: dict) -> None:
        """A push action ("BIFROST_RATE|<incident>|<verdict>") or the HA event bifrost_rate_incident."""
        try:
            if event_type == "mobile_app_notification_action":
                act = str(data.get("action") or "")
                if not act.startswith("BIFROST_RATE|"):
                    return
                parts = act.split("|")
                if len(parts) != 3:
                    return
                body = {"incident": parts[1], "verdict": parts[2]}
            else:
                body = {k: data.get(k) for k in ("incident", "verdict", "person", "name") if data.get(k) is not None}
            self.rate_incident(body)
        except ValueError as err:
            LOG.warning("Incident rating from Home Assistant ignored: %s", err)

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
            old = cur.get(pid)
            self.store.del_obj("pattern_entity", pid)
            if old:
                # 0.27.1 (maintainer): switched off in Bifrost = removed from Home Assistant
                self.out.uids[f"binary_sensor.bifrost_{old}"] = _pattern_uid(pid)
                self.out.remove(f"binary_sensor.bifrost_{old}")
            return {"id": pid, "on": False}
        slug = slug or cur.get(pid) or _house.default_slug(items[pid])
        if taken.get(slug) not in (None, pid):
            # 0.26.2: the suffix is cleaned too – a pattern id may contain a dot ("…binary_sensor.door")
            slug = (slug[:34] + "_" + re.sub(r"[^a-z0-9_]", "_", pid[-5:].lower())).strip("_")
        old = cur.get(pid)
        if old and old != slug and not self.out.bridge_ready:
            self.out.remove(f"binary_sensor.bifrost_{old}")  # MQTT fallback: the old entity must not stay behind
        self.store.put_obj("pattern_entity", pid, {"id": pid, "slug": slug})
        return {"id": pid, "on": True, "slug": slug, "entity_id": f"binary_sensor.bifrost_{slug}"}

    def pattern_ha_names(self) -> dict[str, dict]:
        """0.27.1: pattern id → the entity id and name the owner gave it in Home Assistant (bridge entities only)."""
        try:
            reg = (self.client.registries() or {}).get("entities", []) if hasattr(self.client, "registries") else []
        except Exception:  # noqa: BLE001
            return {}
        by_uid = {str(e.get("unique_id")): e for e in reg if e.get("platform") == "bifrost_bridge"}
        out = {}
        for pid in self.pattern_entities():
            e = by_uid.get("bifrost_" + _pattern_uid(pid))
            if e:
                out[pid] = {"entity_id": e.get("entity_id"), "name": e.get("name") or e.get("original_name")}
        return out

    def publish_pattern_entities(self, now: datetime) -> None:
        chosen = self.pattern_entities()
        if not chosen:
            return
        items = self._pattern_items()
        prog = self.brain.routine_progress(now)
        led = {r["id"]: r for r in ((self.extra or {}).get("ledger") or {}).get("people", [])}
        cache: dict = {}  # today's events, read once per tick
        for pid, slug in chosen.items():
            self.out.uids[f"binary_sensor.bifrost_{slug}"] = _pattern_uid(pid)  # 0.27.1: fixed key, renames keep it
            try:
                self._publish_one_pattern(pid, slug, items, prog, led, now, cache)
            except HAError as err:
                LOG.warning("Publishing pattern entity failed: %s", err)
            except Exception:  # noqa: BLE001 – 0.26.2: one pattern must never fail the evaluation (and the safety entities)
                LOG.exception("Publishing pattern entity %s failed", slug)

    def _publish_one_pattern(self, pid: str, slug: str, items: dict, prog: dict, led: dict, now: datetime, cache: dict) -> None:
        it = items.get(pid)
        attrs = {"attribution": "Bifrost", "icon": "mdi:timeline-check", "pattern_id": pid, "friendly_name": f"Bifrost pattern {slug}"}
        if it is None:
            # 0.26.2: "unavailable" is no valid payload for an on/off entity (HA ignores it and keeps the old value)
            state, attrs = "off", {**attrs, "reason": "pattern no longer recognised", "recognised": False}
        elif it["type"] == "routine":
            pr = prog.get(pid, 0.0)
            state = "on" if pr >= 1 else "off"
            attrs.update(progress=pr, goal=it.get("goal"), who=it.get("who"), precision=it.get("precision"), seen=it.get("seen"))
        elif it["type"] == "everyday":
            if "today" not in cache:
                midnight = now.astimezone().replace(hour=0, minute=0, second=0, microsecond=0)
                cache["today"] = self.store.events_since(midnight, limit=20000)
            on, extra = _everyday.active_now(it, now, cache["today"])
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
        self.out.set_state(f"binary_sensor.bifrost_{slug}", state, attrs)

    def recognition_view(self) -> dict:
        return {
            **self.brain.recognition_view(self._names()),
            "in_progress": (self.extra or {}).get("in_progress", []),
            "names": self._names(),
            "entities": self.pattern_entities(),
            "ha_names": self.pattern_ha_names() if self.out.bridge_ready else {},  # 0.27.1: names given in HA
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
        self._rebuild()  # 0.49: an answer can switch a signal on or off – no scan from HA needed
        if q.get("type") == "ble_moved" and answer == "yes":
            # 0.25.4: the placed device was moved – no longer a reference until it is placed again
            self.ble.set_reference({"address": (q.get("facts") or {}).get("address", ""), "on": False})
        if q.get("type") == "side_conflict" and answer == "no":
            # 0.33: "is the map right?" – no: the learned side wins for this sensor's area (the owner can change it in Setup)
            f = q.get("facts") or {}
            with self._lock:
                e = self.snap.entities.get(f.get("sensor") or "")
            if e is not None and e.info.area and f.get("learned") in _sides.SIDES:
                self.set_area_side({"area": e.info.area, "side": f["learned"]})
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
        if self.cache.ready:
            states = list(self.cache.all().values())  # 0.49: the first full answer of the stream – no GET /api/states
        else:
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

    OUTAGE_DEFAULTS = {"min_entities": 5, "window_s": 10, "hold_min": 10}

    def outage_settings(self) -> dict:
        cfg = self.store.get_obj("model", "outage_settings") or {}
        return {k: cfg.get(k, v) for k, v in self.OUTAGE_DEFAULTS.items()}

    def _apply_outage_settings(self) -> None:
        c = self.outage_settings()
        self.outages.configure(int(c["min_entities"]), float(c["window_s"]), float(c["hold_min"]) * 60)

    def set_outage_settings(self, body: object) -> dict:
        """0.28.1: minimum entities and time window for a source outage, longest hold of the decision."""
        if not isinstance(body, dict):
            raise ValueError("invalid body")
        cur = self.outage_settings()
        for key, lo, hi in (("min_entities", 2, 50), ("window_s", 2, 120), ("hold_min", 1, 60)):
            if key in body:
                v = body[key]
                if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
                    raise ValueError(f"{key}: {lo}–{hi}")
                cur[key] = v
        self.store.put_obj("model", "outage_settings", cur)
        self._apply_outage_settings()
        return cur

    def outages_view(self) -> dict:
        now = datetime.now(UTC)
        stored = self.store.get_obj("model", "outages") or []
        rec = [o for o in stored if o.get("reconstructed")]
        return {
            "open": [o.view(now) for o in self.outages.open.values()],
            "summary": _outages.summary(stored, now),
            "settings": self.outage_settings(),
            "reconstructed": len(rec),
            "reconstructed_from": min((o.get("start") or "" for o in rec), default=None),
        }

    def sensorcheck_view(self) -> dict:
        """0.28.2: the last sensor check (from the learning job)."""
        res = self.store.get_obj("model", "sensorcheck") or {"ready": False, "findings": [], "counts": {}}
        res["off_reasons"] = self.store.get_obj("model", "off_reasons") or {}
        names = self._names()
        for f in res.get("findings", []):
            f["name"] = names.get(f["entity_id"]) or f.get("name") or f["entity_id"]
        return res

    def sensorcheck_test(self, body: object) -> dict:
        """0.29: switch a signal off for a test (with the reason in plain words), or on again."""
        if not isinstance(body, dict) or not isinstance(body.get("entity_id"), str) or body.get("on") not in (True, False):
            raise ValueError("entity_id and on expected")
        eid = body["entity_id"][:200]
        if not re.match(r"^[a-z_]+\.[a-z0-9_]+$", eid):
            raise ValueError("invalid entity id")
        reasons = self.store.get_obj("model", "off_reasons") or {}
        if eid not in self.snap.entities:
            raise ValueError("unknown entity")
        if body["on"]:
            self.update_entity(eid, STATUS_INCLUDED, None, None)
            reasons.pop(eid, None)
        else:
            key = body.get("key") if isinstance(body.get("key"), str) and re.match(r"^[a-z_]{1,40}$", body.get("key") or "") else "test"
            detail = str(body.get("detail") or "")[:160]
            self.update_entity(eid, STATUS_IGNORED, None, None)
            reasons[eid] = {"key": key, "detail": detail, "at": datetime.now(UTC).isoformat(timespec="minutes")}
        self.store.put_obj("model", "off_reasons", dict(list(reasons.items())[-500:]))
        return {"entity_id": eid, "on": body["on"]}

    def dismiss_sensorcheck(self, body: object) -> dict:
        """The owner does not agree with a finding: it stays hidden until the check finds something else."""
        if not isinstance(body, dict) or not isinstance(body.get("entity_id"), str) or not isinstance(body.get("key"), str):
            raise ValueError("entity_id and key expected")
        eid, key = body["entity_id"][:200], body["key"][:40]
        if not re.match(r"^[a-z_]+\.[a-z0-9_]+$", eid) or not re.match(r"^[a-z_]{1,40}$", key):
            raise ValueError("invalid entity id or key")
        d = self.store.get_obj("model", "sensorcheck_dismissed") or {}
        d[eid] = key
        self.store.put_obj("model", "sensorcheck_dismissed", dict(list(d.items())[-500:]))
        res = self.store.get_obj("model", "sensorcheck") or {}
        if res.get("findings"):
            res["findings"] = [f for f in res["findings"] if not (f["entity_id"] == eid and f["key"] == key)]
            self.store.put_obj("model", "sensorcheck", res)
        return {"ok": True}

    OUTAGE_KEEP_DAYS = 60  # 0.32: as long as the learning window, so the sensor doctor knows every outage it sees

    def _reconstruct_outages(self, now: datetime) -> int:
        """0.32: rebuild outages from the stored gap events (same rule as live) and store them, marked "reconstructed"."""
        stored = self.store.get_obj("model", "outages") or []
        events = self.store.events_since(now - timedelta(days=self.OUTAGE_KEEP_DAYS), limit=300000)
        st = self.outage_settings()
        new = _outages.reconstruct(events, self.brain.meta, stored, int(st.get("min_entities", _outages.MIN_ENTITIES)), float(st.get("window_s", _outages.WINDOW_S)))
        if new:
            keep = [x for x in stored if _age_days(x.get("start"), now) <= self.OUTAGE_KEEP_DAYS]
            self.store.put_obj("model", "outages", sorted([*keep, *new], key=lambda x: x.get("start") or "")[-3000:])
            LOG.info("Rebuilt %d old source outages from the stored events", len(new))
        return len(new)

    def _store_outage(self, o: dict) -> None:
        """Keep the finished outages of the learning window (at most 3000)."""
        now = datetime.now(UTC)
        keep = [x for x in (self.store.get_obj("model", "outages") or []) if _age_days(x.get("start"), now) <= self.OUTAGE_KEEP_DAYS][-2999:]
        self.store.put_obj("model", "outages", [*keep, o])
        LOG.info("Source outage: %s – %d entities, %d s", o["source"], o["entities"], o["seconds"])

    def _doorbell(self, ent: ScannedEntity, ts: datetime) -> None:
        """0.28.2: a ring is "a visitor at the door" – never the family, but it explains the next entry (2 min) and,
        while everybody is away, sends a push (setting doorbell_push, on by default)."""
        last = getattr(self, "_last_ring", None)
        if last is not None and abs((ts - last).total_seconds()) < 30:
            return  # one ring, several entities (button, event, chime)
        self._last_ring = ts
        rings = [r for r in getattr(self.brain, "rings", []) if ts - r <= timedelta(minutes=30)]
        self.brain.rings = [*rings, ts][-20:]
        with self._stream_lock:
            self.live.note(ent.info.entity_id, ts, "ring", "person", "doorbell")
        d = self.snap.decision
        if d is not None and d.state == AWAY and self.options.get("doorbell_push", True):
            at = ts.astimezone().strftime("%H:%M")
            self.send_notification(f"Es hat um {at} an der Tür geklingelt – niemand ist daheim." if self.language == "de" else f"Somebody rang at the door at {at} – nobody is home.", topic="doorbell")

    def _on_identity(self, ent: ScannedEntity, state: str | None, ts: datetime, attrs: dict | None) -> None:
        eid, domain = ent.info.entity_id, ent.info.domain
        attrs = attrs or {}
        if (state or "").lower() in ("unavailable", "unknown", ""):
            return  # 0.28.1: a gap says nothing – and the value that comes back after it is no access
        user = next((attrs[k] for k in ("changed_by", "user", "user_name", "username", "code_slot_name", "code_name", "last_user", "user_id", "name") if attrs.get(k)), "")
        if domain == "lock":
            if (state or "").lower() not in ("unlocked", "open", "opening", "unlocking"):
                self._id_last[eid] = (state or "").lower()
                return  # locking is an ordinary signal; only an unlock says who came in
            if self._id_last.get(eid) in ("unlocked", "open", "opening", "unlocking"):
                return  # 0.28.1: still unlocked (an attribute changed, or back after a gap) – no new access
            self._id_last[eid] = (state or "").lower()
            reported = user
        elif domain == "event":
            if self._id_last.get(eid) == state:
                return  # 0.28.1: the same event time stamp (restored after a restart) is no new access
            self._id_last[eid] = state or ""
            reported = user or ""
        elif domain == "binary_sensor":
            on = (state or "").lower() == "on"
            was = self._id_last.get(eid)
            self._id_last[eid] = "on" if on else "off"
            if not on or was == "on":
                return  # 0.28.1: only the change to "on" is an access; it never carries a name
            reported = ""
        else:
            reported = (state or "").strip()
            if not reported or reported.lower() in ("none", "-", "0"):
                self._id_last[eid] = ""
                return  # value was cleared after the last unlock
            if self._id_last.get(eid) == reported:
                return  # 0.28.1: the same text as before (an attribute changed, or back after a gap) – no new access
            self._id_last[eid] = reported
        reported = reported[:40]
        # 0.28.1: one door often has three access entities (event, user text, "access ok") – count it once
        door = ent.info.area or eid
        last = self._id_recent.get((door, reported or "?"))
        if last is not None and abs((ts - last).total_seconds()) <= 10:
            return
        self._id_recent[(door, reported or "?")] = ts
        if len(self._id_recent) > 200:
            self._id_recent = dict(list(self._id_recent.items())[-100:])
        target = self.brain.people.access_target(reported) if reported else None
        target = target or "unknown"
        name = ent.info.name or eid
        if reported:
            self.store.add_event(ts, eid, name, ent.category or "", ent.role or "", reported, kind="access_raw")
        self.store.add_event(ts, eid, name, ent.category or "", ent.role or "", target, kind="access")
        self.visit.access(reported or target, ts)  # 0.30: names the visitor during holidays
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

    # --- 0.32: hot water and showers -------------------------------------------------------------
    BATH_RE = re.compile(r"bad|bath|dusche|shower|wellness", re.I)

    def _bath_sensors(self) -> dict[str, str]:
        """Humidity sensors in a bathroom (by area name, or picked in Setup): entity → bath."""
        with self._lock:
            ents = self.snap.entities
            n = len(ents)
            if self._hw_baths[0] == n:
                return self._hw_baths[1]
            picked = set(self._hw_cfg.get("humidity") or [])
            out = {}
            for eid, e in ents.items():
                i = e.info
                if eid.startswith("sensor.") and i.device_class == "humidity" and (eid in picked or (i.area and self.BATH_RE.search(i.area))):
                    out[eid] = (i.area or i.name or eid)[:60]
            self._hw_baths = (n, out)
            return out

    def _hw_feed(self, entity_id: str, state: str | None, ts: datetime) -> None:
        cfg = self._hw_cfg
        if not cfg.get("out") and not self._bath_sensors():
            return
        try:
            v = float(str(state).replace(",", "."))
        except (TypeError, ValueError):
            return
        if entity_id == cfg.get("out"):
            self._hw_events(self.hw.feed_out(ts, v))
        elif entity_id == cfg.get("return"):
            self.hw.feed_return(ts, v)
        elif cfg.get("out") and entity_id in self._bath_sensors():
            self._hw_events(self.hw.feed_humidity(self._bath_sensors()[entity_id], ts, v))

    def _hw_events(self, events: list[dict]) -> None:
        for ev in events:
            name = f"Shower in {ev['bath']}" if ev["kind"] == "shower" else "Hot water used"
            self.store.add_event(ev["at"], f"bifrost.{ev['kind']}", name, "activity", "", f"{ev['minutes']} min", kind=ev["kind"])
            self.visit.activity(ev["at"])

    def _hw_tick(self, d: Decision, now: datetime) -> Decision:
        """A shower in the last 20 min is a strong "someone is home"; hot water alone only adds a reason."""
        self._hw_events(self.hw.tick(now))
        sh = self.hw.last("shower", now)
        if sh and d.state in (AWAY, UNKNOWN):
            at = sh["at"].astimezone().strftime("%H:%M")
            return Decision(HOME, max(70, d.confidence), [f"Shower in {sh['bath']} at {at}", *d.reasons][:8], d.data_health, d.people_home, d.last_activity)
        hw = self.hw.last("hot_water", now, 10)
        if hw and d.state == UNKNOWN:
            return Decision(d.state, d.confidence, [*d.reasons, f"Hot water used at {hw['at'].astimezone().strftime('%H:%M')}"][:8], d.data_health, d.people_home, d.last_activity)
        return d

    def hotwater_view(self) -> dict:
        with self._lock:
            temps = sorted(
                ({"id": eid, "name": e.info.name or eid, "area": e.info.area} for eid, e in self.snap.entities.items() if eid.startswith("sensor.") and e.info.device_class == "temperature"),
                key=lambda x: (x["area"] or "~", x["name"]),
            )
        iso = lambda t: t.isoformat(timespec="minutes")  # noqa: E731
        return {
            "config": {"out": self._hw_cfg.get("out"), "return": self._hw_cfg.get("return"), "min_minutes": self.hw.min_minutes, "window_min": self.hw.window_min},
            "temperature_sensors": temps[:300],
            "baths": sorted(set(self._bath_sensors().values())),
            "timers": [f"{s // 4:02d}:{(s % 4) * 15:02d}" for s in self.hw.timer_slots()],
            "events": [{**e, "at": iso(e["at"])} for e in list(self.hw.events)[-10:]][::-1],
        }

    def set_hotwater(self, body: object) -> dict:
        if not isinstance(body, dict):
            raise ValueError("invalid body")
        cfg = dict(self._hw_cfg)
        with self._lock:
            temps = {eid for eid, e in self.snap.entities.items() if eid.startswith("sensor.") and e.info.device_class == "temperature"}
        for key in ("out", "return"):
            if key in body:
                v = body[key]
                if v in (None, ""):
                    cfg.pop(key, None)
                elif not isinstance(v, str) or v not in temps:
                    raise ValueError(f"{key}: a temperature sensor")
                else:
                    cfg[key] = v
        for key, lo, hi in (("min_minutes", 1, 30), ("window_min", 2, 60)):
            if key in body:
                v = body[key]
                if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
                    raise ValueError(f"{key}: {lo} … {hi}")
                cfg[key] = v
        if cfg.get("out") and cfg.get("out") == cfg.get("return"):
            raise ValueError("out and return must be two sensors")
        self._hw_cfg = cfg
        self.hw.min_minutes, self.hw.window_min = int(cfg.get("min_minutes", _hotwater.MIN_MINUTES)), int(cfg.get("window_min", _hotwater.WINDOW_MIN))
        self.store.put_obj("settings", "hotwater", cfg)
        return self.hotwater_view()

    def on_state_changed(self, entity_id: str, state: str | None, ts: datetime, origin: str = "device", attrs: dict | None = None) -> None:
        self.note_traffic(entity_id)  # 0.50: week chart and chatty sensors
        try:
            self._hw_feed(entity_id, state, ts)  # 0.32: also sensors Bifrost does not use as signals
        except Exception:  # noqa: BLE001 – a help only
            LOG.exception("Hot water check failed")
        ent = self._included().get(entity_id)
        if ent is None:
            return
        gap = (state or "").lower() in ("unavailable", "unknown") or state is None
        integ = ent.info.integration
        if gap:
            self.outages.gone(entity_id, integ, self._int_total.get(integ or "", 0), ts, access=ent.category == "access" or ent.role == "Identity")
        else:
            fin = self.outages.back(entity_id, ts)
            if fin:
                self._store_outage(fin)
            self._last_good[entity_id] = state or ""
        if ent.role == "Identity" or ent.info.domain == "lock":
            self._on_identity(ent, state, ts, attrs)
        if not gap and KW_DOORBELL.search(ent.info.text) and ((state or "").lower() == "on" or ent.info.domain == "event"):
            self._doorbell(ent, ts)
            if ent.role == "Identity":
                return
        if entity_id in self._ble_trackers and not gap:
            return  # 0.31: raw Bluetooth home/not_home – svc_blefresh writes the learned edges (never for foreign trackers)
        cat = ent.category or ""
        with self._stream_lock:
            edges = self.edges.feed(entity_id, state, ts)
            event = self.numeric.feed(entity_id, state, ts, ent.info.device_class, ent.info.unit)
            use = self.normal.feed(entity_id, ent.info.domain, state, ts, ent.info.device_class, ent.info.unit, ent.info.text)
            for e in edges:
                if e.kind == "on":  # 0.30: doors and activity for the holiday visit watch
                    if cat == "openings" and not is_window(entity_id, ent.info.name, ent.info.device_class):
                        self.visit.door(e.ts)
                    elif cat in ("motion", "manual"):
                        self.visit.activity(e.ts)
                if e.kind != "gap":  # 0.28.1: a gap is never "together" with another sensor
                    self.duplicates.feed(e)
                self.stream["events"] += 1
            scheduled = False
            if cat == "motion" and any(e.kind == "on" for e in edges):
                self._last_motion_on = ts
            # 0.26.2: a light or switch that goes on within 2 s after a motion sensor was switched by the motion logic
            # (e.g. hall light in Loxone) – an automation, not a person (also when a pet walked by)
            lmo = getattr(self, "_last_motion_on", None)
            if origin == "device" and cat == "manual" and lmo is not None and timedelta(0) <= ts - lmo <= timedelta(seconds=2) and any(e.kind == "on" for e in edges):
                origin = AUTOMATION
            if origin == "device" and any(e.kind == "on" for e in edges) and cat in ("manual", "media", "energy", "mode_home", "mode_away", "mode_learn"):
                scheduled = self.origins.scheduled(entity_id, ts)
                self.origins.record(entity_id, ts)
                self.store.set_value("origins", json.dumps(self.origins.dump()))
            how = classify_origin(origin, cat, scheduled)
            if any(e.kind != "gap" for e in edges) or event:  # 0.28.1: a gap is no activity in the live view
                self.live.note(entity_id, ts, (state or "")[:64], how, event or "")
        if event:
            edges = [*edges, Edge(ts, entity_id, "event", event)]
        if use:
            edges = [*edges, Edge(ts, entity_id, use, "in_use")]  # 0.26: clearly above its own normal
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
            try:
                self._exit_edge(entity_id, cat, kind, e.ts)  # 0.33: short way out
            except Exception:  # noqa: BLE001 – a help only
                LOG.exception("Short way out could not process an edge")
            if kind == "on":
                try:
                    self._window_edge(entity_id, cat, ent, e.ts)
                except Exception:  # noqa: BLE001 – the window watch must never break the stream
                    LOG.exception("Window watch could not process an edge")

    def _visit_tick(self, d: Decision, now: datetime) -> Decision:
        """0.30: while a visitor is in the house during holidays the house is not empty; when the visitor has left, a push."""
        for ev in self.visit.tick(now):
            at = ev.get("at") or ev.get("since")
            hhmm = at.astimezone().strftime("%H:%M") if at else "?"
            who = ev.get("who")
            if ev["kind"] == "left":
                de = f"{who or 'Der Besuch'} ist um {hhmm} gegangen – das Haus ist wieder leer."
                en = f"{who or 'The visitor'} left at {hhmm} – the house is empty again."
            else:
                de = f"{who or 'Der Besuch'} ist seit {hhmm} im Haus – noch da?"
                en = f"{who or 'The visitor'} has been in the house since {hhmm} – still there?"
            self.send_notification(de if self.language == "de" else en, topic="visitors")
        self._visitor_push()
        self._late_push(now)
        if self.visit.since is not None and d.state in (AWAY, UNKNOWN):
            since = self.visit.since.astimezone().strftime("%H:%M")
            who = f" ({self.visit.who})" if self.visit.who else ""
            d = Decision(HOME, max(60, d.confidence), [f"Visit since {since}{who} – holiday mode", *d.reasons][:8], d.data_health, d.people_home, d.last_activity)
        if self.options.get("publish_entities", True):
            v = self.visit.view()
            self.out.set_state("binary_sensor.bifrost_visit", "on" if self.visit.since else "off", {"friendly_name": "Bifrost visit", "device_class": "occupancy", **v})
        return d

    def _visitor_push(self) -> None:
        """0.37 (maintainer): a named visitor with "push when they come" arrives – one push per visit."""
        led = (self.extra or {}).get("ledger") or {}
        home = {r["id"] for r in led.get("people", []) if r.get("kind") == "visitor" and r.get("state") == HOME_P}
        before = getattr(self, "_visitors_home", None)
        self._visitors_home = home
        if before is None:
            return  # after a start: who is already here is no arrival
        for p in self.brain.people.all():
            if p.id in home and p.id not in before and p.kind == "visitor" and p.push_arrive:
                self.send_notification(f"{p.name} ist angekommen." if self.language == "de" else f"{p.name} has arrived.", topic="visitors")

    def _late_push(self, now: datetime) -> None:
        """0.50: a person is much later than usual – one push per person and day (topic "patterns").
        Only a help: it never changes the decision."""
        led = (self.extra or {}).get("ledger") or {}
        since = getattr(self, "_away_since", None)
        if since is None:
            since = self._away_since = {}
        model = getattr(self.brain, "returns", None) or {}
        today = self.brain.day_type(now)
        for r in led.get("people", []):
            pid, name = r.get("id"), r.get("name") or ""
            if r.get("kind") == "visitor" or r.get("state") != AWAY_P:
                since.pop(pid, None)
                continue
            since.setdefault(pid, now)  # after a start: from now on (a late return is then not seen this day)
            entry = _returns.usual(model, name, today)
            over = _returns.late_by(entry, since[pid], now)
            if over is None:
                continue
            key = f"{pid}:{now.astimezone().date().isoformat()}"
            if self.store.get_obj("late_push", key):
                continue
            if self.send_notification(_returns.push_text(name, entry, over, self.language), topic="patterns"):
                self.store.put_obj("late_push", key, {"at": now.isoformat()})

    def _air_tick(self, states: dict, d: Decision, now: datetime) -> None:
        """0.29: rooms that need fresh air (CO₂ / eCO₂ ≥ 1000 ppm) and windows left open when the house turns away or asleep."""
        with self._lock:
            ents = list(self.snap.entities.values())
        vals, wins = [], []
        for e in ents:
            st = (states.get(e.info.entity_id) or {}).get("state")
            if e.info.domain == "sensor" and _air.is_co2(e.info.entity_id, e.info.name, e.info.device_class, e.info.unit):
                try:
                    vals.append((e.info.entity_id, e.info.area, float(st)))
                except (TypeError, ValueError):
                    pass
            elif e.info.domain == "binary_sensor" and st == "on" and is_window(e.info.entity_id, e.info.name, e.info.device_class):
                wins.append(e.info.name or e.info.entity_id)
        need = self.air.air(vals, now)
        left = self.air.windows(d.state, wins)
        if left and d.state == AWAY and self.options.get("window_left_push", True):
            names = ", ".join(left[:5])
            self.send_notification(f"Fenster offen gelassen: {names}." if self.language == "de" else f"Windows left open: {names}.", topic="windows")
        if not self.options.get("publish_entities", True):
            return
        common = {"updated_at": now.isoformat(timespec="seconds")}
        rooms = [{"area": k, **v} for k, v in sorted(need.items())]
        air_attrs = {**common, "friendly_name": "Bifrost rooms that need fresh air", "icon": "mdi:window-open-variant", "rooms": rooms}
        self.out.set_state("sensor.bifrost_fresh_air", str(len(rooms)), air_attrs)
        win_attrs = {**common, "friendly_name": "Bifrost window left open", "device_class": "window", "windows": self.air.left_open}
        self.out.set_state("binary_sensor.bifrost_window_left_open", "on" if self.air.left_open else "off", win_attrs)

    def _hold_for_outage(self, d: Decision, held: int, now: datetime) -> Decision:
        """0.28.1: while a source is out, keep the decision, a little less sure; an outage never makes the house empty."""
        open_ = self.outages.any_open(now)
        for o in self.outages.long_access(now):
            mins = round((now - o.start).total_seconds() / 60)
            de = f"Zutrittssystem ({o.source}) seit {mins} min nicht verfügbar."
            en = f"Access system ({o.source}) unavailable for {mins} min."
            self.send_notification(de if self.language == "de" else en, topic="sources")
        if not open_:
            return d
        prev = self.snap.decision
        if prev is not None and d.state != prev.state and (d.state in (AWAY, UNKNOWN) or prev.state == AWAY):
            d = Decision(prev.state, prev.confidence, list(prev.reasons), d.data_health, list(prev.people_home), prev.last_activity, prev.anomaly, list(prev.ignored_unreliable), prev.hard)
        if d.state == AWAY and (prev is None or prev.state != AWAY):
            d.state = UNKNOWN  # an outage never leads to "empty"
        d.confidence = max(0, d.confidence - 10)
        names = ", ".join(sorted({o.source for o in open_}))
        d.reasons = [f"Source out: {names} – decision held" + (f" ({held} signals keep their last value)" if held else ""), *d.reasons][:8]
        return d

    def _stream_loop(self) -> None:
        backoff = 5

        def connected(*a, **kw):  # noqa: ANN002, ANN003, ANN202
            # 0.26.2: a working connection resets the wait – otherwise every reconnect after a few HA restarts waits 120 s
            nonlocal backoff
            backoff = 5
            fin = self.outages.ha_up(datetime.now(UTC))  # 0.28.1
            if fin:
                self._store_outage(fin)
            return self._seed_edges(*a, **kw)

        def on_change(*a, **kw):  # noqa: ANN002, ANN003, ANN202
            # one bad event must never close the stream (and lose the door and lock events of the reconnect wait)
            try:
                return self.on_state_changed(*a, **kw)
            except Exception:  # noqa: BLE001
                LOG.exception("An event from the live stream could not be processed")
                return None

        def on_seed(eid: str, state: str | None, ts: datetime) -> None:
            # 0.49: the first full answer of a subscription – learn the state without an edge
            if eid in self._included():
                with self._stream_lock:
                    self.edges.feed(eid, state, ts)

        while not self._stop.is_set():
            try:
                if self._stream_mode():
                    live = {"want": self.want, "cache": self.cache, "on_seed": on_seed}  # 0.49: only the wanted entities
                    self.client.stream_state_changes(on_change, self._stop, on_connected=connected, on_registry=self.registry_event, **live, **self._action_kw())
                else:
                    self.client.stream_state_changes(on_change, self._stop, on_connected=connected, on_registry=self.registry_changed, **self._action_kw())
                backoff = 5
            except Exception as err:  # noqa: BLE001 – reconnect on any connection problem
                with self._stream_lock:
                    self.stream.update(connected=False, error=str(err)[:200])
                self.outages.ha_down(datetime.now(UTC))  # 0.28.1: the whole source "Home Assistant" is out
                LOG.warning("Live event stream lost (%s) – retry in %d s", err, backoff)
                self._stop.wait(backoff)
                backoff = min(backoff * 2, 120)
        with self._stream_lock:
            self.stream["connected"] = False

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
        """Safety entities off until the first good evaluation. 0.37 (maintainer): no MQTT any more – the
        Bifrost Bridge carries the entities; before its first answer they go to /api/states."""
        self.out.on_bridge_lost = self._bridge_kick.set
        LOG.info("Entities through the Bifrost Bridge" if self.out.owned else "Entities via /api/states until the Bifrost Bridge answers")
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
        stream_started = False
        touched = time.monotonic()
        self.start_outlet()
        self.start_link()  # 0.27.4: one link for Bluetooth, the card and the entities – checked at once
        self.start_ble()
        self.start_card()  # 0.27: dashboard card via the bridge
        threading.Thread(target=self._watchdog, args=(interval,), name="bifrost-watchdog", daemon=True).start()
        while not self._stop.is_set():
            try:
                # 0.49: a full sync at start, each night (setting, default 03:30) and with "Scan now" –
                # registry events in between change only their entry (svc_traffic)
                if self._scan_requested.is_set() or not self.snap.entities or self.sync_due():
                    self._sweep_ok = self.sync_due() and self._last_sync is not None  # 0.50: the weekly full read only at night
                    self._scan_requested.clear()
                    self.scan()
                    self._sweep_ok = False
                    self._mark_synced()
                    self.store.prune()
                if not stream_started:
                    stream_started = True
                    if self.start_stream() is not None and self._stream_mode():
                        self._wait_cache(20)
                if time.monotonic() - touched >= 60:
                    touched = time.monotonic()
                    self.want.touch()  # the map, people and settings can name new entities to read
                self.out.tick()  # 0.27.4: entities the bridge could not take yet are sent again
                self.evaluate()
                self.traffic_tick()  # 0.50: traffic per hour for the week chart
                now = datetime.now(UTC)
                try:
                    self.window_tick(now)
                except Exception:  # noqa: BLE001 – the window watch must never stop the loop
                    LOG.exception("Window watch tick failed")
                if self._last_learn is None or now - self._last_learn > timedelta(hours=6):
                    self.request_learn(now)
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
        return {**self.out.view(), "leftovers": self.leftovers_cached() if self.out.mode == "bridge" else []}

    def set_own_entity(self, body: object) -> dict:
        if not isinstance(body, dict) or not isinstance(body.get("on"), bool):
            raise ValueError("expected {entity_id, on}")
        return self.out.set_enabled(str(body.get("entity_id") or ""), body["on"], bool(body.get("confirm")))

    def remove_leftover(self, body: object) -> dict:
        eid = body.get("entity_id") if isinstance(body, dict) else None
        if eid is not None and not isinstance(eid, str):
            raise ValueError("invalid entity id")
        return {"removed": self.out.remove_leftovers(eid)}


def _num_state(states: dict[str, dict], eid: str | None) -> float | None:
    if not eid:
        return None
    try:
        v = float((states.get(eid) or {}).get("state"))
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def daylight(states: dict[str, dict], cfg: dict | None = None) -> float | None:
    """0.36.4: daylight 0 … 1 – measured first (outdoor lux, then solar radiation), else the sun's elevation and the
    weather (fog, clouds, rain, snow make it darker); a PV system that produces says it is day."""
    cfg = cfg or {}
    lux, rad, pv = _num_state(states, cfg.get("lux")), _num_state(states, cfg.get("radiation")), _num_state(states, cfg.get("pv"))
    if lux is not None:
        return round(max(0.0, min(1.0, math.log10(max(0.0, lux) + 1) / 4)), 2)  # 100 lx = 0.5, 10 000 lx = 1
    if rad is not None:
        return round(max(0.0, min(1.0, math.log10(max(0.0, rad) + 1) / math.log10(401))), 2)  # 400 W/m² = 1
    d = _sun_weather(states, cfg.get("weather"))
    if pv is not None and pv > 20 and (d is None or d < 0.5):
        d = 0.5  # the panels produce: it is day
    return d


def _sun_weather(states: dict[str, dict], weather: str | None = None) -> float | None:
    sun = states.get("sun.sun") or {}
    el = (sun.get("attributes") or {}).get("elevation")
    if not isinstance(el, (int, float)) or isinstance(el, bool):
        if not sun:
            return None
        el = -10.0 if sun.get("state") == "below_horizon" else 20.0
    base = max(0.0, min(1.0, (float(el) + 4) / 12))
    ws = str((states.get(weather) or {}).get("state") or "").lower() if weather else next((str(v.get("state") or "").lower() for k, v in sorted(states.items()) if k.startswith("weather.")), "")
    f = 1.0
    for words, k in ((("fog", "mist", "haze"), 0.6), (("snow", "hail"), 0.8), (("rain", "pour", "lightning"), 0.72), (("cloudy", "overcast"), 0.85)):
        if any(w in ws for w in words):
            f = k
            break
    return round(base * f, 2)
