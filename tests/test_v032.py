"""0.32: one 3D house, locating as a probability map (inside and garden), gateway minimap, showers (example data only)."""

import math
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from bifrost_app import bluetooth as bt
from bifrost_app import gridloc as gl
from bifrost_app import house3d as h3
from bifrost_app import housemap
from bifrost_app.hotwater import HotWater

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
CARD_JS = (ROOT / "custom_components" / "bifrost_bridge" / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")

GROUND = {
    "w": 14,
    "h": 12,
    "rooms": [
        {"area": "Living", "rects": [[0, 0, 6, 5]]},
        {"area": "Kitchen", "rects": [[6, 0, 6, 5]]},
        {"area": "Hall", "rects": [[0, 5, 12, 2]]},
        {"area": "Bath 1", "rects": [[0, 7, 5, 4]]},
        {"area": "Office", "rects": [[5, 7, 7, 4]]},
    ],
    "stairs": [[10, 5, 2, 2]],
    "marks": [
        {"kind": "door", "x": 6, "y": 11},
        {"kind": "door", "x": 6, "y": 5},
        {"kind": "door", "x": 3, "y": 7},
        {"kind": "door", "x": 8, "y": 7},
        {"kind": "door", "x": 3, "y": 5},
        {"kind": "door", "x": 9, "y": 5},
    ],
    "align": {"turn": 0, "dx": 0, "dy": 0},
}
UPPER = {
    "w": 14,
    "h": 12,
    "rooms": [{"area": "Bed", "rects": [[0, 0, 6, 5]]}, {"area": "Kids", "rects": [[6, 0, 6, 5]]}, {"area": "Landing", "rects": [[0, 5, 12, 2]]}, {"area": "Bath 2", "rects": [[0, 7, 12, 4]]}],
    "stairs": [[10, 5, 2, 2]],
    "marks": [],
    "align": {"turn": 0, "dx": 0, "dy": 0},
}
MAPS = {"Ground": GROUND, "Upper": UPPER}
LEVELS = {"Ground": 0, "Upper": 1}
GW = {"gw_a": {"floor": "Ground", "x": 4, "y": 3}, "gw_b": {"floor": "Ground", "x": 8, "y": 8}, "gw_c": {"floor": "Upper", "x": 5, "y": 6}, "gw_d": {"floor": "Ground", "x": 9, "y": 3}}
T0 = datetime(2026, 12, 2, 7, 0, tzinfo=UTC)


@pytest.fixture(scope="module")
def grid():
    return gl.Grid(MAPS, LEVELS, GW)


def cell_at(g, floor, x, y):
    return min(range(len(g.cf)), key=lambda i: (g.cf[i] != floor) * 999 + math.hypot(g.cx[i] - x, g.cy[i] - y))


def sim(g, rnd, floor, x, y, noise=4.0, txoff=0.0):
    k = cell_at(g, floor, x, y)
    v = {}
    for s, ex in g.exp.items():
        r = ex[k] + txoff + rnd.gauss(0, noise)
        if r > gl.DETECT:
            v[s] = r
    return v


def track(g, rnd, floor, x, y, steps=15, anchors=None, txoff=0.0):
    loc = gl.Locator()
    loc.grid = g
    r = None
    for i in range(steps):
        r = loc.step([{"key": "d", "vec": sim(g, rnd, floor, x, y, txoff=txoff), "live": set(g.gw)}], anchors or [], 1000.0 + 2 * i)["d"]
    return r, loc


# --- A · house frame -----------------------------------------------------------------------------
@pytest.mark.parametrize("turn", [0, 90, 180, 270])
def test_to_house_and_back(turn):
    m = {**UPPER, "align": {"turn": turn, "dx": 1.5, "dy": -2.0}}
    maps = {"Ground": GROUND, "Upper": m}
    for x, y in ((0.5, 0.5), (11.0, 3.0), (6.0, 10.0)):
        hx, hy, hz = h3.to_house(m, x, y, 1)
        assert hz == pytest.approx(2.8)
        f, bx, by = h3.to_floor(maps, LEVELS, hx, hy, hz + 1.0)
        assert f == "Upper" and bx == pytest.approx(x) and by == pytest.approx(y)
    assert h3.to_floor(maps, LEVELS, 3.0, 3.0, 0.5)[0] == "Ground"


def test_heights_are_validated_and_kept():
    floors = {"Upper": ["Bed", "Kids", "Landing", "Bath 2"]}
    _, m = housemap.validate_map({"floor": "Upper", **UPPER, "elevation_m": 3.1, "height_m": 2.6}, floors)
    assert m["elevation_m"] == 3.1 and m["height_m"] == 2.6 and h3.elevation(m, 1) == 3.1 and h3.height(m) == 2.6
    assert housemap.clean(m, floors["Upper"])["elevation_m"] == 3.1
    assert h3.elevation({}, 2) == pytest.approx(5.6) and h3.height({}) == 2.5
    with pytest.raises(ValueError, match="height"):
        housemap.validate_map({"floor": "Upper", **UPPER, "height_m": 12}, floors)


def test_align_suggestion_puts_the_stairs_on_the_stairs():
    # 0.35: stairs decide only when the owner marked them "connects to the floor below"
    turned = {**UPPER, "stairs": [[5, 2, 2, 2]], "stair_info": [{"link": True}], "align": {"turn": 0, "dx": 0, "dy": 0}}
    maps = {"Ground": GROUND, "Upper": turned}
    assert h3.stairs_offset(maps, LEVELS, "Upper") > 1
    sug = h3.suggest_align(maps, LEVELS, "Upper")
    assert sug["by"] == "stairs" and sug["dev_m"] < 0.05 and sug["below"] == "Ground"
    fixed = {**turned, "align": {k: sug[k] for k in ("turn", "dx", "dy")}}
    assert h3.stairs_offset({"Ground": GROUND, "Upper": fixed}, LEVELS, "Upper") < 0.05
    assert h3.suggest_align({"Ground": GROUND}, {"Ground": 0}, "Ground") is None  # nothing below


def test_motion_coverage_is_validated_and_cut_at_walls():
    floors = {"Ground": [r["area"] for r in GROUND["rooms"]]}
    dev = {"id": "binary_sensor.motion_kitchen", "kind": "sensor", "x": 6.2, "y": 2.5, "mount": "wall", "dir": 0, "angle": 90, "range": 8}
    _, m = housemap.validate_map({"floor": "Ground", **GROUND, "devices": [dev]}, floors)
    d = m["devices"][0]
    assert d["mount"] == "wall" and d["dir"] == 0 and d["angle"] == 90 and d["range"] == 8
    assert h3.covers(m, d, 10, 2.5) == 1.0  # in front of it, same room
    assert h3.covers(m, d, 2, 2.5) == 0.0  # behind it (and another room)
    assert h3.covers(m, d, 10, 5.5) == 0.5  # through the door into the hall
    with pytest.raises(ValueError, match="mount"):
        housemap.validate_map({"floor": "Ground", **GROUND, "devices": [{**dev, "kind": "scanner", "id": "ble:AA:BB:CC:DD:EE:FF"}]}, floors)


# --- B + C · probability map ------------------------------------------------------------------------
def test_outside_the_gateway_hull_lands_in_the_right_room(grid):
    rnd = random.Random(7)
    for floor, x, y, room in (("Ground", 0.5, 0.5, "Living"), ("Ground", 11.5, 10.5, "Office"), ("Upper", 11.5, 0.5, "Kids")):
        ok = sum(track(grid, rnd, floor, x, y)[0]["zone"] == room for _ in range(10))
        assert ok >= 9, (room, ok)
    c = bt.centroid(sim(grid, rnd, "Ground", 0.5, 0.5), GW)
    assert h3.room_of(GROUND, c["x"], c["y"]) != "Living" or c["x"] > 2  # the old centre is pulled inside


def test_garden_on_the_right_side_and_never_inside(grid):
    rnd = random.Random(11)
    hits = outside = n = 0
    for x, y, side in ((7, 22, "garden_bottom"), (-6, 5, "garden_left"), (20, 3, "garden_right"), (6, -6, "garden_top")):
        for _ in range(10):
            r, _ = track(grid, rnd, "Ground", x, y)
            n += 1
            hits += r["zone"] == side
            outside += r["outside"]
    assert outside == n and hits / n >= 0.9, (hits, n)


def test_floor_hits_and_not_worse_than_classic(grid):
    rnd = random.Random(3)
    pts = [("Ground", x + 0.5, y + 0.5) for x in range(0, 12, 3) for y in range(0, 11, 3)] + [("Upper", x + 0.5, y + 0.5) for x in range(0, 12, 3) for y in range(0, 11, 3)]
    samples = [{"floor": f, "x": x, "y": y, "vec": sim(grid, rnd, f, x, y, noise=2)} for f, x, y in pts]
    ev = gl.evaluate(grid, samples, GW, lambda v, sc, o: bt.locate(v, sc, o))
    assert ev["grid"]["floor_hit"] >= 0.9 and gl.better(ev)
    assert ev["grid"]["floor_hit"] >= ev["classic"]["floor_hit"]


def anchor(name, floor, x, y, **kw):
    return {"id": f"{floor}|{name}", "name": name, "floor": floor, "x": x, "y": y, "mount": "ceiling", "range": 3.0, **kw}


def run_many(grid, devices, anchors, steps=12, seed=5):
    rnd = random.Random(seed)
    loc = gl.Locator()
    loc.grid = grid
    out = None
    for i in range(steps):
        items = [{"key": k, "vec": sim(grid, rnd, f, x, y), "live": set(grid.gw)} for k, (f, x, y) in devices.items()]
        out = loc.step(items, anchors, 1000.0 + 2 * i)
    return out, loc


def test_two_phones_two_rooms_two_motion_sensors(grid):
    out, _ = run_many(grid, {"a": ("Ground", 2, 2), "b": ("Ground", 9, 9)}, [anchor("motion living", "Ground", 3, 2.5), anchor("motion office", "Ground", 9, 9)])
    assert out["a"]["why"]["anchor"] == "motion living" and out["b"]["why"]["anchor"] == "motion office"
    assert out["a"]["zone"] == "Living" and out["b"]["zone"] == "Office"


def test_three_phones_in_one_room_all_get_the_hint(grid):
    out, _ = run_many(grid, {"a": ("Ground", 8, 2), "b": ("Ground", 9, 2.5), "c": ("Ground", 10, 1.5)}, [anchor("motion kitchen", "Ground", 9, 2.5, range=4.0)])
    assert all(out[k]["why"]["anchor"] == "motion kitchen" for k in "abc")


def test_a_child_without_a_phone_does_not_pull_the_phone(grid):
    out, _ = run_many(grid, {"a": ("Ground", 9, 9)}, [anchor("motion living", "Ground", 3, 2.5)])
    assert out["a"]["why"]["anchor"] is None and out["a"]["zone"] == "Office"


def test_a_wall_sensor_on_half_the_kitchen_does_not_pull_the_other_half(grid):
    half = anchor("motion kitchen", "Ground", 11.9, 2.5, mount="wall", dir=180, angle=100, range=3.0)  # looks into the east half only
    out, loc = run_many(grid, {"a": ("Ground", 7, 2.5)}, [half])
    cov = loc.cov[half["id"]]
    p = loc.state["a"][0]
    assert sum(v for v, c in zip(p, cov, strict=True) if c > 0) < 0.5
    assert out["a"]["x"] < 9.5


def test_transmit_offset_is_learned_without_an_assistant(grid):
    rnd = random.Random(2)
    tx = gl.TxLearner()
    spots = [("Ground", x + 0.5, y + 0.5) for x in range(0, 12, 2) for y in range(0, 11, 2)]
    t = 0.0
    for _day in range(4):
        for _ in range(60):
            for key, off in (("loud", 8.0), ("p1", 0.0), ("p2", 0.0), ("p3", 0.0)):
                f, x, y = rnd.choice(spots)
                tx.feed(key, sim(grid, rnd, f, x, y, txoff=off), t)
            t += 60
        tx.learn()
    assert abs(tx.get("loud") - 8.0) <= 3.0 and abs(tx.get("p1")) <= 3.0


def test_minimap_proposes_the_poorly_covered_side():
    maps = {"Ground": {**GROUND, "marks": GROUND["marks"]}}
    g = gl.Grid(maps, {"Ground": 0}, {"gw_a": {"floor": "Ground", "x": 1, "y": 1}, "gw_b": {"floor": "Ground", "x": 3, "y": 4}}, garden=0)
    res = gl.uncertainty(g)
    assert res["top"] and res["top"][0]["x"] > 6  # far from both gateways (left top corner)
    assert res["now"]["error_m"] > 0 and "Ground" in res["cells"]


def test_dominant_gateway_is_found():
    loc = gl.Locator()
    loc.wins = {"usb": [80, 100, {"Living", "Office", "Bath 1"}], "gw_b": [20, 90, {"Office"}]}
    assert loc.dominant()[0]["id"] == "usb"


# --- F · hot water and showers ------------------------------------------------------------------------
def feed(hw, outs, rets=None, start=T0):
    ev = []
    for i, v in enumerate(outs):
        ts = start + timedelta(minutes=i)
        if rets:
            hw.feed_return(ts, rets[i])
        ev += hw.feed_out(ts, v)
    return ev


def test_shower_from_hot_water_and_humidity():
    hw = HotWater()
    feed(hw, [38, 38, 38, 44, 48, 49, 49, 49, 49, 49, 49, 47, 45, 42])
    ev = hw.feed_humidity("Bath 1", T0 + timedelta(minutes=4), 55) + hw.feed_humidity("Bath 1", T0 + timedelta(minutes=9), 68)
    ev += hw.tick(T0 + timedelta(minutes=15))
    assert ev and ev[0]["kind"] == "shower" and ev[0]["bath"] == "Bath 1" and ev[0]["minutes"] >= 4


def test_hot_water_without_humidity_is_weaker():
    hw = HotWater()
    feed(hw, [38, 38, 38, 44, 48, 49, 49, 49, 49, 47, 45])
    ev = hw.tick(T0 + timedelta(minutes=40))
    assert ev and ev[0]["kind"] == "hot_water"


def test_circulation_and_disinfection_are_no_draw():
    hw = HotWater()
    for day in range(4):  # a circulation pulse every morning: outlet and return rise together
        start = T0 + timedelta(days=day)
        assert feed(hw, [38, 38, 38, 44, 47, 47, 46, 44, 41], [30, 30, 30, 34, 37, 37, 36, 34, 32], start) == []
        assert hw.tick(start + timedelta(minutes=40)) == []
    assert hw.timer_slots()
    hw2 = HotWater()
    feed(hw2, [45, 45, 45, 52, 62, 65, 65, 65, 65, 64, 60, 55])  # thermal disinfection
    assert hw2.tick(T0 + timedelta(minutes=40)) == []


def test_service_hot_water_settings_and_a_shower_means_home(tmp_path):
    from demo import build

    from bifrost_app.engine import AWAY, HOME, Decision

    svc = build(str(tmp_path / "h.db"))
    with pytest.raises(ValueError):
        svc.set_hotwater({"out": "sensor.does_not_exist"})
    temps = [x["id"] for x in svc.hotwater_view()["temperature_sensors"]]
    assert len(temps) >= 2
    v = svc.set_hotwater({"out": temps[0], "return": temps[1], "min_minutes": 5})
    assert v["config"]["out"] == temps[0] and v["config"]["min_minutes"] == 5
    svc.hw.events.append({"kind": "shower", "at": T0, "minutes": 6, "bath": "Bath 1"})
    d = svc._hw_tick(Decision(AWAY, 80, ["Nobody"], 100), T0 + timedelta(minutes=5))
    assert d.state == HOME and d.reasons[0].startswith("Shower in Bath 1")


def test_service_uses_the_probability_map_and_offers_minimap_and_align(tmp_path):
    from demo import build, demo_bluetooth

    svc = build(str(tmp_path / "b.db"))
    demo_bluetooth(svc)
    rows = svc.ble.positions(svc._maps(), list(svc.scanners), svc._states, svc._person_of(), levels=svc._levels())
    grid_rows = [r for r in rows if r["pos"] and r["pos"].get("method") == "grid"]
    assert grid_rows and grid_rows[0]["pos"]["cloud"] and grid_rows[0]["pos"]["why"]["heard"][0]["name"]
    view = svc.bluetooth_view()["locating"]
    assert view["used"] == "grid" and view["cells"] > 50
    mini = svc.bluetooth_minimap()
    assert mini["top"] and mini["now"]
    m = svc._maps()["Ground floor"]
    res = svc.align_suggest({"floor": "Ground floor", **m})
    assert res["floor"] == "Ground floor"
    with pytest.raises(ValueError):
        svc.set_bluetooth({"method": "magic"})
    assert svc.set_bluetooth({"method": "classic", "build": "solid", "cell": 1.5})["settings"]["method"] == "classic"


# --- UI and card -----------------------------------------------------------------------------------
def test_ui_parts_and_texts():
    for part in (
        "function house3dSvg",
        "function locCard",
        "function miniMap",
        "function hwCard",
        "function peCoverSvg",
        "function peBelowSvg",
        "function hmOtherHints",
        'id="peAlignSug"',
        "api/map/align_suggest",
        "api/bluetooth/minimap",
        "api/hotwater",
        ".hmcloud circle",
    ):
        assert part in HTML, part
    for key in ("h3_title", "loc_title", "loc_m_grid", "loc_mini", "loc_top", "hw_title", "hw_ev_shower", "pe_mount", "pe_see", "pe_align_sug", "pe_elev", "ll_why", "loc_garden_left"):
        assert HTML.count(key + ":") == 2, key


def test_card_jacuzzi_is_a_box():
    assert 'u.kind === "jacuzzi" && pr.iso' in CARD_JS and 'const CARD_VERSION = "0.46.0"' in CARD_JS


# --- old outages from before 0.28.1, rebuilt from the stored events --------------------------------
def test_old_outages_are_rebuilt_and_only_the_shaky_sensor_keeps_its_hint(tmp_path):
    from demo import build

    from bifrost_app import blocks
    from bifrost_app import outages as ou

    svc = build(str(tmp_path / "o.db"))
    zha = sorted(e for e, m in svc.brain.meta.items() if (m or {}).get("integration") == "zha")
    group, shaky = zha[:6], zha[6]
    now = datetime.now(UTC)
    start = now - timedelta(days=5)
    for i in range(34):  # 34 restarts of the source within 5 days (before outages were stored)
        t = start + timedelta(hours=3.5 * i)
        for j, eid in enumerate(group):
            svc.store.add_event(t + timedelta(seconds=j), eid, eid, "", "", "unavailable", kind="gap")
            svc.store.add_event(t + timedelta(minutes=4, seconds=j), eid, eid, "", "", "off", kind="off")
    for i in range(40):  # one shaky sensor on its own
        t = start + timedelta(hours=2.9 * i, minutes=17)
        svc.store.add_event(t, shaky, shaky, "", "", "unavailable", kind="gap")
        svc.store.add_event(t + timedelta(minutes=2), shaky, shaky, "", "", "off", kind="off")
    events = list(reversed(svc.store.events_since(start - timedelta(hours=1), limit=10000)))
    days = (now - start).total_seconds() / 86400

    def gaps(outs):
        return {d["entity_id"] for d in blocks.sensor_doctor(events, svc.brain.meta, days, {}, outs) if d["problem"] == "gaps"}

    assert set(group) <= gaps([])  # before: every sensor of the source looks broken
    assert svc._reconstruct_outages(now) == 34
    stored = svc.store.get_obj("model", "outages")
    assert all(o["reconstructed"] and o["source"] == "zha" and o["entities"] >= 5 for o in stored)
    assert gaps(stored) == {shaky}  # after: only the shaky sensor keeps its hint
    assert svc._reconstruct_outages(now) == 0  # never twice
    view = svc.outages_view()
    assert view["reconstructed"] == 34 and view["summary"][0]["rec"] >= 1
    assert ou.reconstruct([], {}, []) == []


def test_reconstructed_outages_are_shown():
    assert "o.reconstructed" in HTML and HTML.count("ou_rec:") == 2 and HTML.count("ou_row_rec:") == 2


# --- 0.32.1: the owner's answers -------------------------------------------------------------------
def test_home_status_says_unclear_and_is_translated(tmp_path):
    import json as _json

    from demo import build

    from bifrost_app.engine import UNKNOWN, Decision

    svc = build(str(tmp_path / "u.db"))
    svc.publish(Decision(UNKNOWN, 20, ["Not sure"], 100))
    assert svc.out.entities["sensor.bifrost_home_status"]["state"] == "unclear"
    ent = (ROOT / "custom_components" / "bifrost_bridge" / "entity.py").read_text(encoding="utf-8")
    assert 'TRANSLATED = {"sensor.bifrost_home_status": "home_status"}' in ent
    for lang, word in (("de", "Unklar"), ("en", "Unclear")):
        tr = _json.loads((ROOT / "custom_components" / "bifrost_bridge" / "translations" / f"{lang}.json").read_text(encoding="utf-8"))
        assert tr["entity"]["sensor"]["home_status"]["state"]["unclear"] == word


def test_unused_code_and_option_are_gone():
    from bifrost_app import guard, store

    assert not hasattr(store.Store, "get_trust") and not hasattr(guard.GuardState, "suspicion_active")
    web = (ROOT / "bifrost" / "app" / "bifrost_app" / "web.py").read_text(encoding="utf-8")
    assert "/api/map/reset" not in web and "/api/correct/candidates" not in web
    assert "function viewDev" not in HTML and "use_learning" not in (ROOT / "bifrost" / "config.yaml").read_text(encoding="utf-8")
