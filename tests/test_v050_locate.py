"""0.50 P4 – locating: damping per ceiling and wall (21), night anchor (22), floor first (23), uncertainty ring (24),
phone as iBeacon (25). Example data only: a synthetic 3-floor house with a wooden and a concrete ceiling."""

import json
import math
import random
import re
from datetime import UTC, datetime
from pathlib import Path

import pytest

from bifrost_app import cardfeed
from bifrost_app import gridloc as gl
from bifrost_app import house3d as h3
from bifrost_app import nightanchor as na
from bifrost_app.blehub import BleHub

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
CARD = (ROOT / "custom_components" / "bifrost_bridge" / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")
WEB = (ROOT / "bifrost" / "app" / "bifrost_app" / "web.py").read_text(encoding="utf-8")


def _floor(rooms):
    return {"w": 12, "h": 11, "rooms": [{"area": a, "rects": [r]} for a, r in rooms], "stairs": [[10, 5, 2, 2]], "marks": [{"kind": "door", "x": 6, "y": 11}], "align": {"turn": 0, "dx": 0, "dy": 0}}


MAPS = {
    "Base": _floor([("Cellar", [0, 0, 6, 5]), ("Tech", [6, 0, 6, 5]), ("Hall B", [0, 5, 12, 2]), ("Store", [0, 7, 6, 4]), ("Gym", [6, 7, 6, 4])]),
    "Ground": _floor([("Living", [0, 0, 6, 5]), ("Kitchen", [6, 0, 6, 5]), ("Hall", [0, 5, 12, 2]), ("Bath 1", [0, 7, 5, 4]), ("Office", [5, 7, 7, 4])]),
    "Upper": _floor([("Bed", [0, 0, 6, 5]), ("Kids", [6, 0, 6, 5]), ("Landing", [0, 5, 12, 2]), ("Bath 2", [0, 7, 6, 4]), ("Guest", [6, 7, 6, 4])]),
}
LEVELS = {"Base": -1, "Ground": 0, "Upper": 1}
GW = {
    "g1": {"floor": "Ground", "x": 2, "y": 2},
    "g2": {"floor": "Ground", "x": 10, "y": 9},
    "g3": {"floor": "Upper", "x": 9, "y": 2},
    "g4": {"floor": "Upper", "x": 2, "y": 9},
    "g5": {"floor": "Base", "x": 9, "y": 3},
}
ORDER = ["Base", "Ground", "Upper"]
TRUE_CEIL = {("Base", "Ground"): 10.0, ("Ground", "Upper"): 1.5}  # concrete below, wood above
TRUE_INNER = 4.0


def _walls(m, x0, y0, x1, y1):
    n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 0.25))
    last, c = None, 0
    for i in range(n + 1):
        r = h3.room_of(m, x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n)
        if r is None:
            continue
        if last is not None and r != last:
            c += 1
        last = r
    return c


def _rssi(f, x, y, src, noise, rnd):
    g = GW[src]
    hx, hy, hz = h3.to_house(MAPS[f], x, y, LEVELS[f], gl.DEVICE_Z)
    gx, gy, gz = h3.to_house(MAPS[g["floor"]], g["x"], g["y"], LEVELS[g["floor"]], gl.GATEWAY_Z)
    e = gl.A0 - 10 * gl.N0 * math.log10(max(math.dist((hx, hy, hz), (gx, gy, gz)), 0.5))
    a, b = sorted((ORDER.index(f), ORDER.index(g["floor"])))
    e -= sum(TRUE_CEIL[(ORDER[i], ORDER[i + 1])] for i in range(a, b))
    e -= TRUE_INNER * _walls(MAPS[f], g["x"], g["y"], x, y)
    return e + rnd.gauss(0, noise)


def _vec(f, x, y, rnd, noise=4.0):
    return {s: r for s in GW if (r := _rssi(f, x, y, s, noise, rnd)) > gl.DETECT}


def _points(rnd, n):
    return [(rnd.choice(ORDER), rnd.uniform(0.3, 11.7), rnd.uniform(0.3, 10.7)) for _ in range(n)]


def _calibration(n=24, seed=11):
    rnd = random.Random(seed)
    return [{"floor": f, "x": x, "y": y, "vec": _vec(f, x, y, rnd, 2.0)} for f, x, y in _points(rnd, n)]


def _hits(grid, n=90, seed=7):
    rnd = random.Random(seed)
    fh = rh = 0
    for f, x, y in _points(rnd, n):
        r = grid.oneshot(_vec(f, x, y, rnd))
        fh += r["floor"] == f
        rh += r["floor"] == f and h3.room_of(MAPS[f], r["x"], r["y"]) == h3.room_of(MAPS[f], x, y)
    return fh / n, rh / n


# --- 21 · damping per ceiling (floor pair) and per wall ------------------------------------------------
def test_each_floor_pair_has_its_own_ceiling():
    g = gl.Grid(MAPS, LEVELS, GW, loss={"ceiling": 4.0, "pairs": {"Base|Ground": 12.0, "Ground|Upper": 2.0}})
    b, gr, u = g.fidx["Base"], g.fidx["Ground"], g.fidx["Upper"]
    assert g.crossed(b, u) == ["Base|Ground", "Ground|Upper"] and g.crossed(u, b) == g.crossed(b, u)
    assert g.ceil_loss(gr, u) == 2.0 and g.ceil_loss(b, gr) == 12.0 and g.ceil_loss(b, u) == 14.0 and g.ceil_loss(gr, gr) == 0
    # bad values are limited, long keys are dropped
    g2 = gl.Grid(MAPS, LEVELS, GW, loss={"pairs": {"Base|Ground": 99, "Ground|Upper": -4, "x" * 200: 3}})
    assert g2.pairs == {"Base|Ground": gl.LOSS_MAX, "Ground|Upper": 0.0}


def test_inner_walls_are_counted_and_open_walls_are_not():
    g = gl.Grid(MAPS, LEVELS, GW)
    k_same = min((k for k in range(len(g.cf)) if g.cf[k] == "Ground" and g.room[k] == "Living"), key=lambda k: math.hypot(g.cx[k] - 3, g.cy[k] - 3))
    k_far = min((k for k in range(len(g.cf)) if g.cf[k] == "Ground" and g.room[k] == "Office"), key=lambda k: math.hypot(g.cx[k] - 9, g.cy[k] - 9))
    assert g.walls["g1"][k_same] == 0 and g.walls["g1"][k_far] >= 2
    # every cell counts (cell centres at .5 m must not share a lookup square): Tech → Hall B → Gym = 2 walls
    k_gym = min((k for k in range(len(g.cf)) if g.cf[k] == "Base"), key=lambda k: math.hypot(g.cx[k] - 9, g.cy[k] - 9))
    assert g.room[k_gym] == "Gym" and g.walls["g5"][k_gym] == 2
    m_open = {**MAPS, "Ground": {**MAPS["Ground"], "open": [[0, 5, 6, 5]]}}  # the wall between Living and Hall is open
    k_hall = min((k for k in range(len(g.cf)) if g.cf[k] == "Ground" and g.room[k] == "Hall"), key=lambda k: math.hypot(g.cx[k] - 2, g.cy[k] - 6))
    assert g.walls["g1"][k_hall] == 1
    assert gl.Grid(m_open, LEVELS, GW).walls["g1"][k_hall] == 0


def test_damping_is_learned_per_ceiling_wood_and_concrete():
    res = gl.fit_loss(gl.Grid(MAPS, LEVELS, GW), _calibration())
    assert res and res["error_after"] < res["error_before"]
    p = res["pairs"]
    assert abs(p["Ground|Upper"] - 1.5) <= 2.0  # wood: little damping
    assert abs(p["Base|Ground"] - 10.0) <= 2.5  # concrete: much damping
    assert p["Base|Ground"] - p["Ground|Upper"] >= 5
    assert abs(res["inner"] - TRUE_INNER) <= 2.0
    assert res["ceiling"] == pytest.approx(sum(p.values()) / len(p), abs=0.1)


def test_learning_makes_locating_better_on_the_synthetic_house():
    """Numbers of the P4 measurement (example house): floor and room hits rise once the damping is learned."""
    g0 = gl.Grid(MAPS, LEVELS, GW)
    f0, r0 = _hits(g0)
    g1 = gl.Grid(MAPS, LEVELS, GW, loss=gl.fit_loss(g0, _calibration()))
    f1, r1 = _hits(g1)
    assert f1 >= 0.72 and r1 >= 0.55
    assert f1 > f0 and r1 > r0


# --- 23 · floor first, then room -----------------------------------------------------------------------
def test_pick_floor_keeps_the_floor_unless_another_one_leads_clearly():
    g = gl.Grid(MAPS, LEVELS, GW)
    assert g.pick_floor({"Ground": 0.45, "Upper": 0.55}, keep="Ground") == "Ground"
    assert g.pick_floor({"Ground": 0.2, "Upper": 0.8}, keep="Ground") == "Upper"
    assert g.pick_floor({"Ground": 0.45, "Upper": 0.55}) == "Upper"
    # the gateway vote moves a close call
    assert g.pick_floor({"Ground": 0.52, "Upper": 0.48}, vote={"Upper": 1.0}) == "Upper"


def test_vote_uses_the_three_strongest_gateways():
    g = gl.Grid(MAPS, LEVELS, GW)
    v = g.vote({"g1": -60, "g2": -65, "g3": -70, "g4": -90, "zz": -40})
    assert v == pytest.approx({"Ground": 5 / 6, "Upper": 1 / 6})
    assert g.vote({}) == {}


def test_a_phone_that_lies_still_jumps_between_floors_less_often():
    grid = gl.Grid(MAPS, LEVELS, GW, loss=gl.fit_loss(gl.Grid(MAPS, LEVELS, GW), _calibration()))

    def jumps(sticky: bool) -> int:
        rnd = random.Random(3)
        loc = gl.Locator()
        loc.grid = grid
        if not sticky:
            orig = grid.pick_floor
            grid.pick_floor = lambda f, k=None, v=None: orig(f, None, None)
        n = 0
        try:
            for i, (f, x, y) in enumerate(_points(rnd, 20)):
                prev = None
                for s in range(16):
                    res = loc.step([{"key": f"d{i}", "vec": _vec(f, x, y, rnd), "live": set(grid.gw)}], [], 1000.0 + 2 * s)[f"d{i}"]
                    n += s >= 5 and prev is not None and res["floor"] != prev
                    prev = res["floor"]
        finally:
            grid.__dict__.pop("pick_floor", None)
        return n

    assert jumps(True) <= jumps(False)


# --- 24 · uncertainty ring and "?" --------------------------------------------------------------------
def test_summary_says_unsure_when_two_rooms_are_almost_equal():
    g = gl.Grid(MAPS, LEVELS, GW)
    p = [0.0] * len(g.cf)
    a = [k for k in range(len(g.cf)) if g.cf[k] == "Ground" and g.room[k] == "Living"]
    b = [k for k in range(len(g.cf)) if g.cf[k] == "Ground" and g.room[k] == "Kitchen"]
    for k in a:
        p[k] = 0.5 / len(a)
    for k in b:
        p[k] = 0.45 / len(b)
    p[a[0]] += 0.05
    res = g.summary(p)
    assert res["unsure"] is True and set(res["pair"]) == {"Living", "Kitchen"} and res["err"] > 1
    sure = [0.0] * len(g.cf)
    sure[a[0]] = 1.0
    assert g.summary(sure)["unsure"] is False


def test_card_feed_carries_the_error_radius_and_the_question_mark():
    rows = [{"person": "Alex", "pos": {"floor": "Ground", "x": 2.0, "y": 3.0, "err": 23.0, "unsure": True}, "icon": "android", "room": "Living"}]
    out = cardfeed.live_payload([{"name": "Alex", "place": "room"}], rows, {}, datetime(2026, 12, 1, tzinfo=UTC))
    p = out["people"][0]
    assert p["err"] == 8.0 and p["unsure"] is True
    rows[0]["pos"] = {"floor": "Ground", "x": 2.0, "y": 3.0, "err": 0.1}
    p = cardfeed.live_payload([{"name": "Alex"}], rows, {}, datetime(2026, 12, 1, tzinfo=UTC))["people"][0]
    assert p["err"] == 0.3 and "unsure" not in p


def test_ring_is_drawn_in_the_card_and_in_the_app():
    assert "function uRing(w, at, c)" in CARD and "uRing(w, at, c) + ps" in CARD and "c.peoplec" in CARD[CARD.index("function uRing") :][:900]
    assert "err: Number.isFinite(p.err) ? clamp(p.err, 0.3, 8) : null, unsure: p.unsure === true" in CARD
    assert 'class="hmerr\'+(fam?" fam":"")' in HTML and ".hmerr.fam{fill:var(--people)" in HTML and ".hmerr{fill:var(--radio)" in HTML
    assert "hmuq" in HTML


# --- 22 · night anchor ----------------------------------------------------------------------------------
def _night(watch, key, day, rnd, still=True, n=150, room=("Upper", "Bed")):
    base = {"g3": -70.0, "g4": -75.0, "g1": -82.0}
    t0 = 1_000_000.0 + day * 86400
    for i in range(n):
        hour = (23 + i // 60) % 24
        if not still:
            base = {s: v + rnd.uniform(-9, 9) for s, v in base.items()}
        vec = {s: v + rnd.gauss(0, 1.0) for s, v in base.items()}
        watch.feed(key, "Alex", vec, room[0], room[1], hour, day, t0 + i * 61)


def _centre(floor, room):
    return (3.0, 2.5) if room == "Bed" else None


def test_night_anchor_proposes_then_gives_points_after_yes():
    w = na.NightWatch()
    rnd = random.Random(1)
    _night(w, "device_tracker.phone_a", 1, rnd)
    assert w.morning(_centre) == []  # no point before the "Yes"
    prop = w.view()["proposals"]
    assert len(prop) == 1 and prop[0]["room"] == "Bed" and prop[0]["name"] == "Alex" and prop[0]["x"] == 3.0
    assert w.answer("device_tracker.phone_a", True) and w.view()["proposals"] == []
    _night(w, "device_tracker.phone_a", 2, rnd)
    pts = w.morning(_centre)
    assert len(pts) == 1 and pts[0]["src"] == "night" and pts[0]["w"] == na.NIGHT_W and pts[0]["floor"] == "Upper"
    assert set(pts[0]["vec"]) == {"g1", "g3", "g4"} and w.view()["spots"][0]["nights"] == 1
    # saved and loaded again
    w2 = na.NightWatch(json.loads(json.dumps(w.saved())))
    assert w2.spots == w.spots and w2.nights == w.nights


def test_night_anchor_ignores_a_moving_phone_short_nights_and_day_time():
    w = na.NightWatch()
    rnd = random.Random(2)
    _night(w, "device_tracker.phone_b", 1, rnd, still=False)
    _night(w, "device_tracker.phone_c", 1, rnd, n=30)
    w.feed("device_tracker.phone_d", "Kim", {"g1": -60}, "Ground", "Living", 14, 1, 5.0)
    assert w.morning(_centre) == [] and w.view()["proposals"] == []
    assert not na.in_night(6) and na.in_night(23) and na.in_night(0)


def test_night_anchor_no_is_remembered():
    w = na.NightWatch()
    rnd = random.Random(4)
    _night(w, "device_tracker.phone_a", 1, rnd)
    w.morning(_centre)
    assert w.answer("device_tracker.phone_a", False)
    _night(w, "device_tracker.phone_a", 2, rnd)
    w.morning(_centre)
    assert w.view()["proposals"] == [] and not w.answer("device_tracker.phone_a", True)


class _Store:
    def __init__(self):
        self.v = {}

    def get_value(self, k):
        return self.v.get(k)

    def set_value(self, k, v):
        self.v[k] = v


def test_night_answer_endpoint_validates():
    hub = BleHub(_Store())
    for bad in (None, [], {"key": "a b", "answer": "yes"}, {"key": "x", "answer": "maybe"}, {"key": "<script>", "answer": "yes"}):
        with pytest.raises(ValueError):
            hub.night_answer(bad)
    with pytest.raises(ValueError, match="no such"):
        hub.night_answer({"key": "device_tracker.phone_a", "answer": "yes"})
    hub.night.proposals["device_tracker.phone_a"] = {"key": "device_tracker.phone_a", "name": "Alex", "floor": "Upper", "room": "Bed", "x": 3.0, "y": 2.5, "nights": 1}
    view = hub.night_answer({"key": "device_tracker.phone_a", "answer": "yes"})
    assert view["spots"][0]["room"] == "Bed" and "ble_night" in hub.store.v
    assert hub.night_answer({"key": "device_tracker.phone_a", "answer": "forget"})["spots"] == []
    assert '"/api/bluetooth/night": lambda svc, b: svc.ble_night(b)' in WEB


# --- 25 · phone as iBeacon (Companion app BLE Transmitter) ----------------------------------------------
UUID = "6d3a1f00-1234-4abc-9def-0123456789ab"


def test_companion_ble_transmitter_is_found():
    states = {
        "sensor.pixel_ble_transmitter": {"state": "Transmitting", "attributes": {"id": UUID.upper(), "Major": "100", "Minor": 7, "Measured power": -61, "friendly_name": "Pixel BLE Transmitter"}},
        "sensor.tab_ble_transmitter": {"state": "Stopped", "attributes": {"id": UUID, "major": 1, "minor": 2}},
        "sensor.bad_ble_transmitter": {"state": "Transmitting", "attributes": {"id": "not-a-uuid", "major": 1, "minor": 2}},
        "sensor.big_ble_transmitter": {"state": "Transmitting", "attributes": {"id": UUID, "major": 70000, "minor": 2}},
        "sensor.pixel_battery": {"state": "80", "attributes": {}},
    }
    b = na.companion_beacons(states)
    assert set(b) == {f"beacon:{UUID}-100-7", f"beacon:{UUID}-1-2"}
    p = b[f"beacon:{UUID}-100-7"]
    assert p == {"entity_id": "sensor.pixel_ble_transmitter", "name": "Pixel", "tracker": "device_tracker.pixel", "on": True, "measured": -61.0}
    assert b[f"beacon:{UUID}-1-2"]["on"] is False
    # the key has the same form as an iBeacon from the radio (bluetooth.ibeacon)
    from bifrost_app import bluetooth as bt

    md = {bt.APPLE: "0215" + UUID.replace("-", "") + "0064" + "0007" + "c3"}
    assert f"beacon:{bt.ibeacon(md)}" in b


def test_companion_beacon_uses_measured_power_until_learned():
    hub = BleHub(_Store())
    key = f"beacon:{UUID}-100-7"
    hub.beacons = {key: {"entity_id": "sensor.pixel_ble_transmitter", "name": "Pixel", "tracker": "device_tracker.pixel", "on": True, "measured": -65.0}}
    assert hub._txoff(key) == pytest.approx(-65.0 - gl.A0)
    hub.loc.tx.off[key] = 2.0
    assert hub._txoff(key) == 2.0
    assert hub._txoff("beacon:other") == hub.loc.tx.get("beacon:other")


def test_ble_transmitter_sensors_are_read_in_the_stream():
    src = (ROOT / "bifrost" / "app" / "bifrost_app" / "svc_traffic.py").read_text(encoding="utf-8")
    assert 'k.endswith("_ble_transmitter")' in src


# --- UI texts: German and English, same keys ------------------------------------------------------------
def test_lf50_texts_in_both_languages():
    blocks = re.findall(r"Object\.assign\(TX\.(de|en),\{(lf50_.*?)\}\);\n", HTML)
    keys = {lang: set(re.findall(r"(lf50_\w+):", body)) for lang, body in blocks}
    assert keys["de"] == keys["en"] and len(keys["de"]) >= 30
    used = set(re.findall(r't\("(lf50_\w+)"\)|fmtK\("(lf50_\w+)"', HTML[HTML.index("function lf50Card") :]))
    used = {a or b for a, b in used}
    assert used <= keys["de"]
    assert 'part==="fine"?lf48Card()+lf50Card()' in HTML
