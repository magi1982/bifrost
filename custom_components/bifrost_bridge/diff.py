"""Pure logic of the Bifrost Bridge: no Home Assistant import, testable on its own.

The bridge reads, per Bluetooth gateway (HA "scanner"), every device it heard with RSSI and time. It sends the
app a full snapshot on subscribe and after that only the changes: new or changed device per gateway, and gone.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

PROTOCOL = 1  # the app checks this number; raise it only for a breaking change of the message format
MAX_PER_SCANNER = 2000  # newest devices per gateway, the rest is left out
MAX_BYTES = 64 * 1024  # one WebSocket message at most; bigger changes are split
INTERVALS = (0.25, 0.5)
DEFAULT_INTERVAL = 0.5


@dataclass(frozen=True)
class Reading:
    """What one gateway knows about one device right now. `mono` is HA's time.monotonic() of the last advert."""

    rssi: int
    mono: float
    name: str = ""
    mfr: tuple = ()  # ((company id, hex), …) sorted
    svc: tuple = ()  # ((uuid, hex), …) sorted
    uuids: tuple = ()
    tx: int | None = None


@dataclass
class Scanner:
    source: str
    name: str
    readings: dict[str, Reading] = field(default_factory=dict)  # address -> reading
    device_id: str | None = None  # the HA device of this receiver, when HA gives it


def wall_time(mono_ts: float, mono_now: float, wall_now: float) -> float:
    """HA keeps advert times on the monotonic clock; the app needs UTC epoch seconds."""
    return round(wall_now - max(0.0, mono_now - mono_ts), 2)


def limit(readings: dict[str, Reading], n: int = MAX_PER_SCANNER) -> dict[str, Reading]:
    """At most n devices per gateway: the ones heard last win."""
    if len(readings) <= n:
        return readings
    keep = sorted(readings.items(), key=lambda kv: kv[1].mono, reverse=True)[:n]
    return dict(keep)


def _row(source: str, addr: str, r: Reading, mono_now: float, wall_now: float, full: bool) -> dict:
    row = {"source": source, "address": addr, "rssi": r.rssi, "time": wall_time(r.mono, mono_now, wall_now)}
    if full:
        if r.name:
            row["name"] = r.name
        if r.mfr:
            row["manufacturer_data"] = dict(r.mfr)
        if r.svc:
            row["service_data"] = dict(r.svc)
        if r.uuids:
            row["service_uuids"] = list(r.uuids)
        if r.tx is not None:
            row["tx_power"] = r.tx
    return row


def _meta(r: Reading) -> tuple:
    return (r.name, r.mfr, r.svc, r.uuids, r.tx)


class Differ:
    """Remembers what one subscriber already got and returns only what changed since then."""

    def __init__(self) -> None:
        self.sent: dict[tuple[str, str], Reading] = {}
        self.scanners: dict[str, str] = {}
        self.started = False

    def step(self, scanners: list[Scanner], mono_now: float, wall_now: float) -> dict | None:
        """One poll. Returns the change message, or None when nothing changed (the first call is the snapshot)."""
        snapshot = not self.started
        self.started = True
        names = {s.source: (s.name, s.device_id) for s in scanners}  # a rename or a new device ID is sent at once
        now: dict[tuple[str, str], Reading] = {}
        for s in scanners:
            for addr, r in limit(s.readings).items():
                now[(s.source, addr)] = r
        add, remove = [], []
        for key, r in now.items():
            old = self.sent.get(key)
            if old is None or old.rssi != r.rssi or old.mono != r.mono or _meta(old) != _meta(r):
                add.append(_row(key[0], key[1], r, mono_now, wall_now, full=old is None or _meta(old) != _meta(r)))
        for key in self.sent.keys() - now.keys():
            remove.append({"source": key[0], "address": key[1]})
        msg: dict = {}
        if snapshot or names != self.scanners:
            last = {}
            for s in scanners:
                monos = [r.mono for r in s.readings.values()]
                last[s.source] = wall_time(max(monos), mono_now, wall_now) if monos else None
            msg["scanners"] = [{"source": src, "name": nm, "last": last.get(src), **({"device_id": did} if did else {})} for src, (nm, did) in sorted(names.items())]
        if add:
            msg["add"] = add
        if remove:
            msg["remove"] = sorted(remove, key=lambda x: (x["source"], x["address"]))
        self.sent, self.scanners = now, names
        if snapshot:
            msg["snapshot"] = True
            msg.setdefault("add", [])
            return msg
        return msg or None


def size(obj: dict) -> int:
    return len(json.dumps(obj, separators=(",", ":")).encode())


def split(msg: dict, max_bytes: int = MAX_BYTES) -> list[dict]:
    """Cut a change message into parts of at most max_bytes. Scanners and the snapshot flag go with the first part."""
    if size(msg) <= max_bytes:
        return [msg]
    head = {k: v for k, v in msg.items() if k not in ("add", "remove")}
    parts: list[dict] = []
    cur: dict = dict(head)
    cur_size = size(cur)
    for key in ("remove", "add"):
        for row in msg.get(key) or []:
            n = size(row) + 1
            if cur.get(key) is None:
                n += len(key) + 5
            if cur_size + n > max_bytes and (cur.get("add") or cur.get("remove")):
                parts.append(cur)
                cur, cur_size = {}, 2
                n = size(row) + len(key) + 6
            cur.setdefault(key, []).append(row)
            cur_size += n
    if cur.get("add") or cur.get("remove") or not parts:
        parts.append(cur)
    for i, p in enumerate(parts):
        p["part"], p["parts"] = i + 1, len(parts)
    return parts


def info(version: str, ha_version: str, scanners: int, interval: float, error: str | None = None) -> dict:
    # "entities": 0.27.1 – the bridge can carry Bifrost's own entities (the app then stops using MQTT)
    return {"version": version, "protocol": PROTOCOL, "ha_version": ha_version, "scanners": scanners, "interval": interval, "error": error, "entities": True}
