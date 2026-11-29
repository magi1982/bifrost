"""0.25.3: gateways at the same place (≤ 0.5 m, same floor) count as one place for locating."""

from pathlib import Path

from bifrost_app import bluetooth as bt
from bifrost_app.blehub import BleHub
from bifrost_app.store import Store

HTML = (Path(__file__).resolve().parent.parent / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")

# two gateways in one box (A1, A2), one gateway east (B), one gateway south (C) – example sources only
GW = {
    "A1": {"floor": "Ground", "x": 0.0, "y": 0.0},
    "A2": {"floor": "Ground", "x": 0.3, "y": 0.0},
    "B": {"floor": "Ground", "x": 10.0, "y": 0.0},
    "C": {"floor": "Ground", "x": 0.0, "y": 10.0},
    "UP": {"floor": "Upper", "x": 0.0, "y": 0.0},  # same x/y, other floor: not the same place
}


def test_groups_only_close_gateways_on_one_floor():
    g = bt.groups(GW)
    assert g["A1"] == g["A2"] == "A1"
    assert len({g["B"], g["C"], g["UP"], g["A1"]}) == 4
    far = {**GW, "A2": {"floor": "Ground", "x": 0.6, "y": 0.0}}
    assert bt.groups(far)["A2"] == "A2"


def test_one_value_per_place_and_a_silent_member():
    g = bt.groups(GW)
    assert bt.merge_places({"A1": -60.0, "A2": -70.0, "B": -80.0}, g) == {"A1": -65.0, "B": -80.0}
    assert bt.merge_places({"A2": -62.0}, g) == {"A1": -62.0}  # A1 hears nothing: A2 counts alone
    assert bt.merge_places({"X": -50.0}, g) == {"X": -50.0}  # a gateway not on the map stays alone


def test_centre_uses_three_places_not_two_gateways_of_one_box():
    vec = {"A1": -60.0, "A2": -61.0, "B": -70.0, "C": -70.0}
    old = bt.centroid(vec, GW)  # before 0.25.3: A1, A2 and B – the south gateway C was dropped
    new = bt.locate(vec, GW, [])
    assert old["y"] == 0.0  # C lost: no pull to the south
    assert new["y"] > 0.0 and new["x"] > 0.0  # three directions: the box, east and south
    assert new["err"] == 1.2  # three places


def test_fingerprint_merges_live_values_and_calibration_points_the_same_way():
    pts = [
        {"floor": "Ground", "x": 1.0, "y": 1.0, "vec": {"A1": -55.0, "A2": -57.0, "B": -80.0, "C": -80.0}},
        {"floor": "Ground", "x": 9.0, "y": 1.0, "vec": {"A1": -80.0, "A2": -82.0, "B": -55.0, "C": -85.0}},
        {"floor": "Ground", "x": 1.0, "y": 9.0, "vec": {"A1": -80.0, "A2": -80.0, "B": -85.0, "C": -55.0}},
    ]
    # only A2 hears the device near the box: before, the missing A1 counted as -100 and pulled the match away
    pos = bt.locate({"A2": -56.0, "B": -80.0, "C": -80.0}, GW, pts)
    assert pos["method"] == "fingerprint" and pos["x"] < 5 and pos["y"] < 5


def test_gateway_list_names_the_partner():
    hub = BleHub(Store(":memory:"))
    hub.tracker.apply_bridge({"scanners": [{"source": s, "name": f"Shelly {s}"} for s in ("A1", "A2", "B")]}, now=1.0)
    v = hub.view([], {s: GW[s] for s in ("A1", "A2", "B")}, now=2.0)
    same = {g["source"]: g["same"] for g in v["scanners"]}
    assert same == {"A1": ["Shelly A2"], "A2": ["Shelly A1"], "B": []}


def test_map_shows_how_many_gateways_share_a_place():
    assert 'class="hmgwn"' in HTML and "gw_same:" in HTML and 'hmDevIcon(d,v,E&&E.sel&&E.sel.t==="d"&&E.sel.id===v.id,m)' in HTML
