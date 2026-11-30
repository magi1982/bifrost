"""Numbers relative to their own normal (0.26).

A number (power, data rate, CO₂, humidity, water flow, counters) says little by itself: 40 W is a lot for a
lamp and nothing for an oven. So Bifrost learns the normal of every numeric sensor and only reacts when a
value is clearly above that normal for a while. That becomes a synthetic on/off edge **"in use"** – which the
existing timer detection, "who set it", patterns and hindsight already understand.

* Only real numbers: ``binary_sensor`` (motion, doors …) never goes this way – on/off already is an event.
* Normal per sensor: 8 buckets (4 parts of the day × weekday/weekend) plus one overall bucket, each a small
  histogram of 1-minute means. Normal = median, threshold = P90 (sensitivity: P95 / P80) **and** median +
  a minimum step per kind.
* Roles decide what "in use" means: media and computers are used by people; a NAS or server never is; phones
  and watches are left to their trackers; pool, heat pump or wallbox only become a pattern token.
* Counters (kWh, m³) become a rate (W, l/min).  Rx and Tx of the same device are one signal.
* Learning phase: the first 3 days Bifrost only learns the normal and creates no "in use" edges.
* Numbers never cause "empty". In the live decision they count only behind a switch (off by default), and then
  they can only keep Bifrost from saying "empty".
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta

KINDS = ("power", "data", "co2", "humidity", "water")
LEARN_DAYS = 3
MIN_BUCKET_MINUTES = 120  # fewer 1-minute means in a bucket: use the overall histogram
AGE_LIMIT = 14 * 6 * 60  # minutes per bucket before old counts are halved (about two weeks of that bucket)
ON_AFTER = {"water": timedelta(seconds=30)}  # how long above normal before "in use"
DEFAULT_ON_AFTER = timedelta(minutes=2)
OFF_AFTER = timedelta(minutes=2)
MAX_TRACKS = 400
SENSITIVITY = {"low": (0.95, 1.5), "normal": (0.90, 1.0), "high": (0.80, 0.7)}  # (quantile, factor on the minimum step)
# minimum step above the median, per kind (power also: at least 3 × the normal standby)
MIN_STEP = {"power": 30.0, "data": 1.0, "co2": 100.0, "humidity": 6.0, "water": 0.2}
UNIT_TEXT = {"power": "W", "data": "Mbit/s", "co2": "ppm", "humidity": "%", "water": "l/min"}

# roles: what "in use" means
R_MEDIA, R_COMPUTER, R_PRINTER, R_APPLIANCE, R_ROOM, R_WATER = "media", "computer", "printer", "appliance", "room", "water"
R_SERVER, R_PHONE, R_BIGLOAD, R_OTHER = "server", "phone", "bigload", "other"
PERSON_ROLES = (R_MEDIA, R_COMPUTER, R_PRINTER, R_APPLIANCE, R_ROOM, R_WATER, R_OTHER)  # "in use" is a clue for a person
LIVE_ROLES = (R_MEDIA, R_COMPUTER, R_PRINTER)  # may count like media in the live decision (behind the switch)
SILENT_ROLES = (R_SERVER, R_PHONE)  # never "in use": background traffic, or left to the tracker

_KW = {
    R_SERVER: r"nas|server|synology|qnap|unraid|truenas|backup|proxmox|homeserver|raspberry|\bpi\b|router|switch|access ?point|\bap\b|gateway|nvr|camera|kamera",
    R_PHONE: r"iphone|phone|handy|android|pixel|galaxy|watch|uhr",
    R_MEDIA: r"\btv\b|fernseh|apple ?tv|shield|chromecast|fire ?tv|roku|playstation|\bps[45]\b|xbox|switch ?console|nintendo|receiver|av ?r"
    r"|denon|marantz|yamaha|sonos|speaker|lautsprecher|toniebox|tonie|beamer|projector|soundbar|kino|cinema",
    R_COMPUTER: r"laptop|notebook|macbook|imac|\bmac\b|\bpc\b|computer|desktop|ipad|tablet|surface|workstation",
    R_PRINTER: r"printer|drucker",
    R_BIGLOAD: r"pool|heat ?pump|wärmepumpe|waermepumpe|wallbox|charger|tesla|ladestation|pv\b|solar|battery|batterie|inverter|wechselrichter|boiler|heizstab|jacuzzi|whirlpool",
    R_APPLIANCE: r"oven|ofen|backofen|herd|stove|cooktop|kochfeld|induktion|wasch|washer|dryer|trockner|dishwasher|spül|kaffee|coffee"
    r"|kettle|wasserkocher|microwave|mikrowelle|fön|föhn|hair|bügel|iron|staubsauger",
}
_RE = {k: re.compile(v) for k, v in _KW.items()}
_RXTX = re.compile(r"[_ ](rx|tx|download|upload|received|sent|in|out|down|up)(?=_|$)")


def kind_of(domain: str, device_class: str | None, unit: str | None, entity_id: str) -> tuple[str | None, bool]:
    """(kind, is_counter) – None for everything that is not a real number (binary sensors never)."""
    if domain not in ("sensor", "number", "input_number"):
        return None, False
    dc, u, e = (device_class or "").lower(), (unit or "").strip(), entity_id.lower()
    ul = u.lower()
    if dc == "data_rate" or ul in ("bit/s", "kbit/s", "mbit/s", "gbit/s", "b/s", "kb/s", "kib/s", "mb/s", "mib/s", "gb/s"):
        return "data", False
    if dc == "humidity" or (u == "%" and ("humid" in e or "feucht" in e)):
        return "humidity", False
    if dc == "carbon_dioxide" or ul == "ppm":
        return "co2", False
    if dc == "power" or ul in ("w", "kw"):
        return "power", False
    if dc == "energy" or ul in ("kwh", "wh", "mwh"):
        return "power", True
    if dc == "volume_flow_rate" or ul in ("l/min", "l/h", "m³/h", "m3/h"):
        return "water", False
    if dc in ("water", "gas") or ul in ("m³", "m3", "l"):
        return "water", True
    return None, False


def role_of(kind: str | None, text: str) -> str:
    """What "in use" means for this sensor – from its name, area and device."""
    t = (text or "").lower()
    for r in (R_SERVER, R_PHONE, R_BIGLOAD, R_PRINTER, R_COMPUTER, R_MEDIA, R_APPLIANCE):
        if _RE[r].search(t):
            return r
    if kind in ("co2", "humidity"):
        return R_ROOM
    if kind == "water":
        return R_WATER
    return R_OTHER


def merge_key(entity_id: str) -> str:
    """Rx and Tx (download/upload) of one device become one signal."""
    if not entity_id.startswith("sensor."):
        return entity_id
    k = _RXTX.sub("", entity_id)
    return k if k != entity_id else entity_id


def to_value(kind: str, raw: object, unit: str | None) -> float | None:
    """Number in the kind's own unit (W, Mbit/s, ppm, %, l/min); counters keep their unit here."""
    try:
        v = float(str(raw).replace(",", "."))
    except (TypeError, ValueError):
        return None
    if math.isnan(v) or math.isinf(v):
        return None
    u = (unit or "").strip().lower()
    if kind == "power":
        v *= {"kw": 1000.0, "mw": 1e6}.get(u, 1.0)
    elif kind == "data":
        v *= {"bit/s": 1e-6, "b/s": 8e-6, "kbit/s": 1e-3, "kb/s": 8e-3, "kib/s": 8.192e-3, "mb/s": 8.0, "mib/s": 8.389, "gbit/s": 1000.0, "gb/s": 8000.0}.get(u, 1.0)
    elif kind == "water" and u in ("l/h",):
        v /= 60.0
    elif kind == "water" and u in ("m³/h", "m3/h"):
        v *= 1000.0 / 60.0
    return v


def counter_rate(kind: str, unit: str | None, prev: tuple[datetime, float] | None, now: tuple[datetime, float]) -> float | None:
    """Counter → rate. kWh/Wh → W; m³/l → l/min. None when the counter reset or too little time passed."""
    if prev is None:
        return None
    dt = (now[0] - prev[0]).total_seconds()
    dv = now[1] - prev[1]
    if dt < 60 or dv < 0:
        return None
    u = (unit or "").strip().lower()
    if kind == "power":
        wh = dv * {"kwh": 1000.0, "mwh": 1e6}.get(u, 1.0)
        return wh * 3600.0 / dt
    liters = dv * (1000.0 if u in ("m³", "m3") else 1.0)
    return liters * 60.0 / dt


def bucket_of(ts: datetime) -> int:
    """0–7: 4 parts of the day (0–6, 6–12, 12–18, 18–24) × weekday/weekend, in local time."""
    lt = ts.astimezone()
    return (4 if lt.weekday() >= 5 else 0) + lt.hour // 6


def _bin(kind: str, v: float) -> int:
    """Histogram bin: linear for CO₂ (10 ppm) and humidity (1 %), logarithmic (×1.15) for the rest."""
    if kind == "co2":
        return max(0, min(400, int(v // 10)))
    if kind == "humidity":
        return max(0, min(100, int(v)))
    base = {"power": 0.5, "data": 0.01, "water": 0.02}[kind]
    if v <= base:
        return 0
    return min(200, 1 + int(math.log(v / base) / math.log(1.15)))


def _center(kind: str, b: int) -> float:
    if kind == "co2":
        return b * 10 + 5.0
    if kind == "humidity":
        return b + 0.5
    base = {"power": 0.5, "data": 0.01, "water": 0.02}[kind]
    if b == 0:
        return 0.0
    return base * 1.15 ** (b - 0.5)


def _quantile(hist: dict, q: float) -> int | None:
    total = sum(hist.values())
    if total <= 0:
        return None
    acc, target = 0.0, q * total
    for b in sorted(hist, key=int):
        acc += hist[b]
        if acc >= target:
            return int(b)
    return int(max(hist, key=int))


@dataclass
class Track:
    key: str
    kind: str
    role: str
    counter: bool = False
    unit: str | None = None
    members: dict = field(default_factory=dict)  # entity → last value (rx + tx are summed)
    last_raw: dict = field(default_factory=dict)  # counter entity → (ts, raw)
    minute: int | None = None  # minute index being collected
    acc: list = field(default_factory=list)
    value: float | None = None  # current (summed) value
    hist: dict = field(default_factory=lambda: {str(i): {} for i in range(9)})  # bucket 0–7 + "8" overall
    first: str | None = None  # first value seen (iso)
    above_since: datetime | None = None
    below_since: datetime | None = None
    in_use: bool = False
    since: datetime | None = None

    def dump(self) -> dict:
        return {"kind": self.kind, "role": self.role, "counter": self.counter, "unit": self.unit, "hist": self.hist, "first": self.first}


class NormalLearner:
    """Learns the normal of every numeric sensor and emits "in use" on/off edges."""

    def __init__(self) -> None:
        self.tracks: dict[str, Track] = {}
        self.sensitivity: dict[str, str] = {}  # kind → low / normal / high

    # --- persistence --------------------------------------------------------------------------
    def load(self, data: dict | None) -> None:
        for key, d in (data or {}).items():
            if not isinstance(d, dict) or d.get("kind") not in KINDS:
                continue
            tr = Track(key, d["kind"], d.get("role") or R_OTHER, bool(d.get("counter")), d.get("unit"))
            hist = d.get("hist")
            if isinstance(hist, dict):
                tr.hist = {str(i): {str(b): float(n) for b, n in (hist.get(str(i)) or {}).items() if str(b).isdigit()} for i in range(9)}
            tr.first = d.get("first") if isinstance(d.get("first"), str) else None
            self.tracks[key] = tr

    def dump(self) -> dict:
        return {k: t.dump() for k, t in self.tracks.items()}

    # --- feeding ------------------------------------------------------------------------------
    def feed(self, entity_id: str, domain: str, raw: object, ts: datetime, device_class: str | None, unit: str | None, text: str) -> str | None:
        """New state of an included sensor. Returns "on" / "off" when "in use" changes, else None."""
        kind, counter = kind_of(domain, device_class, unit, entity_id)
        if kind is None:
            return None
        key = merge_key(entity_id)
        tr = self.tracks.get(key)
        if tr is None:
            if len(self.tracks) >= MAX_TRACKS:
                return None
            tr = self.tracks[key] = Track(key, kind, role_of(kind, text), counter, unit)
        tr.unit, tr.counter = unit, counter
        v = to_value(kind, raw, unit)
        if v is None:
            return None
        if counter:
            prev = tr.last_raw.get(entity_id)
            tr.last_raw[entity_id] = (ts, v)
            rate = counter_rate(kind, unit, prev, (ts, v))
            if rate is None:
                return None
            v = rate
        if tr.first is None:
            tr.first = ts.isoformat()
        tr.members[entity_id] = v
        tr.value = sum(tr.members.values())
        self._collect(tr, ts)
        return self._judge(tr, ts)

    def tick(self, now: datetime) -> list[tuple[str, str]]:
        """Called about once a minute: closes minutes with the held value and re-judges. Returns (key, on/off)."""
        out = []
        for tr in self.tracks.values():
            if tr.value is None:
                continue
            self._collect(tr, now)
            r = self._judge(tr, now)
            if r:
                out.append((tr.key, r))
        return out

    def _collect(self, tr: Track, ts: datetime) -> None:
        m = int(ts.timestamp() // 60)
        if tr.minute is None:
            tr.minute = m
        if m != tr.minute:
            mean = sum(tr.acc) / len(tr.acc) if tr.acc else tr.value
            if mean is not None:
                closed = datetime.fromtimestamp(tr.minute * 60, ts.tzinfo)
                self._add(tr, bucket_of(closed), mean)
                # minutes without a new value keep the held value (a sensor reports on change)
                for k in range(1, min(m - tr.minute, 60)):
                    self._add(tr, bucket_of(closed + timedelta(minutes=k)), tr.value)
            tr.minute, tr.acc = m, []
        tr.acc.append(tr.value)

    def _add(self, tr: Track, bucket: int, v: float | None) -> None:
        if v is None:
            return
        b = str(_bin(tr.kind, v))
        for key in (str(bucket), "8"):
            h = tr.hist[key]
            h[b] = h.get(b, 0.0) + 1.0
            if sum(h.values()) > AGE_LIMIT * (8 if key == "8" else 1):
                for k in list(h):
                    h[k] = h[k] / 2.0
                    if h[k] < 0.5:
                        del h[k]

    # --- judging ------------------------------------------------------------------------------
    def learning_left(self, tr: Track, now: datetime) -> float:
        """Days of learning left (0 when done)."""
        if not tr.first:
            return float(LEARN_DAYS)
        try:
            age = (now - datetime.fromisoformat(tr.first)).total_seconds() / 86400
        except ValueError:
            return float(LEARN_DAYS)
        return max(0.0, LEARN_DAYS - age)

    def normal(self, tr: Track, now: datetime) -> dict | None:
        """{median, threshold, source} in the kind's unit – None while there is no data."""
        h = tr.hist.get(str(bucket_of(now))) or {}
        source = "bucket"
        if sum(h.values()) < MIN_BUCKET_MINUTES:
            h, source = tr.hist.get("8") or {}, "overall"
        q, factor = SENSITIVITY.get(self.sensitivity.get(tr.kind, "normal"), SENSITIVITY["normal"])
        bm, bq = _quantile(h, 0.5), _quantile(h, q)
        if bm is None or bq is None:
            return None
        med, pq = _center(tr.kind, bm), _center(tr.kind, bq)
        step = MIN_STEP[tr.kind] * factor
        if tr.kind == "power":
            step = max(step, 3 * med)
        return {"median": round(med, 2), "threshold": round(max(pq, med + step), 2), "source": source}

    def _judge(self, tr: Track, now: datetime) -> str | None:
        if tr.role in SILENT_ROLES or tr.value is None or self.learning_left(tr, now) > 0:
            return self._set(tr, False, now) if tr.in_use else None
        n = self.normal(tr, now)
        if n is None:
            return None
        if tr.value > n["threshold"]:
            tr.below_since = None
            tr.above_since = tr.above_since or now
            if not tr.in_use and now - tr.above_since >= ON_AFTER.get(tr.kind, DEFAULT_ON_AFTER):
                return self._set(tr, True, now)
        else:
            tr.above_since = None
            tr.below_since = tr.below_since or now
            if tr.in_use and now - tr.below_since >= OFF_AFTER:
                return self._set(tr, False, now)
        return None

    def _set(self, tr: Track, on: bool, now: datetime) -> str:
        tr.in_use, tr.since = on, now
        tr.above_since = tr.below_since = None
        return "on" if on else "off"

    # --- views --------------------------------------------------------------------------------
    def row(self, entity_id: str, now: datetime) -> dict | None:
        """What the sensor list shows for one entity."""
        tr = self.tracks.get(merge_key(entity_id))
        if tr is None:
            return None
        n = self.normal(tr, now)
        return {
            "key": tr.key,
            "kind": tr.kind,
            "unit": UNIT_TEXT[tr.kind],
            "role": tr.role,
            "counter": tr.counter,
            "merged": len(tr.members) > 1 or tr.key != entity_id,
            "value": round(tr.value, 2) if tr.value is not None else None,
            "median": n["median"] if n else None,
            "threshold": n["threshold"] if n else None,
            "in_use": tr.in_use,
            "learning_days": round(self.learning_left(tr, now), 1),
            "silent": tr.role in SILENT_ROLES,
            "live": tr.role in LIVE_ROLES,
        }

    def in_use_now(self, roles: tuple = LIVE_ROLES) -> list[str]:
        """Keys of tracks that are "in use" right now with one of these roles."""
        return [k for k, t in self.tracks.items() if t.in_use and t.role in roles]


def validate_sensitivity(body: object) -> dict[str, str]:
    """{kind: low|normal|high} for the kinds given. Raises ValueError."""
    if not isinstance(body, dict) or not body:
        raise ValueError("kind → low / normal / high")
    out = {}
    for k, v in body.items():
        if k not in KINDS or v not in SENSITIVITY:
            raise ValueError("kind → low / normal / high")
        out[k] = v
    return out
