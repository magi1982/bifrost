"""0.50: gateway health over 7 days, gateways at one place, Shelly scan mode (NEXT.md 0.50 proposals 18–20).

Everything here reads only what the Bluetooth tracker already has. Nothing is read from HA.
"""

from __future__ import annotations

import statistics
import time
from datetime import UTC, datetime

DAYS = 7
HEARD_S = 120  # a gateway heard in the last 2 minutes is "up"
STEP_MAX_S = 300  # a long pause of Bifrost itself does not count as gateway time
SILENCE_PUSH_S = 1800  # push after more than 30 minutes of silence
PAIR_FRESH_S = 60  # both gateways heard the device in the last minute
PAIR_MIN_DEVICES = 5
PAIR_MAX_DB = 3.0
PAIR_MIN_TICKS = 20
PAIR_SHARE = 0.8
SCAN_MIN_ADVERTS = 100
SCAN_LOW = 0.3
SCAN_OTHERS = 0.6


def _day(now: float) -> str:
    return datetime.fromtimestamp(now, UTC).strftime("%Y-%m-%d")


class GatewayHealth:
    """Per gateway and day: seconds heard, seconds Bifrost listened, gaps and the longest gap."""

    def __init__(self, data: dict | None = None) -> None:
        data = data if isinstance(data, dict) else {}
        days, pairs = data.get("days"), data.get("pairs")
        self.days: dict[str, dict[str, dict]] = {k: v for k, v in days.items() if isinstance(v, dict)} if isinstance(days, dict) else {}
        self.pairs: dict[str, dict] = {k: v for k, v in pairs.items() if isinstance(v, dict)} if isinstance(pairs, dict) else {}
        self.gap: dict[str, float] = {}  # source → start of the open gap
        self.pushed: set[str] = set()  # sources pushed for the open gap
        self.last_tick: float | None = None

    def data(self) -> dict:
        return {"days": self.days, "pairs": self.pairs}

    # --- 18 · health and silence ---------------------------------------------------------------
    def tick(self, sources: dict[str, dict], now: float | None = None) -> list[str]:
        """Count one step. Returns the sources that are silent for more than 30 minutes (once per gap)."""
        now = time.time() if now is None else now
        step = 0.0 if self.last_tick is None else max(0.0, min(STEP_MAX_S, now - self.last_tick))
        self.last_tick = now
        alive = any(now - (v.get("last") or 0) < HEARD_S for v in sources.values())
        if not alive:
            return []  # no gateway heard at all: that is the stream or the bridge, not a gateway
        day = _day(now)
        out = []
        for src, v in sources.items():
            heard = now - (v.get("last") or 0) < HEARD_S
            d = self.days.setdefault(src, {}).setdefault(day, {"up": 0.0, "seen": 0.0, "gaps": 0, "long": 0.0})
            d["up"] = round(d["up"] + step, 1)
            if heard:
                d["seen"] = round(d["seen"] + step, 1)
                start = self.gap.pop(src, None)
                self.pushed.discard(src)
                if start is not None:
                    d["long"] = max(d["long"], round(now - start))
                continue
            if src not in self.gap:
                self.gap[src] = max(v.get("last") or now, now - HEARD_S)
                d["gaps"] += 1
            if now - self.gap[src] > SILENCE_PUSH_S and src not in self.pushed:
                self.pushed.add(src)
                out.append(src)
            d["long"] = max(d["long"], round(now - self.gap[src]))
        self._trim(now)
        return out

    def _trim(self, now: float) -> None:
        keep = {_day(now - i * 86400) for i in range(DAYS)}
        for src in list(self.days):
            self.days[src] = {k: v for k, v in self.days[src].items() if k in keep}
            if not self.days[src]:
                del self.days[src]

    def strip(self, src: str, now: float | None = None) -> list[dict]:
        """7 days, oldest first: share heard (0–100, None = no data), gaps, longest gap in minutes."""
        now = time.time() if now is None else now
        out = []
        for i in range(DAYS - 1, -1, -1):
            day = _day(now - i * 86400)
            d = self.days.get(src, {}).get(day)
            pct = round(100 * d["seen"] / d["up"]) if d and d["up"] >= 60 else None
            out.append({"day": day, "pct": pct, "gaps": d["gaps"] if d else 0, "long": round(d["long"] / 60) if d else 0})
        return out

    # --- 19 · two gateways at one place --------------------------------------------------------
    def pair_tick(self, devices: list, now: float | None = None) -> None:
        """For each pair of gateways: is the median RSSI difference over the shared devices at most 3 dB?"""
        now = time.time() if now is None else now
        vecs: dict[str, dict[str, float]] = {}
        for d in devices:
            fresh = {s: r for s, r in (getattr(d, "rssi", None) or {}).items() if now - (d.seen.get(s) or 0) < PAIR_FRESH_S}
            if len(fresh) >= 2:
                vecs[d.address] = fresh
        srcs = sorted({s for v in vecs.values() for s in v})
        for i, a in enumerate(srcs):
            for b in srcs[i + 1 :]:
                diffs = [abs(v[a] - v[b]) for v in vecs.values() if a in v and b in v]
                if len(diffs) < PAIR_MIN_DEVICES:
                    continue
                p = self.pairs.setdefault(f"{a}|{b}", {"n": 0, "close": 0})
                p["n"] += 1
                p["close"] += 1 if statistics.median(diffs) <= PAIR_MAX_DB else 0
                p["last"] = round(now)
                if p["n"] > 500:  # keep the recent picture: halve the counts
                    p["n"], p["close"] = p["n"] // 2, p["close"] // 2
        for k in [k for k, p in self.pairs.items() if now - p.get("last", 0) > DAYS * 86400]:
            del self.pairs[k]

    def same_place(self, known_same: set[frozenset] | None = None) -> list[tuple[str, str]]:
        """Pairs that hear (almost) the same – one of them can probably move. Pairs the map already joins are left out."""
        known_same = known_same or set()
        out = []
        for k, p in sorted(self.pairs.items()):
            a, _, b = k.partition("|")
            if frozenset((a, b)) in known_same:
                continue
            if p["n"] >= PAIR_MIN_TICKS and p["close"] / p["n"] >= PAIR_SHARE:
                out.append((a, b))
        return out


# --- 20 · Shelly scan mode ---------------------------------------------------------------------
def passive_scanners(sources: dict[str, dict]) -> list[str]:
    """Gateways that get few names from devices whose name is known, while the other gateways get many.

    An active scan asks each device for its scan response, which usually carries the name. A passive scan does not.
    """
    share = {s: v.get("nm", 0) / v["kn"] for s, v in sources.items() if (v.get("kn") or 0) >= SCAN_MIN_ADVERTS}
    out = []
    for s, sh in share.items():
        others = [x for o, x in share.items() if o != s]
        if others and sh < SCAN_LOW and statistics.median(others) >= SCAN_OTHERS:
            out.append(s)
    return sorted(out)
