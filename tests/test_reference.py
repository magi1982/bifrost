"""0.25.4: fixed Bluetooth devices as a reference – room fingerprints, living calibration points, checks, live list."""

from pathlib import Path

from bifrost_app import reference as ref
from bifrost_app.blehub import BleHub
from bifrost_app.store import Store

HTML = (Path(__file__).resolve().parent.parent / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
DAY = 24 * 3600
T0 = 1_800_000_000.0  # example time


def fill(r, addr, vec, start, hours, step=60):
    t = start
    while t < start + hours * 3600:
        r.feed(addr, vec, t)
        t += step
    return t


def test_hourly_medians_and_status():
    r = ref.References()
    end = fill(r, "AA:BB:CC:DD:EE:01", {"G1": -60.0, "G2": -70.0}, T0, 3)
    assert len(r.hist["AA:BB:CC:DD:EE:01"]) == 2  # two closed hours, the third still open
    assert r.vec("AA:BB:CC:DD:EE:01", end) == {"G1": -60.0, "G2": -70.0}
    assert r.status("AA:BB:CC:DD:EE:01", end) == "young"  # under a day
    assert r.status("AA:BB:CC:DD:EE:01", T0 + DAY + 1) == "ok"
    assert r.status("AA:BB:CC:DD:EE:01", T0 + DAY, fixed=False) == "rotating"
    r.set_use("AA:BB:CC:DD:EE:01", False)
    assert r.status("AA:BB:CC:DD:EE:01", T0 + DAY + 1) == "off"
    one = ref.References()
    fill(one, "AA:BB:CC:DD:EE:09", {"G1": -60.0}, T0, 2)
    assert one.status("AA:BB:CC:DD:EE:09", T0 + DAY + 1) == "few_gateways"


def test_feeds_at_most_once_a_minute():
    r = ref.References()
    for i in range(10):
        r.feed("A", {"G1": -60.0 - i}, T0 + i)  # ten readings in ten seconds
    assert r.cur["A"]["acc"]["G1"] == [-60.0]


def test_room_fingerprint_and_outlier():
    r = ref.References()
    good = {"G1": -55.0, "G2": -75.0}
    for a in ("A1", "A2"):
        fill(r, a, good, T0, 26)
    fill(r, "A3", {"G1": -85.0, "G2": -50.0}, T0, 26)  # a metal fridge, or a wrong HA area
    now = T0 + 26 * 3600
    prints, outliers = r.rooms({"A1": "Kitchen", "A2": "Kitchen", "A3": "Kitchen"}, {"A1", "A2", "A3"}, now)
    assert prints == {"Kitchen": good} and set(outliers) == {"A3"} and outliers["A3"]["room"] == "Kitchen"
    assert ref.References.nearest_room({"G1": -57.0, "G2": -73.0}, {**prints, "Living": {"G1": -80.0, "G2": -55.0}}) == "Kitchen"


def test_living_point_at_the_placed_spot():
    r = ref.References()
    end = fill(r, "AA:BB:CC:DD:EE:02", {"G1": -62.0, "G2": -71.0}, T0, 8)
    pts = r.living_points({"AA:BB:CC:DD:EE:02": {"floor": "Ground", "x": 3.0, "y": 4.0}}, end)
    assert pts == [{"floor": "Ground", "x": 3.0, "y": 4.0, "vec": {"G1": -62.0, "G2": -71.0}, "auto": True, "addr": "AA:BB:CC:DD:EE:02"}]


def test_placed_device_that_looks_moved():
    r = ref.References()
    t = T0
    for _ in range(200):
        assert not r.placed_error("A", 0.8, t)
        t += 60
    moved = False
    for _ in range(70):
        moved = r.placed_error("A", 5.0, t) or moved
        t += 60
    assert moved


def test_room_mismatch_only_after_ten_minutes():
    r = ref.References()
    assert not r.room_mismatch("A", "Living", "Kitchen", T0)
    assert not r.room_mismatch("A", "Living", "Kitchen", T0 + 300)
    assert r.room_mismatch("A", "Living", "Kitchen", T0 + 601)
    assert not r.room_mismatch("A", "Kitchen", "Kitchen", T0 + 700)  # back in its room: reset


def test_drift_of_a_gateway():
    r = ref.References()
    fill(r, "A1", {"G1": -60.0, "G2": -70.0}, T0, 6 * 24)
    end = fill(r, "A1", {"G1": -60.0, "G2": -50.0}, T0 + 6 * 24 * 3600, 24)  # G2 moved: 20 dB stronger today
    prints, _ = r.rooms({"A1": "Kitchen"}, {"A1"}, end)
    d = r.drift(prints, {"A1": "Kitchen"}, {"A1"}, end)
    assert [x["gateway"] for x in d] == ["G2"] and d[0]["db"] > 8


def test_room_centre_and_pseudo_points():
    rooms = [{"area": "Kitchen", "rects": [[0, 0, 4, 2], [0, 2, 1, 1]]}]
    assert ref.room_centre(rooms, "Kitchen") == (2.0, 1.0)
    assert ref.References.pseudo_points({"Kitchen": {"G1": -60.0}}, {"Ground": {"rooms": rooms}}) == [{"floor": "Ground", "x": 2.0, "y": 1.0, "vec": {"G1": -60.0}}]


def test_ha_area_is_stored_with_the_name_and_saved():
    hub = BleHub(Store(":memory:"))
    hub.set_ha_names(
        [{"name": "TV", "area_id": "liv", "connections": [["bluetooth", "aa:bb:cc:dd:ee:01"]]}, {"name": "", "area_id": "kit", "connections": [["mac", "aa:bb:cc:dd:ee:02"]]}],
        {"liv": "Living", "kit": "Kitchen"},
    )
    assert hub.ha_names == {"AA:BB:CC:DD:EE:01": "TV"} and hub.ha_areas == {"AA:BB:CC:DD:EE:01": "Living", "AA:BB:CC:DD:EE:02": "Kitchen"}
    hub.set_reference({"address": "aa:bb:cc:dd:ee:01", "on": False})
    assert BleHub(hub.store).refs.off == {"AA:BB:CC:DD:EE:01"}  # stored


def test_fixed_ha_device_shows_in_its_ha_room_with_the_measured_room_as_a_check():
    hub = BleHub(Store(":memory:"))
    maps = {
        "Ground": {
            "rooms": [{"area": "Kitchen", "rects": [[0, 0, 4, 4]]}, {"area": "Living", "rects": [[4, 0, 4, 4]]}],
            "devices": [{"id": "ble:AA:BB:CC:DD:EE:03", "kind": "ble", "x": 1.0, "y": 1.0}],
        }
    }
    hub.ha_areas = {"AA:BB:CC:DD:EE:01": "Kitchen"}

    class D:
        def __init__(self, a, rotating=False):
            self.address, self.rotating = a, rotating

    rc = hub.references(maps, T0)
    row = hub._reference_row(D("AA:BB:CC:DD:EE:01"), {"floor": "Ground", "x": 6.0, "y": 2.0, "err": 1.5}, "Living", maps, rc, T0)
    shown, room = row.pop("shown")
    assert room == "Kitchen" and (shown["x"], shown["y"], shown["method"]) == (2.0, 2.0, "ha_room")
    assert row["room_src"] == "ha" and row["measured_room"] == "Living" and row["mismatch"] is False  # not yet 10 min
    placed = hub._reference_row(D("AA:BB:CC:DD:EE:03"), {"floor": "Ground", "x": 2.0, "y": 1.0, "err": 1.5}, "Kitchen", maps, rc, T0)
    assert placed["room_src"] == "placed" and placed["placed_err"] == 1.0 and placed.pop("shown")[0]["method"] == "placed"
    moving = hub._reference_row(D("5A:11:22:33:44:55", rotating=True), {"floor": "Ground", "x": 6.0, "y": 2.0}, "Living", maps, rc, T0)
    assert moving["room_src"] == "measured" and "room_print" in moving and moving["ref"]["state"] == "rotating"


def test_check_values_per_floor():
    rows = [
        {"pos": {"floor": "Ground"}, "room_src": "ha", "measured_room": "Kitchen", "ha_area": "Kitchen"},
        {"pos": {"floor": "Ground"}, "room_src": "ha", "measured_room": "Living", "ha_area": "Kitchen"},
        {"pos": {"floor": "Ground"}, "room_src": "placed", "placed_err": 1.2},
        {"pos": {"floor": "Ground"}, "room_src": "placed", "placed_err": 2.0},
        {"pos": None},
    ]
    assert BleHub(Store(":memory:")).check(rows) == {"Ground": {"right": 1, "total": 2, "placed": 2, "placed_err": 2.0}}


def test_live_list_in_the_ui():
    for needle in ("function liveList(d,FL)", 'if(mode==="live")h+=liveList(d,FL);', "data-llref", "api/bluetooth/reference", 'data-llf="', "hmpulse", "ll_check:", "q_ble_moved:"):
        assert needle in HTML
    assert "kommen mit der nächsten Etappe" not in HTML
