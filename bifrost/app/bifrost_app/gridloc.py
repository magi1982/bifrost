"""0.32: locating as a probability map – every cell of the 3D house (rooms, outside areas, the garden) is scored.

* Expected RSSI per cell and gateway: A − 10·n·log10(d3D) − ceiling loss × floors between − outer-wall loss.
  The gateway offsets (learned from calibration points) and the transmit offset per device are added.
* A robust Student-t likelihood; a fresh gateway that does NOT hear the device lowers the cells where it should.
* A forward filter on the grid: walking speed, a floor change only on stair cells, inside ↔ outside near doors.
* Motion sensors are soft anchors for every device whose own signal fits (never exclusive, never guessed).
Stdlib only. Bifrost only reads – nothing is switched.
"""

from __future__ import annotations

import itertools
import math
import statistics
from collections import deque

from . import house3d as h3
from .housemap import floor_open_of, in_floor_open, open_pairs

MIN_RSSI = -100.0
CELL_M = 1.0
GARDEN_M = 15.0
MAX_CELLS = 2500  # a small host: above this the cells grow by themselves
A0, N0 = -59.0, 2.5  # rssi at 1 m, path-loss exponent (start values)
# 0.48: no house type any more – damping starts here and is learned per house (fit_loss), the transmit
# strength per device (tx offsets) and the offset per gateway are learned too
LOSS_START = {"ceiling": 4.0, "wall": 6.0, "inner": 3.0}  # 0.50: "inner" = one wall between two rooms
SIGMA, NU = 6.0, 4.0  # Student-t noise
DETECT = -92.0  # below this a gateway usually does not hear a device
SPEED = 2.0  # m/s – walking
DEVICE_Z, GATEWAY_Z = 1.0, 1.5  # m above the floor
FIT_MIN = 0.25  # an anchor helps a device only when this much of its own probability lies in the coverage
AMBIG = 1.5  # two anchors that fit about equally: the hint is dropped
METHODS = ("auto", "classic", "grid")
MISS_FLOOR = 0.06  # 0.37: "not heard" can lower a cell to at most a quarter
OUT_LL = {"garden": -0.5, "outside": -0.15}  # 0.37: per look – phones are mostly inside; the garden must be earned
GARDEN_SURE = 0.6  # 0.37: the garden is named only when it holds this much of the probability
LOSS_MAX = 20.0  # 0.37: learned wall / ceiling damping stays in 0–20 dB
FIT_POINTS = 8  # at least this many calibration points before Bifrost learns the damping
FIT_ROWS = 3  # 0.50: a single value (one floor pair, inner walls) is learned only from this many readings that cross it
FLOOR_KEEP = 0.2
FLOOR_VOTE = 0.15
UNSURE = 0.7  # 0.50: two rooms are "almost equal" when the second has this share of the first


def pair_key(a: str, b: str) -> str:
    """0.50: one key per pair of neighbouring floors (lower|upper in the house order)."""
    return f"{a}|{b}"


def _t_log(r: float) -> float:
    return -0.5 * (NU + 1) * math.log1p(r * r / (NU * SIGMA * SIGMA))


def _miss_log(e: float) -> float:
    """log P(not heard | expected rssi e) – a soft detection limit.

    0.37: a gateway that did not report a device in this look is weak evidence only – Shelly and ESP proxies skip
    adverts all the time. Before (floor 0.02) one silent gateway next to the phone pushed it far away, often into the
    garden."""
    p = 1.0 / (1.0 + math.exp((e - DETECT) / 3.0))
    return math.log(max(MISS_FLOOR, min(0.999, p)))


class Grid:
    """Cells of all floors in one house frame, the expected signal per cell and gateway, and the neighbours."""

    def __init__(
        self,
        maps: dict[str, dict],
        levels: dict[str, int | None],
        scanners: dict[str, dict],
        cell: float = CELL_M,
        garden: float = GARDEN_M,
        offsets: dict[str, float] | None = None,
        loss: dict | None = None,
    ) -> None:
        self.maps, self.levels = maps, levels
        self.loss = dict(LOSS_START)
        for key in ("ceiling", "wall", "inner"):  # 0.37: learned from the calibration points (0.50: inner walls)
            if loss and isinstance(loss.get(key), (int, float)):
                self.loss[key] = max(0.0, min(LOSS_MAX, float(loss[key])))
        # 0.50: damping per pair of neighbouring floors (wood above, concrete below) – learned, else "ceiling"
        self.pairs: dict[str, float] = {}
        for k, v in ((loss or {}).get("pairs") or {}).items():
            if isinstance(k, str) and len(k) <= 120 and isinstance(v, (int, float)) and v == v:
                self.pairs[k] = max(0.0, min(LOSS_MAX, float(v)))
        self.order = [f for _, f in sorted(((h3.elevation(m, levels.get(f)), f) for f, m in maps.items()), key=lambda t: t[0])]
        # 0.51: floor openings – no floor in an open space (gallery); a stair hole is the way between the floors
        self.holes = floor_open_of([{"name": f, "level": levels.get(f), "map": m} for f, m in maps.items()])
        self.fidx = {f: i for i, f in enumerate(self.order)}
        cell = max(0.5, min(2.0, float(cell)))
        while True:
            self._build_cells(cell, max(0.0, min(40.0, float(garden))))
            if len(self.cf) <= MAX_CELLS or cell >= 4.0:
                break
            cell *= 1.4
        self.cell = cell
        self.offsets = offsets or {}
        self.gw: dict[str, tuple] = {}
        for src, g in scanners.items():
            m = maps.get(g.get("floor"))
            if m is None:
                continue
            hx, hy, hz = h3.to_house(m, g["x"], g["y"], levels.get(g["floor"]), GATEWAY_Z)
            inside = h3.room_of(m, g["x"], g["y"]) not in (None, *self._outside_names(m))
            self.gw[src] = (hx, hy, hz, self.fidx[g["floor"]], inside)
        self._rooms_lookup()
        self.walls: dict[str, list[int]] = {s: self._wall_counts(g) for s, g in self.gw.items()}  # 0.50: inner walls per cell
        self.exp: dict[str, list[float]] = {s: self._expected(g, src=s) for s, g in self.gw.items()}
        self._neighbours()
        # 0.37: a small per-look prior – generated garden cells and drawn outside areas must be earned by the signal
        self.out_ll = [(OUT_LL["garden"] if str(self.room[k]).startswith("garden_") else OUT_LL["outside"]) if self.out[k] else 0.0 for k in range(len(self.cf))]

    # --- cells --------------------------------------------------------------------------------
    @staticmethod
    def _outside_names(m: dict) -> set[str]:
        return {r["area"] for r in m.get("rooms", []) if r.get("outside")}

    def _build_cells(self, cell: float, garden: float) -> None:
        self.cf, self.cx, self.cy, self.hx, self.hy, self.hz, self.room, self.out, self.stair = [], [], [], [], [], [], [], [], []
        entry = min(self.order, key=lambda f: abs(h3.elevation(self.maps[f], self.levels.get(f)))) if self.order else None
        for f in self.order:
            m = self.maps[f]
            seen: set[tuple[int, int]] = set()
            inside = [(r["area"], q) for r in m.get("rooms", []) if not r.get("outside") for q in r.get("rects", [])]
            outside = [(r["area"], q) for r in m.get("rooms", []) if r.get("outside") for q in r.get("rects", [])]
            for area, q in inside + outside:
                for i in range(int(q[0] / cell), int(math.ceil((q[0] + q[2]) / cell))):
                    for j in range(int(q[1] / cell), int(math.ceil((q[1] + q[3]) / cell))):
                        x, y = (i + 0.5) * cell, (j + 0.5) * cell
                        if (i, j) in seen or not (q[0] <= x <= q[0] + q[2] and q[1] <= y <= q[1] + q[3]):
                            continue
                        seen.add((i, j))
                        if area not in self._outside_names(m) and in_floor_open([o for o in self.holes.get(f, []) if o["kind"] == "open"], x, y):
                            continue  # 0.51: an open space has no floor – nobody stands there
                        rn = h3.room_of(m, x, y) or area
                        self._add(f, x, y, rn, rn in self._outside_names(m))
            ib = h3._inside_box(m)
            if f == entry and garden > 0 and ib:
                gc = max(2.0, cell * 2)  # the garden around the house: coarser cells
                for i in range(int((ib[0] - garden) // gc), int((ib[2] + garden) // gc) + 1):
                    for j in range(int((ib[1] - garden) // gc), int((ib[3] + garden) // gc) + 1):
                        x, y = (i + 0.5) * gc, (j + 0.5) * gc
                        if h3.room_of(m, x, y) is not None or (int(x / cell), int(y / cell)) in seen:
                            continue
                        cx, cy = (ib[0] + ib[2]) / 2, (ib[1] + ib[3]) / 2
                        side = (
                            ("garden_left" if x < cx else "garden_right")
                            if abs(x - cx) / max(1.0, ib[2] - ib[0]) >= abs(y - cy) / max(1.0, ib[3] - ib[1])
                            else ("garden_top" if y < cy else "garden_bottom")
                        )
                        self._add(f, x, y, side, True)
        for k in range(len(self.cf)):
            m = self.maps[self.cf[k]]
            hole = not self.out[k] and in_floor_open([o for o in self.holes.get(self.cf[k], []) if o["kind"] == "stair"], self.cx[k], self.cy[k])
            self.stair.append(hole or any(q[0] <= self.cx[k] <= q[0] + q[2] and q[1] <= self.cy[k] <= q[1] + q[3] for q in h3.linked_stairs(m)))

    def _add(self, f: str, x: float, y: float, room: str, out: bool) -> None:
        m = self.maps[f]
        hx, hy, hz = h3.to_house(m, x, y, self.levels.get(f), DEVICE_Z)
        self.cf.append(f)
        self.cx.append(round(x, 2))
        self.cy.append(round(y, 2))
        self.hx.append(hx)
        self.hy.append(hy)
        self.hz.append(hz)
        self.room.append(room)
        self.out.append(out)

    def crossed(self, fa: int, fb: int) -> list[str]:
        """0.50: the floor pairs a line between floor index fa and fb goes through."""
        lo, hi = sorted((fa, fb))
        return [pair_key(self.order[i], self.order[i + 1]) for i in range(lo, hi)]

    def ceil_loss(self, fa: int, fb: int) -> float:
        return sum(self.pairs.get(p, self.loss["ceiling"]) for p in self.crossed(fa, fb))

    def _rooms_lookup(self) -> None:
        """0.50: inside room per cell square (house frame) for each floor – to count the walls a line crosses."""
        self._rl: dict[int, dict[tuple[int, int], str]] = {}
        self._open = {self.fidx[f]: open_pairs(self.maps[f]) for f in self.order}
        for k in range(len(self.cf)):
            if not self.out[k]:
                self._rl.setdefault(self.fidx[self.cf[k]], {})[(math.floor(self.hx[k] / self.cell), math.floor(self.hy[k] / self.cell))] = self.room[k]

    def _wall_counts(self, g: tuple) -> list[int]:
        """0.50: inner walls between the gateway and each inside cell, counted on the cell's floor (room changes along
        the line; rooms joined by an open wall do not count). Outside cells: 0 (the outer wall has its own value)."""
        gx, gy = g[0], g[1]
        out = []
        step = max(0.25, self.cell * 0.5)
        for k in range(len(self.cf)):
            if self.out[k]:
                out.append(0)
                continue
            fi = self.fidx[self.cf[k]]
            rl, op = self._rl.get(fi, {}), self._open.get(fi, set())
            n = max(1, int(math.hypot(self.hx[k] - gx, self.hy[k] - gy) / step))
            last, c = None, 0
            for i in range(n + 1):
                t = i / n
                r = rl.get((math.floor((gx + (self.hx[k] - gx) * t) / self.cell), math.floor((gy + (self.hy[k] - gy) * t) / self.cell)))
                if r is None:
                    continue
                if last is not None and r != last and tuple(sorted((last, r))) not in op:
                    c += 1
                last = r
            out.append(min(c, 8))
        return out

    def _expected(self, g: tuple, a: float = A0, n: float = N0, src: str | None = None) -> list[float]:
        gx, gy, gz, gf, gin = g
        wc = self.walls.get(src) if src is not None else None
        out = []
        for k in range(len(self.cf)):
            d = math.sqrt((self.hx[k] - gx) ** 2 + (self.hy[k] - gy) ** 2 + (self.hz[k] - gz) ** 2)
            e = a - 10 * n * math.log10(max(d, 0.5)) - self.ceil_loss(self.fidx[self.cf[k]], gf)
            if self.out[k] == gin:  # the line crosses the outer wall (one side inside, the other outside)
                e -= self.loss["wall"]
            if wc:
                e -= self.loss["inner"] * wc[k]
            out.append(e)
        return out

    def _neighbours(self) -> None:
        """Cells one walking step apart; inside ↔ outside only near a door; floors only on stairs."""
        r = max(2.0, 1.6 * self.cell)
        doors = {f: [h3.to_house(self.maps[f], mk["x"], mk["y"])[:2] for mk in self.maps[f].get("marks", []) if mk.get("kind") == "door"] for f in self.order}
        near_door = [not doors[self.cf[k]] or any(math.hypot(self.hx[k] - x, self.hy[k] - y) <= 2.0 for x, y in doors[self.cf[k]]) for k in range(len(self.cf))]
        buckets: dict[tuple, list[int]] = {}
        for k in range(len(self.cf)):
            buckets.setdefault((self.fidx[self.cf[k]], int(self.hx[k] // r), int(self.hy[k] // r)), []).append(k)
        self.nb: list[list[int]] = []
        linked = set()
        for k in range(len(self.cf)):
            fi, bx, by = self.fidx[self.cf[k]], int(self.hx[k] // r), int(self.hy[k] // r)
            lst = []
            for dfi in (-1, 0, 1):
                if dfi and not self.stair[k]:
                    continue
                for ddx in (-1, 0, 1):
                    for ddy in (-1, 0, 1):
                        for j in buckets.get((fi + dfi, bx + ddx, by + ddy), ()):
                            if math.hypot(self.hx[k] - self.hx[j], self.hy[k] - self.hy[j]) > (2.5 if dfi else r):
                                continue
                            if dfi and not self.stair[j]:
                                continue
                            if not dfi and self.out[k] != self.out[j] and not (near_door[k] or near_door[j]):
                                continue
                            if dfi:
                                linked.add(tuple(sorted((fi, fi + dfi))))
                            lst.append(j)
            self.nb.append(lst)
        # floors without stairs on the map: a small jump keeps them reachable
        self.jump = 0.03 if any((i, i + 1) not in linked for i in range(len(self.order) - 1)) else 0.004

    # --- one look -------------------------------------------------------------------------------
    def loglik(self, vec: dict[str, float], live: set[str], txoff: float = 0.0) -> tuple[list[float], list[str], list[str]]:
        """Log-likelihood per cell. Returns (values, heard gateways, not-heard gateways)."""
        ll = list(self.out_ll) if getattr(self, "out_ll", None) else [0.0] * len(self.cf)
        heard, missed = [], []
        for src, ex in self.exp.items():
            off = self.offsets.get(src, 0.0)
            r = vec.get(src)
            if r is not None and r > MIN_RSSI + 5:
                heard.append(src)
                obs = r - txoff - off
                for k in range(len(ll)):
                    ll[k] += _t_log(obs - ex[k])
            elif src in live:
                missed.append(src)
                for k in range(len(ll)):
                    ll[k] += _miss_log(ex[k] + off + txoff)
        return ll, heard, missed

    def predict(self, p: list[float], dt: float) -> list[float]:
        steps = max(1, min(3, math.ceil(SPEED * max(dt, 0.5) / max(2.0, 1.6 * self.cell))))
        n = len(p)
        for _ in range(steps):
            q = [0.0] * n
            for i, pi in enumerate(p):
                if pi < 1e-7:
                    continue
                nb = self.nb[i]
                share = pi / len(nb)
                for j in nb:
                    q[j] += share
            p = q
        u = self.jump / n
        return [(1 - self.jump) * v + u for v in p]

    def coverage(self, anchor: dict) -> list[float]:
        """Weight per cell that a motion sensor sees it (placed: its reach and cone; unplaced: its room, weaker)."""
        f = anchor.get("floor")
        m = self.maps.get(f)
        out = [0.0] * len(self.cf)
        if m is None:
            return out
        nb = h3.neighbours(m)
        for k in range(len(self.cf)):
            if self.cf[k] != f:
                continue
            if anchor.get("x") is not None:
                out[k] = h3.covers(m, anchor, self.cx[k], self.cy[k], nb)
            elif self.room[k] == anchor.get("room"):
                out[k] = 0.6
        return out

    # --- results ---------------------------------------------------------------------------------
    def vote(self, vec: dict[str, float]) -> dict[str, float]:
        """0.50: the floors of the 3 strongest gateways that hear the device (weights 3, 2, 1) – a second opinion."""
        out: dict[str, float] = {}
        top = sorted((s for s in vec if s in self.gw and vec[s] > MIN_RSSI + 5), key=lambda s: -vec[s])[:3]
        for w, s in zip((3.0, 2.0, 1.0), top, strict=False):
            f = self.order[self.gw[s][3]]
            out[f] = out.get(f, 0.0) + w
        tot = sum(out.values())
        return {f: v / tot for f, v in out.items()} if tot else {}

    def pick_floor(self, floors: dict[str, float], keep: str | None = None, vote: dict[str, float] | None = None) -> str:
        """0.50: floor first, room second. The probability per floor (plus a small gateway vote) picks the floor; the
        floor shown before stays unless another one leads clearly."""
        score = {f: (1 - FLOOR_VOTE) * v + FLOOR_VOTE * (vote or {}).get(f, 0.0) for f, v in floors.items()} if vote else dict(floors)
        top = max(score, key=score.get)
        if keep in score and keep != top and score[keep] >= score[top] - FLOOR_KEEP and floors.get(top, 0.0) < 0.7:
            return keep
        return top

    def summary(self, p: list[float], keep: str | None = None, vote: dict[str, float] | None = None) -> dict:
        floors: dict[str, float] = {}
        rooms: dict[str, float] = {}
        for k, v in enumerate(p):
            floors[self.cf[k]] = floors.get(self.cf[k], 0.0) + v
            rooms[self.room[k]] = rooms.get(self.room[k], 0.0) + v
        fb = self.pick_floor(floors, keep, vote)
        best = max((k for k in range(len(p)) if self.cf[k] == fb), key=p.__getitem__)  # the best cell on that floor
        # 0.50: rooms of the chosen floor – "unsure" when the two best are almost equal
        froom: dict[str, float] = {}
        for k, v in enumerate(p):
            if self.cf[k] == fb:
                froom[self.room[k]] = froom.get(self.room[k], 0.0) + v
        rk = sorted(froom.items(), key=lambda kv: -kv[1])
        unsure = len(rk) > 1 and rk[0][1] > 0 and rk[1][1] >= UNSURE * rk[0][1]
        mass = sum(v for k, v in enumerate(p) if self.cf[k] == fb) or 1.0
        rad = math.sqrt(sum(v * ((self.cx[k] - self.cx[best]) ** 2 + (self.cy[k] - self.cy[best]) ** 2) for k, v in enumerate(p) if self.cf[k] == fb) / mass)
        outm: dict[str, float] = {}
        for k, v in enumerate(p):
            if self.out[k]:
                outm[self.room[k]] = outm.get(self.room[k], 0.0) + v
        side = max(outm, key=outm.get) if outm and sum(outm.values()) > GARDEN_SURE else None  # garden: the side by its whole probability
        # 0.51 (why here?): the best (floor, room) places by their whole probability, and the best room per floor
        places: dict[tuple[str, str], float] = {}
        for k, v in enumerate(p):
            places[(self.cf[k], self.room[k])] = places.get((self.cf[k], self.room[k]), 0.0) + v
        ranked = sorted(places.items(), key=lambda kv: -kv[1])
        best_room: dict[str, str] = {}
        for (f, r), _v in ranked:
            best_room.setdefault(f, r)
        top = max(p)
        cloud: dict[str, list] = {}
        for k in sorted(range(len(p)), key=lambda i: -p[i])[:90]:
            if p[k] < top * 0.04:
                break
            cloud.setdefault(self.cf[k], []).append([self.cx[k], self.cy[k], round(p[k] / top, 2)])
        return {
            "floor": fb,
            "x": self.cx[best],
            "y": self.cy[best],
            "err": round(max(self.cell / 2, rad), 1),
            "method": "grid",
            "floor_p": {f: round(v, 2) for f, v in sorted(floors.items(), key=lambda kv: -kv[1]) if v >= 0.02},
            "rooms_p": {r: round(v, 2) for r, v in sorted(rooms.items(), key=lambda kv: -kv[1])[:4] if v >= 0.03},
            "zone": side or self.room[best],
            "outside": self.out[best] and sum(outm.values()) > GARDEN_SURE,
            "stairs": self.stair[best] and floors[fb] < 0.75,
            "floor_sure": floors[fb] >= 0.75,
            "unsure": unsure,
            "pair": [rk[0][0], rk[1][0]] if unsure else None,
            "cloud": cloud,
            "cell": round(self.cell, 2),
            "cands": [[f, r, round(v, 2)] for (f, r), v in ranked[:3] if v >= 0.03],
            "floor_room": best_room,
        }

    def oneshot(self, vec: dict[str, float], live: set[str] | None = None, txoff: float = 0.0) -> dict | None:
        if not self.cf or not self.exp:
            return None
        ll, _, _ = self.loglik(vec, set(self.gw) if live is None else live, txoff)
        mx = max(ll)
        p = [math.exp(v - mx) for v in ll]
        s = sum(p)
        return self.summary([v / s for v in p], vote=self.vote(vec))


def _assign(fit: list[list[float]]) -> dict[int, int]:
    """Most likely one-to-one pairs device → anchor (maximum sum of log fits; small sizes exactly, else greedy)."""
    nd, na = len(fit), len(fit[0]) if fit else 0
    if not nd or not na:
        return {}
    if min(nd, na) <= 6 and max(nd, na) <= 8:
        best, pick = -1e18, {}
        if nd <= na:
            for perm in itertools.permutations(range(na), nd):
                s = sum(math.log(max(fit[d][a], 1e-6)) for d, a in enumerate(perm))
                if s > best:
                    best, pick = s, {d: a for d, a in enumerate(perm)}
        else:
            for perm in itertools.permutations(range(nd), na):
                s = sum(math.log(max(fit[d][a], 1e-6)) for a, d in enumerate(perm))
                if s > best:
                    best, pick = s, {d: a for a, d in enumerate(perm)}
        return {d: a for d, a in pick.items() if fit[d][a] >= FIT_MIN}
    out, used = {}, set()
    for d, a in sorted(((d, a) for d in range(nd) for a in range(na)), key=lambda t: -fit[t[0]][t[1]]):
        if d not in out and a not in used and fit[d][a] >= FIT_MIN:
            out[d] = a
            used.add(a)
    return out


class Locator:
    """Filter state per device, anchors, transmit offsets – rebuilt when the maps or gateways change."""

    def __init__(self) -> None:
        self.grid: Grid | None = None
        self.sig = None
        self.state: dict[str, tuple[list[float], float]] = {}
        self.cov: dict[str, list[float]] = {}
        self.tx = TxLearner()
        self.anchor_samples: deque = deque(maxlen=200)
        self.wins: dict[str, list[int]] = {}  # gateway → [strongest count, located count]
        self.floor_of: dict[str, str] = {}  # 0.50: the floor shown last per device (floor first, room second)
        self.looks: dict[str, int] = {}

    def ensure(self, maps: dict[str, dict], levels: dict[str, int | None], scanners: dict[str, dict], settings: dict, offsets: dict[str, float]) -> Grid | None:
        sig = (
            repr(sorted((f, m.get("rooms"), m.get("stairs"), m.get("stair_info"), m.get("align"), m.get("elevation_m"), m.get("marks"), m.get("floor_open")) for f, m in maps.items())),
            repr(sorted(scanners.items())),
            settings.get("cell"),
            settings.get("garden"),
            repr(settings.get("loss")),
        )
        if sig != self.sig:
            self.sig, self.state, self.cov, self.floor_of, self.looks = sig, {}, {}, {}, {}
            self.grid = None
            if maps and scanners:
                self.grid = Grid(maps, levels, scanners, settings.get("cell", CELL_M), settings.get("garden", GARDEN_M), offsets, settings.get("loss"))
        if self.grid is not None:
            self.grid.offsets = offsets or {}
        return self.grid

    def step(self, items: list[dict], anchors: list[dict], now: float) -> dict[str, dict]:
        """items: {key, vec, live, txoff}. One filter step for each device, anchors assigned over all devices."""
        g = self.grid
        if g is None or not g.cf:
            return {}
        post, looks = {}, {}
        for it in items:
            prev = self.state.get(it["key"])
            prior = g.predict(prev[0], now - prev[1]) if prev else [1.0 / len(g.cf)] * len(g.cf)
            ll, heard, missed = g.loglik(it["vec"], it["live"], it.get("txoff", 0.0))
            mx = max(ll)
            p = [a * math.exp(b - mx) for a, b in zip(prior, ll, strict=True)]
            s = sum(p) or 1.0
            post[it["key"]] = [v / s for v in p]
            looks[it["key"]] = (heard, missed)
        keys = list(post)
        for a in anchors:
            if a["id"] not in self.cov:
                self.cov[a["id"]] = g.coverage(a)
        fit = [[sum(v * c for v, c in zip(post[k], self.cov[a["id"]], strict=True)) for a in anchors] for k in keys]
        pairs = _assign(fit)
        used: dict[str, dict] = {}
        for di, k in enumerate(keys):
            a_i = pairs.get(di)
            if a_i is None and anchors:
                ranked = sorted(range(len(anchors)), key=lambda j: -fit[di][j])
                top = ranked[0]
                second = fit[di][ranked[1]] if len(ranked) > 1 else 0.0
                if fit[di][top] >= FIT_MIN and fit[di][top] >= AMBIG * second:
                    a_i = top  # shared: a motion sensor sees any number of people – no device is pushed away
            if a_i is None:
                continue
            cov = self.cov[anchors[a_i]["id"]]
            p = [v * (1.0 + 3.0 * c) for v, c in zip(post[k], cov, strict=True)]
            s = sum(p) or 1.0
            post[k] = [v / s for v in p]
            used[k] = anchors[a_i]
        out = {}
        for it in items:
            k = it["key"]
            self.state[k] = (post[k], now)
            seen = self.looks.get(k, 0) + 1
            self.looks[k] = seen
            # the shown floor is kept only once the filter has settled (a wrong first guess must not stick)
            res = g.summary(post[k], keep=self.floor_of.get(k) if seen > 3 else None, vote=g.vote(it["vec"]))
            self.floor_of[k] = res["floor"]
            heard, missed = looks[k]
            best = g.cf.index(res["floor"]) if res["floor"] in g.cf else 0
            bi = next((i for i in range(len(g.cf)) if g.cf[i] == res["floor"] and g.cx[i] == res["x"] and g.cy[i] == res["y"]), best)
            res["why"] = {
                "heard": [{"id": s, "rssi": round(it["vec"][s]), "exp": round(g.exp[s][bi] + g.offsets.get(s, 0.0) + it.get("txoff", 0.0))} for s in sorted(heard, key=lambda s: -it["vec"][s])[:5]],
                "missed": missed[:5],
                "anchor": used[k].get("name") if k in used else None,
                "txoff": round(it.get("txoff", 0.0), 1),
                "vote": {f: round(v, 2) for f, v in g.vote(it["vec"]).items()},  # 0.51: the floors of the 3 strongest gateways
            }
            out[k] = res
            if heard:
                top_gw = max(heard, key=lambda s: it["vec"][s])
                w = self.wins.setdefault(top_gw, [0, 0, set()])
                w[0] += 1
                w[2].add(res["zone"])
                for s in heard:
                    self.wins.setdefault(s, [0, 0, set()])[1] += 1
        # a clear moment (one device, one anchor) is a weak calibration point
        if len(used) == 1 and len(anchors) == 1:
            k, a = next(iter(used.items()))
            di = keys.index(k)
            if fit[di][0] >= 0.6 and a.get("x") is not None:
                it = next(i for i in items if i["key"] == k)
                self.anchor_samples.append({"vec": dict(it["vec"]), "floor": a["floor"], "x": a["x"], "y": a["y"], "w": 0.3, "src": "anchor", "t": now})
        for k in [k for k, (_, t) in self.state.items() if now - t > 600]:
            del self.state[k]
            self.floor_of.pop(k, None)
            self.looks.pop(k, None)
        return out

    def dominant(self) -> list[dict]:
        """A gateway that is the strongest almost everywhere (e.g. a USB stick at the server) – with a damping proposal."""
        total = sum(w[0] for w in self.wins.values())
        out = []
        for s, w in self.wins.items():
            if total >= 50 and w[0] / total > 0.6 and len(w[2]) >= 3:
                out.append({"id": s, "share": round(w[0] / total, 2), "rooms": len(w[2]), "damp_db": -12})
        return out


class TxLearner:
    """Transmit strength per device (1 m reference) learned by itself: the strongest values per gateway over days
    (90th percentile) compared with the other devices at the same gateway. Slow and clamped to ±15 dB."""

    KEEP = 300

    def __init__(self) -> None:
        self.vals: dict[str, dict[str, deque]] = {}
        self.last: dict[str, float] = {}
        self.off: dict[str, float] = {}
        self.n: dict[str, int] = {}

    def feed(self, key: str, vec: dict[str, float], now: float) -> None:
        if now - self.last.get(key, 0.0) < 30:
            return
        self.last[key] = now
        per = self.vals.setdefault(key, {})
        for s, r in vec.items():
            if r > MIN_RSSI + 5:
                per.setdefault(s, deque(maxlen=self.KEEP)).append(r)
        self.n[key] = self.n.get(key, 0) + 1

    @staticmethod
    def _p90(v: deque) -> float:
        s = sorted(v)
        return s[min(len(s) - 1, int(0.9 * len(s)))]

    def learn(self, min_vals: int = 20) -> None:
        p90 = {k: {s: self._p90(v) for s, v in per.items() if len(v) >= min_vals} for k, per in self.vals.items()}
        for k, mine in p90.items():
            diffs = []
            for s, v in mine.items():
                others = [o[s] for kk, o in p90.items() if kk != k and s in o]
                if len(others) >= 2:
                    diffs.append(v - statistics.median(others))
            if diffs:
                new = max(-15.0, min(15.0, statistics.median(diffs)))
                old = self.off.get(k)
                self.off[k] = round(new if old is None else old + 0.3 * (new - old), 1)

    def get(self, key: str) -> float:
        return self.off.get(key, 0.0)


def evaluate(grid: Grid, samples: list[dict], scanners: dict[str, dict], classic) -> dict:  # noqa: ANN001
    """Leave-one-out over the calibration points: error in metres and floor hits, classic vs probability map."""
    res = {"classic": [], "grid": []}
    pts = [s for s in samples if s.get("floor") in grid.maps and s.get("vec")]
    for i, s in enumerate(pts):
        others = pts[:i] + pts[i + 1 :]
        for name, r in (("classic", classic(s["vec"], scanners, others)), ("grid", grid.oneshot(s["vec"]))):
            if r is None:
                continue
            hit = r["floor"] == s["floor"]
            res[name].append((hit, math.hypot(r["x"] - s["x"], r["y"] - s["y"]) if hit else None))
    out = {}
    for name, v in res.items():
        errs = [e for _, e in v if e is not None]
        out[name] = {"n": len(v), "floor_hit": round(sum(h for h, _ in v) / len(v), 2) if v else None, "error_m": round(statistics.median(errs), 2) if errs else None}
    return out


def fit_loss(grid: Grid, samples: list[dict]) -> dict | None:
    """0.37 (maintainer): learn the damping from the calibration points (and the weak points from motion sensors).
    0.50: one value per pair of neighbouring floors (a wooden ceiling and a concrete one differ), one value for a wall
    between two rooms (counted along the line) and one for the outer wall. Each heard gateway gives one residual
    against the free-space model; a common shift (the device's own transmit power) is taken out. Coordinate descent
    over 0–20 dB in 0.5 dB steps. A value is learned only from FIT_ROWS readings that cross it; the others keep
    their start value. "ceiling" is then the mean of the learned floor pairs (the value for pairs without data)."""
    rows = []
    for smp in samples:
        f = smp.get("floor")
        if f not in grid.fidx or not smp.get("vec"):
            continue
        cand = [k for k in range(len(grid.cf)) if grid.cf[k] == f]
        if not cand:
            continue
        k = min(cand, key=lambda i: (grid.cx[i] - smp["x"]) ** 2 + (grid.cy[i] - smp["y"]) ** 2)
        w = float(smp.get("w") or 1.0)
        for src, rssi in smp["vec"].items():
            g = grid.gw.get(src)
            if g is None or not isinstance(rssi, (int, float)):
                continue
            gx, gy, gz, gf, gin = g
            d = math.sqrt((grid.hx[k] - gx) ** 2 + (grid.hy[k] - gy) ** 2 + (grid.hz[k] - gz) ** 2)
            base = A0 - 10 * N0 * math.log10(max(d, 0.5)) + grid.offsets.get(src, 0.0)
            wc = (grid.walls.get(src) or [0] * len(grid.cf))[k]
            rows.append((float(rssi) - base, tuple(grid.crossed(grid.fidx[grid.cf[k]], gf)), 1 if grid.out[k] == gin else 0, wc, w))
    if len({(len(r[1]), r[2], min(r[3], 1)) for r in rows}) < 2 or sum(1 for s in samples if s.get("vec")) < FIT_POINTS:
        return None
    pair_n: dict[str, int] = {}
    for r in rows:
        for pk in r[1]:
            pair_n[pk] = pair_n.get(pk, 0) + 1
    n_wall, n_inner = sum(1 for r in rows if r[2]), sum(1 for r in rows if r[3])
    start = {"wall": grid.loss["wall"], "inner": grid.loss["inner"], **{pk: grid.pairs.get(pk, grid.loss["ceiling"]) for pk in pair_n}}

    def err(v: dict) -> float:
        res = [(r[0] + sum(v.get(pk, grid.loss["ceiling"]) for pk in r[1]) + v["wall"] * r[2] + v["inner"] * r[3], r[4]) for r in rows]
        mean = sum(x * w for x, w in res) / sum(w for _, w in res)
        return sum(w * (x - mean) ** 2 for x, w in res)

    free = [x for x in ("wall", "inner") if (n_wall if x == "wall" else n_inner) >= FIT_ROWS] + [pk for pk, c in pair_n.items() if c >= FIT_ROWS]
    cur = dict(start)
    steps = [x * 0.5 for x in range(int(LOSS_MAX * 2) + 1)]
    for _ in range(4):
        for key in free:
            cur[key] = min(steps, key=lambda v, key=key: err({**cur, key: v}))
    n = max(1, len(rows))
    out: dict = {"n": sum(1 for s in samples if s.get("vec")), "error_before": round(err(start) / n, 1), "error_after": round(err(cur) / n, 1)}
    if n_wall >= FIT_ROWS:
        out["wall"] = cur["wall"]
    if n_inner >= FIT_ROWS:
        out["inner"] = cur["inner"]
    pairs = {pk: cur[pk] for pk, c in pair_n.items() if c >= FIT_ROWS}
    if pairs:
        out["pairs"] = pairs
        out["ceiling"] = round(sum(pairs.values()) / len(pairs), 1)
    return out if any(k in out for k in ("ceiling", "wall", "inner")) else None


def better(ev: dict) -> bool:
    """Automatic: the probability map is used unless the calibration points show it is worse."""
    c, g = ev.get("classic") or {}, ev.get("grid") or {}
    if (g.get("n") or 0) < 5 or c.get("floor_hit") is None:
        return True
    if g["floor_hit"] < c["floor_hit"] - 0.02:
        return False
    return g.get("error_m") is None or c.get("error_m") is None or g["error_m"] <= c["error_m"] * 1.1 + 0.2


# --- minimap: where does a new gateway help most? ---------------------------------------------
def _sub(grid: Grid, n: int) -> list[int]:
    idx = list(range(len(grid.cf)))
    step = max(1, len(idx) // n)
    return idx[::step][:n]


def uncertainty(grid: Grid, cand_max: int = 24, eval_n: int = 110) -> dict:
    """Expected error per cell today and the top 3 places for one more gateway (simulated)."""
    if not grid.cf or not grid.exp:
        return {"cells": {}, "top": [], "now": None}
    ev = _sub(grid, eval_n)

    def lterm(ex: list[float], c: int, c2: int) -> float:
        e = ex[c]
        return _t_log(e - ex[c2]) if e > DETECT + 3 else _miss_log(ex[c2])

    base = [[sum(lterm(ex, c, c2) for ex in grid.exp.values()) for c2 in ev] for c in ev]

    wts = [1.0 if not grid.out[c] else 0.4 for c in ev]  # the house counts more than the garden

    def score(extra: list[float] | None) -> tuple[float, float, list[float]]:
        errs, hits = [], []
        for i, c in enumerate(ev):
            row = base[i] if extra is None else [base[i][j] + lterm(extra, c, c2) for j, c2 in enumerate(ev)]
            mx = max(row)
            p = [math.exp(v - mx) for v in row]
            s = sum(p)
            err = hit = 0.0
            for j, c2 in enumerate(ev):
                w = p[j] / s
                same = grid.cf[c2] == grid.cf[c]
                err += w * (math.hypot(grid.hx[c] - grid.hx[c2], grid.hy[c] - grid.hy[c2]) + (0 if same else 4.0))
                hit += w if same else 0.0
            errs.append(err)
            hits.append(hit)
        tw = sum(wts)
        return sum(e * w for e, w in zip(errs, wts, strict=True)) / tw, sum(h * w for h, w in zip(hits, wts, strict=True)) / tw, errs

    e0, h0, errs0 = score(None)
    placed = list(grid.gw.values())
    cands = []
    for k in _sub(grid, cand_max * 3):
        if any(math.hypot(grid.hx[k] - g[0], grid.hy[k] - g[1]) < (1.5 if grid.fidx[grid.cf[k]] == g[3] else 1.0) for g in placed):
            continue  # not on top of, above or below an existing gateway
        if grid.out[k] and not any(not grid.out[j] for j in grid.nb[k]):
            continue  # outside only at the house wall
        cands.append(k)
    cands = cands[:cand_max]
    ranked = []
    for k in cands:
        g = (grid.hx[k], grid.hy[k], grid.hz[k] - DEVICE_Z + GATEWAY_Z, grid.fidx[grid.cf[k]], not grid.out[k])
        e1, h1, _ = score(grid._expected(g))
        ranked.append(
            {
                "floor": grid.cf[k],
                "x": grid.cx[k],
                "y": grid.cy[k],
                "room": grid.room[k],
                "outside": grid.out[k],
                "gain_hit": round((h1 - h0) * 100),
                "gain_m": round(e0 - e1, 1),
                "score": (h1 - h0) * 10 + (e0 - e1),
            }
        )
    ranked.sort(key=lambda r: -r["score"])
    top = []
    for r in ranked:
        if all(math.hypot(r["x"] - t["x"], r["y"] - t["y"]) > 3 or r["floor"] != t["floor"] for t in top):
            top.append({k: v for k, v in r.items() if k != "score"})
        if len(top) == 3:
            break
    cells: dict[str, list] = {}
    for i, c in enumerate(ev):
        cells.setdefault(grid.cf[c], []).append([grid.cx[c], grid.cy[c], round(errs0[i], 1)])
    spacing = math.sqrt(len(grid.cf) / max(1, len(ev))) * grid.cell
    return {"cells": cells, "top": top, "now": {"error_m": round(e0, 1), "floor_hit": round(h0 * 100)}, "cell": round(grid.cell, 2), "spacing": round(spacing, 2)}
