"""Bluetooth nearby (0.11c) – what the Shellys hear, where it is, calibration, zones.

Input: Home Assistant's advertisement stream (WebSocket ``bluetooth/subscribe_advertisements``): per advertisement
the address, the scanner (``source``), signal strength, name, manufacturer data and service UUIDs.

* **Type** from public identifiers only (Apple message type, company id, service UUID, advertised name) – as short
  as possible ("iPhone", "AirPods", "Android", "Samsung TV"); a guess is marked with ``guess=True`` (UI: ≈).
* **Rotating addresses** (resolvable private: top bits 01) are never stored – only kept in memory for 15 minutes.
  A phone with its IRK in HA's *Private BLE Device* is known by name through its tracker's ``current_address``.
* **Fixed addresses** are remembered (store) and forgotten after 90 days unless hidden or placed.
* **Position**: with calibration samples a k-nearest-neighbour match over all scanners (fingerprints, works in
  timber houses where ceilings damp little); without, a weighted centre of the strongest placed scanners.
* **Calibration**: the owner stands on a point and taps *Measure*; 20 s of signal strength per scanner become one
  sample; leave-one-out gives the expected accuracy per floor.
"""

from __future__ import annotations

import functools
import json
import math
import re
import statistics
import threading
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

from . import bleicons

ADDR = re.compile(r"^[0-9A-F]{2}(:[0-9A-F]{2}){5}$")
PRESENT_S = 120  # seen within the last 2 minutes = present
ROTATING_KEEP = timedelta(minutes=15)
FIXED_KEEP = timedelta(days=90)
MIN_RSSI = -100.0
DEVICE_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
ADVERT_MAX_AGE = 600.0  # an advert time further back (or ahead) than this is not trusted – our clock is used instead


def _advert_time(value: object, now: float) -> float:
    """The advert's own time (epoch seconds, sent by the bridge) when it is plausible, else now."""
    if isinstance(value, int | float) and not isinstance(value, bool) and now - ADVERT_MAX_AGE <= value <= now + 2:
        return min(float(value), now)
    return now


WINDOW_S = 10.0  # median window per scanner
HOLD_S = 8.0  # a scanner keeps its value this long after the last advert …
FADE_S = 30.0  # … then fades to MIN_RSSI over this time
CAL_SECONDS = 20
MAX_DEVICES = 1500
TRANSIENT = timedelta(hours=1)  # a "fixed" address seen for less than this and gone for this long was just passing by
MAX_SAMPLES = 400
STALE_S = 10.0  # a gateway not heard for longer may no longer pick the floor or the strongest gateway
MAX_SPEED = 3.0  # m/s – a reading that means moving away faster than this from a gateway is limited (jump gate)
REF_RSSI, PATH_N = -59.0, 2.5  # rough path loss: rssi at 1 m, exponent (only for the jump gate)
UP_ALPHA, DOWN_ALPHA = 0.7, 0.25  # asymmetric filter: a stronger signal (closer) fast, a weaker one slowly
ROOM_FIXES, ROOM_DEPTH = 2, 0.5  # a room change needs 2 fixes in the new room or a position 0.5 m inside it
# company ids that say little about the device (phone makers, chip makers) – a specific brand wins over them
GENERIC = {0x004C, 0x00E0, 0x0006, 0x0059, 0x02E5, 0x005D, 0x000D, 0x000A, 0x001D, 0x000F, 0x02FF, 0x0211}
BRAND = {0x0BA9: "Shelly", 0x0075: "Samsung", 0x038F: "Xiaomi", 0x0157: "Xiaomi"}
PLACES = set("shanghai shenzhen beijing guangzhou hangzhou anhui zhuhai suzhou xiamen dongguan ningbo chengdu wuhan nanjing qingdao tianjin foshan jiangsu zhejiang guangdong fujian hong kong".split())
FILLER = re.compile(
    r"^(inc|incorporated|ltd|limited|llc|gmbh|ag|sa|sas|srl|bv|nv|ab|as|asa|oy|kg|co|corp|corporation|company|plc|pty|pte|kk|"
    r"technology|technologies|tech|systems|electronics?|semiconductors?|innovations?|international|services|industries|industry|"
    r"information|design|solutions|group|holdings?|labs?|laboratories|intelligent|smart|digital|trading|manufacturing|electric|"
    r"science|sciences|communications?|networks?|devices|products|enterprises?|ventures|global|europe|usa|america|china|japan|"
    r"netherlands|germany|&|and|of|the|-|–)$",
    re.I,
)

APPLE = 0x004C
COMPANIES = {
    0x0006: ("Windows PC", "pc"),
    0x0075: ("Samsung", "samsung"),
    0x0087: ("Garmin", "watch"),
    0x00E0: ("Google", "android"),
    0x0157: ("Xiaomi", "band"),
    0x038F: ("Xiaomi", "sensor"),
    0x02E5: ("Espressif", "sensor"),
    0x0499: ("Ruuvi", "sensor"),
    0x0059: ("Nordic", "tag"),
    0x009E: ("Bose", "audio"),
    0x012D: ("Sony", "audio"),
    0x0057: ("JBL", "audio"),
    0x022B: ("Tesla", "car"),
}
SERVICES = {
    "fe2c": ("Android", "android"),
    "fcd2": ("BTHome", "sensor"),
    "fe95": ("Xiaomi", "sensor"),
    "feed": ("Tile", "tag"),
    "feaa": ("Beacon", "tag"),
    "fd6f": ("Phone", "phone"),
    "181a": ("Sensor", "sensor"),
    "fef3": ("Android", "android"),
}
APPLE_TYPES = {
    0x10: ("iPhone", "phone", True),
    0x0C: ("iPhone", "phone", True),
    0x07: ("AirPods", "audio", False),
    0x12: ("Find My", "tag", True),
    0x09: ("Apple TV", "tv", True),
    0x0F: ("iPhone", "phone", True),
    0x05: ("AirDrop", "phone", True),
    0x16: ("Apple", "phone", True),
}


@functools.cache
def _ids() -> dict:
    """Company ids and service UUIDs (Nordic's bluetooth-numbers-database, BSD-3, bundled – never downloaded)."""
    try:
        d = json.loads((Path(__file__).parent / "data" / "ble_ids.json").read_text(encoding="utf-8"))
        return {"companies": {int(k): str(v) for k, v in d.get("companies", {}).items()}, "services": {str(k): str(v) for k, v in d.get("services", {}).items()}}
    except (OSError, ValueError, AttributeError):
        return {"companies": {}, "services": {}}


def company_name(cid: int) -> str:
    """Short brand from the company list: "Espressif Systems (Shanghai) Co., Ltd." → "Espressif"."""
    if cid in BRAND:
        return BRAND[cid]
    words = re.sub(r"\([^)]*\)|[,.](?=\s|$)", " ", _ids()["companies"].get(cid, "")).split()
    while len(words) > 1 and words[0].lower() in PLACES:
        words = words[1:]
    keep = []
    for w in words:
        if keep and FILLER.match(w.strip(".,")):
            break
        keep.append(w)
    return " ".join(keep)[:24]


def clean_name(name: object) -> str:
    """Advertised names may contain NUL, line breaks or other control characters: cut at NUL, drop the rest."""
    s = str(name or "").split("\x00", 1)[0]
    return re.sub(r"[\x00-\x1f\x7f]", "", s).strip()[:40]


def ibeacon(md: dict) -> str | None:
    """Apple iBeacon (type 0x02, length 0x15): uuid-major-minor, a stable identity while the address changes."""
    v = str((md or {}).get(APPLE) or (md or {}).get(str(APPLE)) or "").lower()
    if not re.fullmatch(r"0215[0-9a-f]{40}[0-9a-f]{0,2}", v):
        return None
    u = v[4:36]
    major, minor = int(v[36:40], 16), int(v[40:44], 16)
    return f"{u[:8]}-{u[8:12]}-{u[12:16]}-{u[16:20]}-{u[20:]}-{major}-{minor}"


def is_rotating(address: str) -> bool:
    """A private address that changes: resolvable (top two bits 01) or non-resolvable (00) – both change every few
    minutes. Random static (11) and public addresses stay fixed (Find My tags are caught by their content, see ingest)."""
    try:
        return int(address[:2], 16) >> 6 in (0b00, 0b01)
    except ValueError:
        return False


def _uuid16(u: str) -> str:
    u = str(u).lower()
    return u[4:8] if len(u) == 36 and u.endswith("-0000-1000-8000-00805f9b34fb") else u


def classify(adv: dict) -> tuple[str, str, bool]:
    """(short label, kind, guess) from public identifiers. kind: phone/watch/audio/tv/tag/sensor/pc/car/android/…"""
    name = str(adv.get("name") or "").strip()
    md = adv.get("manufacturer_data") or {}
    ids = {}
    for k, v in md.items():
        try:
            ids[int(k)] = str(v)
        except (TypeError, ValueError):
            continue
    if APPLE in ids:
        try:
            first = int(ids[APPLE][:2], 16)
        except ValueError:
            first = -1
        if first == 0x02 and ibeacon(md):
            return "iBeacon", "tag", False
        label, kind, guess = APPLE_TYPES.get(first, ("Apple", "phone", True))
        if re.search(r"watch", name, re.I):
            return "Watch", "watch", False
        return label, kind, guess
    for u in adv.get("service_uuids") or []:
        hit = SERVICES.get(_uuid16(u))
        if hit:
            return (name[:24] or hit[0]), hit[1], not name
    listed = [c for c in ids if company_name(c)]
    brand = next((c for c in listed if c not in GENERIC), None) or (listed[0] if listed else None)
    for cid, (label, kind) in COMPANIES.items():
        if cid in ids and not (cid in GENERIC and brand is not None and brand not in GENERIC):
            if name:
                if re.search(r"\btv\b|\[tv\]", name, re.I):
                    return f"{label} TV", "tv", False
                if re.search(r"watch|band|fit", name, re.I):
                    kind = "watch"
                rest = re.sub(re.escape(label), "", _short(name), flags=re.I).strip(" -")
                return (f"{label} {rest}".strip())[:28], kind, False
            return label, kind, True
    if name:
        kind = (
            "tv"
            if re.search(r"\btv\b|\[tv\]", name, re.I)
            else "audio"
            if re.search(r"buds|pods|headphone|speaker|jbl|bose|sony", name, re.I)
            else "watch"
            if re.search(r"watch|band", name, re.I)
            else "device"
        )
        return _short(name), kind, False
    if brand is not None:
        return company_name(brand), "device", True
    for u in adv.get("service_uuids") or []:
        svc = _ids()["services"].get(_uuid16(u))
        if svc:
            return svc[:24], "device", True
    return "Bluetooth", "device", True


def describe(adv: dict, name: str) -> tuple[str, str | None]:
    """(symbol, brand) – the symbol from bleicons, the brand only when it says something (not Apple, Google, chips)."""
    ids: set[int] = set()
    for k in (adv.get("manufacturer_data") or {}).keys():
        try:
            ids.add(int(k))
        except (TypeError, ValueError):
            continue
    svcs = {_uuid16(u) for u in adv.get("service_uuids") or []}
    apple = None
    if APPLE in ids:
        try:
            apple = int(str((adv.get("manufacturer_data") or {}).get(APPLE) or (adv.get("manufacturer_data") or {}).get(str(APPLE)) or "")[:2], 16)
        except ValueError:
            apple = None
    specific = [c for c in ids if c not in GENERIC and (c in COMPANIES or company_name(c))]
    brand = (COMPANIES[specific[0]][0] if specific[0] in COMPANIES else company_name(specific[0])) if specific else None
    if brand == "Windows PC":
        brand = None
    return bleicons.icon_for(name, ids, svcs, apple, known_brand=bool(brand) or any(company_name(c) for c in ids)), brand


def model_name(name: str, brand: str | None) -> str | None:
    """A short model name from the advertised name for the map ("JBL Flip 6" → "Flip 6"), or None when it is too
    long or looks like an address or serial number ("ATC_8F12C4")."""
    n = clean_name(name)
    if brand and n.lower().startswith(brand.lower() + " "):
        n = n[len(brand) + 1 :]
    if not n or "_" in n or re.search(r"[0-9A-Fa-f]{5,}", n) or re.fullmatch(r"[0-9A-Fa-f:\-]+", n):
        return None
    return n if len(n) <= 10 else None


def _short(name: str) -> str:
    n = re.sub(r"[\[\]]", "", name).strip()
    n = re.sub(r"(?i)^samsung\s+", "", n)
    return n[:22]


class Device:
    __slots__ = ("address", "label", "kind", "guess", "name", "rotating", "first", "last", "rssi", "seen", "hidden", "irk", "win", "beacon", "icon", "brand")

    def __init__(self, address: str, now: float) -> None:
        self.address, self.first, self.last = address, now, now
        self.label, self.kind, self.guess, self.name = "Bluetooth", "device", True, ""
        self.rotating = is_rotating(address)
        self.rssi: dict[str, float] = {}  # source → smoothed rssi
        self.seen: dict[str, float] = {}  # source → last time
        self.win: dict[str, list[tuple[float, float]]] = {}  # source → raw readings of the last WINDOW_S seconds
        self.hidden = False
        self.irk: str | None = None  # tracker entity id when resolved by Private BLE Device
        self.beacon: str | None = None  # iBeacon uuid-major-minor
        self.icon = "bt"  # symbol on the map (bleicons)
        self.brand: str | None = None


class Tracker:
    """In-memory view of all advertising devices; fixed addresses are persisted by the caller."""

    def __init__(self) -> None:
        self.devices: dict[str, Device] = {}
        self.sources: dict[str, dict] = {}  # scanner source → {"name", "last", "count"}
        self._lock = threading.Lock()
        self.listeners: list = []  # callables(address, source, rssi, t) – calibration
        self.gateways: list[str] = []
        self.gateway_devices: dict[str, str] = {}  # 0.25.2: receiver → HA device ID, when the bridge knows it
        self.stream = {
            "msgs": 0,
            "rows": 0,
            "kept": 0,
            "bad": 0,
            "removed": 0,
            "last": None,
            "age": None,
            "err": None,
        }  # 0.25.1: bridge diagnostics  # 0.25: the gateway list the bridge reports (also gateways that hear nothing)

    def ingest(self, adverts: list[dict], now: float | None = None) -> int:
        now = time.time() if now is None else now
        n = 0
        with self._lock:
            for a in adverts or []:
                addr = str(a.get("address") or "").upper()
                src = str(a.get("source") or "").upper()
                if not ADDR.match(addr) or not src:
                    continue
                try:
                    rssi = max(MIN_RSSI, min(0.0, float(a.get("rssi"))))
                except (TypeError, ValueError):
                    continue
                ts = _advert_time(a.get("time"), now)  # 0.25: the bridge sends the real advert time
                s = self.sources.setdefault(src, {"name": src, "last": ts, "count": 0})
                s["last"], s["count"] = max(s.get("last") or 0, ts), s["count"] + 1  # the gateway is alive, whatever it heard
                # adverts per minute (0.24 gateway diagnostics), measured over windows of at least a minute
                if now - s.get("win", 0) >= 60:
                    if s.get("win"):
                        s["rate"] = round(s.get("wn", 0) * 60 / (now - s["win"]), 1)
                    s["win"], s["wn"] = now, 0
                s["wn"] = s.get("wn", 0) + 1
                d = self.devices.get(addr)
                if d is None:
                    if len(self.devices) >= MAX_DEVICES:
                        self._evict()
                    d = self.devices[addr] = Device(addr, ts)
                d.last = max(d.last, ts)
                name = clean_name(a.get("name"))
                if name and name != d.name and not d.name.startswith(name):
                    d.name = name  # 0.25.2: a renamed device shows its new name; a shortened advert never replaces the full one
                if d.name:  # 0.50: names from devices whose name is known – a passive scan gets few (gwhealth.passive_scanners)
                    s["kn"], s["nm"] = s.get("kn", 0) + 1, s.get("nm", 0) + (1 if name else 0)
                label, kind, guess = classify({**a, "name": d.name})
                if label != "Bluetooth" or d.label == "Bluetooth":  # 0.31: a vague advert never replaces a known label
                    d.label, d.kind, d.guess = label, kind, guess
                if label == "Find My":
                    d.rotating = True  # Find My tags change their (random static) address every ~15 min
                if label == "iBeacon":
                    d.beacon = ibeacon(a.get("manufacturer_data") or {})
                icon, brand = describe(a, d.name)
                if icon not in ("bt", "brand") or d.icon == "bt" or (icon == "brand" and d.icon == "brand"):
                    d.icon = icon  # a vague advert never replaces a known symbol
                if brand:
                    d.brand = brand
                d.rssi[src] = _filtered(d, src, rssi, ts)
                d.seen[src] = ts
                n += 1
                for fn in list(self.listeners):
                    fn(addr, src, rssi, ts)
        return n

    def _evict(self) -> None:
        """Full: forget the device heard longest ago – changing addresses first, then fixed ones. (Lock held.)"""
        victim = min(self.devices.values(), key=lambda d: (not d.rotating, d.last))
        del self.devices[victim.address]

    def remove(self, rows: list[dict]) -> int:
        """0.25: the bridge says a gateway no longer has the device – drop that gateway's value at once."""
        n = 0
        with self._lock:
            for r in rows or []:
                d = self.devices.get(str(r.get("address") or "").upper())
                src = str(r.get("source") or "").upper()
                if d is not None and src in d.seen:
                    d.seen.pop(src, None)
                    d.rssi.pop(src, None)
                    n += 1
        return n

    def apply_bridge(self, msg: dict, now: float | None = None) -> int:
        """0.25: one message of the Bifrost Bridge stream: gateway list, new/changed values, gone values."""
        scanners = msg.get("scanners")
        if isinstance(scanners, list):
            rows = [r for r in scanners if isinstance(r, dict) and r.get("source")]
            self.set_source_names({str(r["source"]): str(r.get("name") or r["source"])[:64] for r in rows})
            self.gateways = sorted(str(r["source"]).upper() for r in rows)
            self.gateway_devices = {str(r["source"]).upper(): str(r["device_id"]) for r in rows if isinstance(r.get("device_id"), str) and DEVICE_ID.fullmatch(r["device_id"])}
        now = time.time() if now is None else now
        adds = [a for a in msg.get("add") or [] if isinstance(a, dict)] if isinstance(msg.get("add"), list) else []
        st = self.stream
        st["msgs"] += 1
        st["rows"] += len(adds)
        st["last"] = now
        try:
            n = self.ingest(adds, now)
        except Exception as err:  # noqa: BLE001 – one bad value must not stop the stream: take them one by one
            n = 0
            st["err"] = f"{type(err).__name__}: {err}"[:120]
            for a in adds:
                try:
                    n += self.ingest([a], now)
                except Exception:  # noqa: BLE001
                    st["bad"] += 1
        st["kept"] += n
        ages = sorted(now - a["time"] for a in adds if isinstance(a.get("time"), int | float) and not isinstance(a.get("time"), bool))
        if ages:
            st["age"] = round(ages[len(ages) // 2], 1)  # median advert age: shows a clock or time problem
        rem = msg.get("remove")
        if isinstance(rem, list):
            st["removed"] += self.remove([r for r in rem if isinstance(r, dict)])
        return n

    def set_source_names(self, names: dict[str, str]) -> None:
        with self._lock:
            for src, name in names.items():
                self.sources.setdefault(src.upper(), {"name": name, "last": 0, "count": 0})["name"] = name

    def prune(self, now: float | None = None, keep: set[str] | None = None) -> list[str]:
        """Drop rotating devices after 15 min and fixed ones after 90 days (unless kept). Returns dropped fixed addresses."""
        now = time.time() if now is None else now
        dropped = []
        with self._lock:
            for addr, d in list(self.devices.items()):
                age = now - d.last
                passing = not d.rotating and d.last - d.first < TRANSIENT.total_seconds() and age > TRANSIENT.total_seconds()
                old = not d.rotating and age > FIXED_KEEP.total_seconds()
                if (d.rotating and age > ROTATING_KEEP.total_seconds()) or ((passing or old) and addr not in (keep or set())):
                    del self.devices[addr]
                    if not d.rotating:
                        dropped.append(addr)
        return dropped

    def present(self, now: float | None = None) -> list[Device]:
        now = time.time() if now is None else now
        with self._lock:
            return [d for d in self.devices.values() if now - d.last <= PRESENT_S]

    @staticmethod
    def fresh(d: Device, now: float | None = None) -> set[str]:
        """Gateways that heard the device within STALE_S – only these may pick the floor or the strongest gateway."""
        now = time.time() if now is None else now
        return {s for s, t in d.seen.items() if now - t <= STALE_S}

    def vector(self, d: Device, now: float | None = None) -> dict[str, float]:
        """Current signal strength per scanner. A scanner that stops hearing the device fades towards −100 dBm
        over FADE_S seconds instead of dropping out at once (a missed advert must not move the dot)."""
        now = time.time() if now is None else now
        out = {}
        for s, r in d.rssi.items():
            age = now - d.seen.get(s, 0)
            if age <= HOLD_S:
                out[s] = r
            elif age <= HOLD_S + FADE_S:
                out[s] = r + (MIN_RSSI - r) * (age - HOLD_S) / FADE_S
        return out


def rssi_to_m(rssi: float) -> float:
    return 10 ** ((REF_RSSI - rssi) / (10 * PATH_N))


def m_to_rssi(m: float) -> float:
    return REF_RSSI - 10 * PATH_N * math.log10(max(m, 0.1))


def _filtered(d: Device, src: str, rssi: float, now: float) -> float:
    """1. Jump gate: a reading that would mean moving away from this gateway faster than MAX_SPEED is limited.
    2. Median of the last WINDOW_S seconds (single outliers – a body between phone and Shelly – do not count).
    3. Asymmetric: the median of the last three readings counts when it is stronger, then a filter where a stronger signal (closer) is taken fast and a weaker one slowly – noise almost
       always makes a device look further away. After a long silence the filter starts fresh."""
    prev = d.rssi.get(src)
    fresh = prev is None or now - d.seen.get(src, 0) > HOLD_S + FADE_S
    if not fresh and rssi < prev:
        dt = max(0.5, now - d.seen.get(src, now))
        rssi = max(rssi, m_to_rssi(rssi_to_m(prev) + MAX_SPEED * dt))
    win = [(t, v) for t, v in d.win.get(src, []) if now - t <= WINDOW_S]
    win.append((now, rssi))
    d.win[src] = win[-20:]
    med = statistics.median(v for _, v in d.win[src])
    if len(d.win[src]) >= 3:  # closer at once: 2 of the last 3 readings stronger is enough (one reflection is not)
        med = max(med, statistics.median(v for _, v in d.win[src][-3:]))
    if fresh:
        return med
    return prev + (UP_ALPHA if med > prev else DOWN_ALPHA) * (med - prev)


# --- positions -------------------------------------------------------------------------------
def _w(rssi: float) -> float:
    return 10 ** ((rssi + 100) / 20)


SAME_PLACE_M = 0.5  # 0.25.3: placed gateways this close on one floor count as one place


def groups(scanners: dict[str, dict]) -> dict[str, str]:
    """0.25.3: source → key of its place. Gateways on one floor at most SAME_PLACE_M apart share a key (the first source)."""
    srcs = sorted(scanners)
    parent = {s: s for s in srcs}

    def root(s: str) -> str:
        while parent[s] != s:
            parent[s] = parent[parent[s]]
            s = parent[s]
        return s

    for i, a in enumerate(srcs):
        for b in srcs[i + 1 :]:
            ga, gb = scanners[a], scanners[b]
            if ga.get("floor") == gb.get("floor") and math.hypot(ga["x"] - gb["x"], ga["y"] - gb["y"]) <= SAME_PLACE_M:
                ra, rb = root(a), root(b)
                if ra != rb:
                    parent[max(ra, rb)] = min(ra, rb)
    return {s: root(s) for s in srcs}


def merge_places(vec: dict[str, float], group: dict[str, str]) -> dict[str, float]:
    """0.25.3: one value per place – the mean of the members that hear the device; a gateway not on the map stays alone."""
    acc: dict[str, list[float]] = {}
    for s, r in vec.items():
        acc.setdefault(group.get(s, s), []).append(r)
    return {k: statistics.fmean(v) for k, v in acc.items()}


def place_scanners(scanners: dict[str, dict], group: dict[str, str]) -> dict[str, dict]:
    """The position of each place: the mean of its members."""
    acc: dict[str, list[dict]] = {}
    for s, g in scanners.items():
        acc.setdefault(group.get(s, s), []).append(g)
    return {k: {**v[0], "x": statistics.fmean(g["x"] for g in v), "y": statistics.fmean(g["y"] for g in v)} for k, v in acc.items()}


def centroid(vec: dict[str, float], scanners: dict[str, dict], offsets: dict[str, float] | None = None, fresh: set[str] | None = None) -> dict | None:
    """Weighted centre of the strongest placed scanners on the floor of the strongest one. Gateway offsets (learned
    from calibration points) even out loud and quiet gateways; only a fresh gateway may pick the floor."""
    off = offsets or {}
    placed = sorted(((r - off.get(s, 0.0), scanners[s], s) for s, r in vec.items() if s in scanners), key=lambda x: -x[0])
    if not placed:
        return None
    lead = next((p for p in placed if fresh is None or p[2] in fresh), placed[0])
    floor = lead[1]["floor"]
    top = [p for p in placed if p[1]["floor"] == floor][:3]
    tw = sum(_w(r) for r, _, _ in top)
    x = sum(_w(r) * s["x"] for r, s, _ in top) / tw
    y = sum(_w(r) * s["y"] for r, s, _ in top) / tw
    err = 2.0 if len(top) == 1 else 1.5 if len(top) == 2 else 1.2
    return {"floor": floor, "x": round(x, 1), "y": round(y, 1), "err": err, "method": "centre"}


def _dist(a: dict[str, float], b: dict[str, float]) -> float:
    keys = set(a) | set(b)
    if not keys:
        return 1e9
    return math.sqrt(sum((a.get(k, MIN_RSSI) - b.get(k, MIN_RSSI)) ** 2 for k in keys) / len(keys))


def knn(vec: dict[str, float], samples: list[dict], k: int | None = None) -> dict | None:
    """Fingerprint match over all scanners of the house: floor by weighted majority of the k nearest calibration
    points, position = their mean weighted by closeness (lands between points instead of snapping to one)."""
    if len(samples) < 3 or not vec:
        return None
    k = k or max(3, min(5, len(samples) // 4))
    near = sorted(((_dist(vec, s["vec"]), s) for s in samples), key=lambda x: x[0])[:k]
    wts = [(1.0 / (d + 1.0) ** 2, s) for d, s in near]
    score: dict[str, float] = {}
    for w, s in wts:
        score[s["floor"]] = score.get(s["floor"], 0.0) + w
    floor = max(score, key=score.get)
    same = [(w, s) for w, s in wts if s["floor"] == floor]
    tw = sum(w for w, _ in same)
    x = sum(w * s["x"] for w, s in same) / tw
    y = sum(w * s["y"] for w, s in same) / tw
    spread = math.sqrt(sum(w * ((s["x"] - x) ** 2 + (s["y"] - y) ** 2) for w, s in same) / tw)
    return {
        "floor": floor,
        "x": round(x, 2),
        "y": round(y, 2),
        "err": round(max(0.5, spread), 1),  # spread of the matching points – the measured accuracy is usually this good
        "method": "fingerprint",
        "floor_sure": score[floor] >= 0.75 * sum(score.values()),
    }


def locate(vec: dict[str, float], scanners: dict[str, dict], samples: list[dict], offsets: dict[str, float] | None = None, fresh: set[str] | None = None) -> dict | None:
    """0.25.3: gateways at the same place count once – in the fingerprint and in the centre calculation."""
    group = groups(scanners)
    if any(group[s] != s for s in group):
        off = offsets or {}
        live = merge_places({s: r - off.get(s, 0.0) for s, r in vec.items()}, group)
        pts = [{**p, "vec": merge_places(p.get("vec") or {}, group)} for p in samples]
        places = place_scanners(scanners, group)
        fresh_places = {group.get(s, s) for s in fresh} if fresh is not None else None
        return knn(merge_places(vec, group), pts) or centroid(live, places, None, fresh_places)
    return knn(vec, samples) or centroid(vec, scanners, offsets, fresh)


def gateway_offsets(samples: list[dict], scanners: dict[str, dict]) -> dict[str, float]:
    """dB correction per gateway from the calibration points: fit rssi = A − 10·n·log10(distance) over all
    (point, gateway) pairs on the same floor, then each gateway's median deviation from that line (≥ 3 points)."""
    pairs = []
    for s in samples:
        for src, r in (s.get("vec") or {}).items():
            g = scanners.get(src)
            if g and g["floor"] == s.get("floor") and r > MIN_RSSI + 5:
                pairs.append((src, math.log10(max(0.5, math.hypot(g["x"] - s["x"], g["y"] - s["y"]))), r))
    if len(pairs) < 6 or len({p[0] for p in pairs}) < 2:
        return {}
    mx = statistics.fmean(p[1] for p in pairs)
    my = statistics.fmean(p[2] for p in pairs)
    sxx = sum((p[1] - mx) ** 2 for p in pairs)
    slope = sum((p[1] - mx) * (p[2] - my) for p in pairs) / sxx if sxx > 1e-9 else -25.0
    slope = max(-40.0, min(-15.0, slope))  # path-loss exponent 1.5 … 4
    a = my - slope * mx
    res: dict[str, list[float]] = {}
    for src, lx, r in pairs:
        res.setdefault(src, []).append(r - (a + slope * lx))
    return {src: round(max(-15.0, min(15.0, statistics.median(v))), 1) for src, v in res.items() if len(v) >= 3}


def rect_depth(rects: list, x: float, y: float) -> float:
    """How far (m) a point lies inside a room: the largest distance to the edge over the rectangles holding it."""
    best = -1.0
    for q in rects:
        x0, y0, w, h = q
        if x0 <= x <= x0 + w and y0 <= y <= y0 + h:
            best = max(best, min(x - x0, x0 + w - x, y - y0, y0 + h - y))
    return best


class RoomKeeper:
    """A device changes room only after ROOM_FIXES fixes in the new room or once it is ROOM_DEPTH m inside it;
    every decision keeps its reason (shown at the device)."""

    def __init__(self) -> None:
        self.state: dict[str, dict] = {}

    def update(self, key: str, room: str | None, depth: float, now: float, open_pairs: set | None = None) -> tuple[str | None, dict]:
        """``open_pairs`` (0.27): area pairs joined by an open wall – one real room, so one fix less is needed."""
        st = self.state.get(key)
        if st is None or now - st["t"] > 300:
            st = self.state[key] = {"room": room, "since": now, "why": "first", "fixes": 1, "depth": round(max(depth, 0.0), 1), "cand": None, "n": 0, "t": now}
        st["t"] = now
        if room == st["room"]:
            st["cand"], st["n"] = None, 0
        else:
            if st["cand"] != room:
                st["cand"], st["n"] = room, 0
            st["n"] += 1
            need = ROOM_FIXES - 1 if open_pairs and room and st["room"] and tuple(sorted((room, st["room"]))) in open_pairs else ROOM_FIXES
            if room is None or st["n"] >= need or depth >= ROOM_DEPTH:
                why = "fixes" if st["n"] >= need else "depth"
                st.update(room=room, since=now, why=why, fixes=st["n"], depth=round(max(depth, 0.0), 1), cand=None, n=0)
        for k in [k for k, v in self.state.items() if now - v["t"] > 600]:
            del self.state[k]
        return st["room"], {"since": datetime.fromtimestamp(st["since"], UTC).isoformat(timespec="seconds"), "why": st["why"], "fixes": st["fixes"], "depth": st["depth"]}


def accuracy(samples: list[dict]) -> dict[str, dict]:
    """Leave-one-out error per floor: how far the fingerprint match lands from where the owner stood."""
    out: dict[str, list[float]] = {}
    floor_ok: dict[str, list[bool]] = {}
    for i, s in enumerate(samples):
        rest = samples[:i] + samples[i + 1 :]
        p = knn(s["vec"], rest)
        if not p:
            continue
        floor_ok.setdefault(s["floor"], []).append(p["floor"] == s["floor"])
        if p["floor"] == s["floor"]:
            out.setdefault(s["floor"], []).append(math.hypot(p["x"] - s["x"], p["y"] - s["y"]))
    res = {}
    for f, oks in floor_ok.items():
        errs = out.get(f, [])
        res[f] = {"error_m": round(statistics.median(errs), 1) if errs else None, "floor_hit": round(100 * sum(oks) / len(oks)), "samples": len(oks)}
    return res


def proposals(m: dict, per_m2: float = 9.0) -> list[dict]:
    """Calibration points: about one per 9 m² of each room/outside area (at least one), at rectangle centres."""
    pts = []
    for r in m.get("rooms", []):
        for q in r["rects"]:
            area = q[2] * q[3]
            n = max(1, round(area / per_m2)) if q is r["rects"][0] or area >= 4 else 0
            cols = max(1, round(math.sqrt(n * q[2] / max(q[3], 0.1))))
            rows = max(1, math.ceil(n / cols))
            for i in range(rows):
                for j in range(cols):
                    pts.append({"x": round(q[0] + (j + 0.5) * q[2] / cols, 1), "y": round(q[1] + (i + 0.5) * q[3] / rows, 1), "area": r["area"], "outside": bool(r.get("outside"))})
    return pts[:120]


def in_rects(rects: list, x: float, y: float) -> bool:
    return any(q[0] <= x <= q[0] + q[2] and q[1] <= y <= q[1] + q[3] for q in rects)


class Hysteresis:
    """Zone occupancy: on after `enter` seconds inside, off after `leave` seconds outside."""

    def __init__(self, enter: float = 20, leave: float = 60) -> None:
        self.enter, self.leave = enter, leave
        self.state: dict[str, bool] = {}
        self._since: dict[str, float] = {}

    def update(self, key: str, inside: bool, now: float) -> bool:
        cur = self.state.get(key, False)
        if inside == cur:
            self._since.pop(key, None)
            return cur
        start = self._since.setdefault(key, now)
        if now - start >= (self.enter if inside else self.leave):
            self.state[key] = inside
            self._since.pop(key, None)
        return self.state.get(key, False)


class Calibration:
    """One measurement at a time: collect 20 s of rssi per scanner for the chosen device."""

    def __init__(self, tracker: Tracker) -> None:
        self.tracker = tracker
        self.device: str | None = None  # address or tracker entity id (resolved each time)
        self.active: dict | None = None
        self._buf: dict[str, list[float]] = {}
        self._lock = threading.Lock()
        tracker.listeners.append(self._on)

    def _on(self, addr: str, src: str, rssi: float, t: float) -> None:
        a = self.active
        if a and addr == a["address"] and t <= a["until"]:
            with self._lock:
                self._buf.setdefault(src, []).append(rssi)

    def start(self, address: str, floor: str, x: float, y: float, now: float | None = None) -> dict:
        now = time.time() if now is None else now
        with self._lock:
            self._buf = {}
            self.active = {"address": address, "floor": floor, "x": x, "y": y, "until": now + CAL_SECONDS, "started": now}
        return self.status(now)

    def status(self, now: float | None = None) -> dict:
        now = time.time() if now is None else now
        a = self.active
        if not a:
            return {"running": False}
        with self._lock:
            live = {s: round(statistics.median(v), 1) for s, v in self._buf.items() if v}
        return {"running": now < a["until"], "left": max(0, round(a["until"] - now)), "floor": a["floor"], "x": a["x"], "y": a["y"], "live": live}

    def finish(self, now: float | None = None) -> dict | None:
        """The finished sample (or None): median per scanner, quality by number of scanners and spread."""
        now = time.time() if now is None else now
        a = self.active
        if not a or now < a["until"]:
            return None
        with self._lock:
            buf, self._buf, self.active = self._buf, {}, None
        vec = {s: round(statistics.median(v), 1) for s, v in buf.items() if len(v) >= 2}
        spread = statistics.fmean(statistics.pstdev(v) for v in buf.values() if len(v) >= 2) if vec else 99
        quality = "good" if len(vec) >= 3 and spread < 6 else "weak" if vec else "none"
        return {"floor": a["floor"], "x": a["x"], "y": a["y"], "vec": vec, "quality": quality, "scanners": len(vec), "at": datetime.now(UTC).isoformat(timespec="seconds")}


# --- calm positions ----------------------------------------------------------------------------
CALM = {
    # alpha: low-pass of the measured position per step · dead: dead band in m · speed: max m/s · hold/agree: floor change
    "calm": {"alpha": 0.25, "dead": 0.8, "speed": 1.0, "hold": 20.0, "agree": 3},
    "normal": {"alpha": 0.4, "dead": 0.5, "speed": 1.5, "hold": 15.0, "agree": 2},
    "fast": {"alpha": 0.7, "dead": 0.3, "speed": 3.0, "hold": 6.0, "agree": 1},
}


class Smoother:
    """Keeps the shown position of each device calm: walking-speed limit, dead band, and a floor change only
    after agreeing results (or when the old floor's scanners no longer hear the device)."""

    FORGET_S = 300.0

    def __init__(self) -> None:
        self.state: dict[str, dict] = {}
        self._lock = threading.Lock()

    def update(self, key: str, raw: dict | None, now: float, mode: str = "normal", old_floor_heard: bool = True) -> dict | None:
        p = CALM.get(mode, CALM["normal"])
        with self._lock:
            for k in [k for k, v in self.state.items() if now - v["t"] > self.FORGET_S]:
                del self.state[k]
            if raw is None:
                return None
            st = self.state.get(key)
            if st is None:
                st = self.state[key] = {"floor": raw["floor"], "x": raw["x"], "y": raw["y"], "fx": raw["x"], "fy": raw["y"], "t": now, "cand": None, "since": now, "n": 0, "err": raw.get("err", 2.0)}
                return self._out(st, raw)
            dt = max(0.0, min(30.0, now - st["t"]))
            st["t"] = now
            if raw["floor"] != st["floor"]:
                if st["cand"] != raw["floor"]:
                    st["cand"], st["since"], st["n"] = raw["floor"], now, 0
                st["n"] += 1
                if not old_floor_heard or st["n"] >= p["agree"] or now - st["since"] >= p["hold"]:
                    st.update(floor=raw["floor"], x=raw["x"], y=raw["y"], fx=raw["x"], fy=raw["y"], cand=None, n=0, err=raw.get("err", 2.0))
                return self._out(st, raw)
            st["cand"], st["n"] = None, 0
            st["err"] = 0.7 * st["err"] + 0.3 * raw.get("err", st["err"])
            # 1. low-pass of the measured position (noise), 2. the shown dot follows it outside the dead band at walking speed
            st["fx"] += p["alpha"] * (raw["x"] - st["fx"])
            st["fy"] += p["alpha"] * (raw["y"] - st["fy"])
            dx, dy = st["fx"] - st["x"], st["fy"] - st["y"]
            dist = math.hypot(dx, dy)
            # the dead band only decides when the dot starts moving; once it moves it goes all the way (no lag)
            if dist <= (0.1 if st.get("moving") else max(p["dead"], st["err"] / 2)):
                st["moving"] = False
                return self._out(st, raw)
            st["moving"] = True
            step = min(dist, p["speed"] * max(dt, 1.0))
            st["x"] += dx / dist * step
            st["y"] += dy / dist * step
            return self._out(st, raw)

    @staticmethod
    def _out(st: dict, raw: dict) -> dict:
        return {**raw, "floor": st["floor"], "x": round(st["x"], 2), "y": round(st["y"], 2), "err": round(st["err"], 1), "raw": {"x": raw["x"], "y": raw["y"], "floor": raw["floor"]}}
