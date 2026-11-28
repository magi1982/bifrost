"""0.21: better Bluetooth names and calmer locating (lessons from reading Bermuda)."""

import json
import math
import subprocess
import sys
from pathlib import Path

from bifrost_app import bluetooth as bt
from bifrost_app.blehub import BleHub
from bifrost_app.store import Store

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "bifrost" / "app" / "bifrost_app" / "data"
A, B, C = "AA:00:00:00:00:01", "AA:00:00:00:00:02", "AA:00:00:00:00:03"
FIX = "C1:22:33:44:55:66"  # random static (top bits 11) – a fixed address


def _adv(addr=FIX, src=A, rssi=-60, **kw):
    return {"address": addr, "source": src, "rssi": rssi, **kw}


# --- names -----------------------------------------------------------------------------------
def test_company_list_is_bundled_with_its_licence_and_gives_short_brands():
    d = json.loads((DATA / "ble_ids.json").read_text(encoding="utf-8"))
    assert len(d["companies"]) > 3000 and "BSD" in d["source"]
    assert "Nordic Semiconductor" in (DATA / "LICENSE.ble_ids.txt").read_text(encoding="utf-8")
    assert bt.company_name(0x02E5) == "Espressif"
    assert bt.company_name(0x0BA9) == "Shelly"
    assert bt.company_name(0x0087) == "Garmin"
    # a brand only in the list gives a guessed label instead of "Bluetooth"
    assert bt.classify({"manufacturer_data": {"1177": "aa"}})[0] == "Ruuvi"
    label, kind, guess = bt.classify({"manufacturer_data": {str(0x0171): "aa"}})
    assert label == "Amazon.com" and guess
    # a specific brand beats a chip maker
    assert bt.classify({"manufacturer_data": {"89": "00", str(0x0171): "aa"}})[0] == "Amazon.com"


def test_curated_company_ids_match_the_official_list():
    names = bt._ids()["companies"]
    for cid, (label, _kind) in bt.COMPANIES.items():
        if label in ("Windows PC", "JBL"):  # brand names of Microsoft and Harman
            continue
        assert label.split()[0].lower() in names[cid].lower() or bt.company_name(cid) == label, (hex(cid), label, names[cid])


def test_update_tool_builds_the_file_from_local_copies(tmp_path):
    (tmp_path / "company_ids.json").write_text(json.dumps([{"code": 76, "name": "Apple, Inc."}, {"code": 70000, "name": "Bad"}]))
    (tmp_path / "service_uuids.json").write_text(json.dumps([{"uuid": "FEAA", "name": "Eddystone"}, {"uuid": "nonsense", "name": "x"}]))
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import update_ble_ids as up
    finally:
        sys.path.pop(0)
    out = up.build(json.loads((tmp_path / "company_ids.json").read_text()), json.loads((tmp_path / "service_uuids.json").read_text()))
    assert out["companies"] == {"76": "Apple, Inc."} and out["services"] == {"feaa": "Eddystone"}
    assert subprocess.run([sys.executable, str(ROOT / "tools" / "update_ble_ids.py"), "--help-not-a-dir"], capture_output=True).returncode != 0


def test_longest_clean_name_wins():
    t = bt.Tracker()
    t.ingest([_adv(name="Mi Smart Band 8\x00\x01junk")], now=100)
    t.ingest([_adv(name="Mi Smart")], now=101)
    t.ingest([_adv(name="\n")], now=102)
    d = t.devices[FIX]
    assert d.name == "Mi Smart Band 8" and d.label.startswith("Mi Smart Band")


def test_ibeacon_is_decoded_and_two_addresses_make_one_row():
    md = {"76": "0215" + "f7826da64fa24e988024bc5b71e0893e" + "0001" + "0002" + "c5"}
    assert bt.ibeacon(md) == "f7826da6-4fa2-4e98-8024-bc5b71e0893e-1-2"
    assert bt.ibeacon({"76": "1005aa"}) is None
    hub = BleHub(Store(":memory:"))
    hub.tracker.ingest([_adv("D1:00:00:00:00:01", manufacturer_data=md)], now=1000)
    hub.tracker.ingest([_adv("D2:00:00:00:00:02", manufacturer_data=md)], now=1010)
    rows = hub.positions({}, [], {}, {}, now=1011)
    assert len(rows) == 1 and rows[0]["address"] == "D2:00:00:00:00:02" and rows[0]["beacon"] and rows[0]["label"] == "iBeacon"


def test_ha_name_wins():
    hub = BleHub(Store(":memory:"))
    n = hub.set_ha_names([{"name": "Tag", "name_by_user": "Key ring", "connections": [["bluetooth", FIX.lower()]]}, {"name": "x", "connections": [["zigbee", "1"]]}])
    assert n == 1
    hub.tracker.ingest([_adv(manufacturer_data={"89": "00"})], now=50)
    row = hub.positions({}, [], {}, {}, now=51)[0]
    assert row["label"] == "Key ring" and row["guess"] is False


# --- locating --------------------------------------------------------------------------------
def test_filter_takes_closer_fast_and_further_slowly():
    t = bt.Tracker()
    for i in range(10):
        t.ingest([_adv(rssi=-80)], now=i)
    for i in range(10, 13):
        t.ingest([_adv(rssi=-60)], now=i)
    up = t.devices[FIX].rssi[A]
    assert up > -66  # three readings after a 20 dB step closer: nearly there
    t2 = bt.Tracker()
    for i in range(10):
        t2.ingest([_adv(rssi=-60)], now=i)
    for i in range(10, 13):
        t2.ingest([_adv(rssi=-80)], now=i)
    down = t2.devices[FIX].rssi[A]
    assert -60 - down < 20 - (up + 80) + 1e-9  # moving away is followed more slowly than coming closer


def test_jump_gate_limits_an_impossible_move_away():
    t = bt.Tracker()
    for i in range(5):
        t.ingest([_adv(rssi=-50)], now=i)
    t.ingest([_adv(rssi=-95)], now=5)  # 1 s later "40 m away" – impossible
    raw = t.devices[FIX].win[A][-1][1]
    assert raw > -95 and bt.rssi_to_m(raw) <= bt.rssi_to_m(-50) + bt.MAX_SPEED * 1.0 + 1e-6


def test_gateway_offsets_find_a_loud_gateway():
    scanners = {"G1": {"floor": "F", "x": 0, "y": 0}, "G2": {"floor": "F", "x": 10, "y": 0}, "G3": {"floor": "F", "x": 5, "y": 8}}
    loud = {"G1": 0.0, "G2": 6.0, "G3": 0.0}
    samples = []
    for x, y in [(1, 1), (3, 2), (5, 4), (7, 2), (9, 1), (5, 6), (2, 6), (8, 6)]:
        vec = {g: round(-59 - 25 * math.log10(max(0.5, math.hypot(p["x"] - x, p["y"] - y))) + loud[g], 1) for g, p in scanners.items()}
        samples.append({"floor": "F", "x": x, "y": y, "vec": vec})
    off = bt.gateway_offsets(samples, scanners)
    assert abs((off["G2"] - off["G1"]) - 6) < 0.6 and abs(off["G1"] - off["G3"]) < 0.6
    assert bt.gateway_offsets(samples[:1], scanners) == {}


def test_stale_gateway_does_not_pick_the_floor():
    scanners = {"G1": {"floor": "Up", "x": 1, "y": 1}, "G2": {"floor": "Down", "x": 1, "y": 1}}
    vec = {"G1": -50.0, "G2": -70.0}
    assert bt.centroid(vec, scanners)["floor"] == "Up"
    assert bt.centroid(vec, scanners, fresh={"G2"})["floor"] == "Down"
    t = bt.Tracker()
    t.ingest([_adv(src=A), _adv(src=B)], now=0)
    t.ingest([_adv(src=B)], now=12)
    assert t.fresh(t.devices[FIX], now=13) == {B}


def test_room_changes_only_with_reason():
    k = bt.RoomKeeper()
    assert k.update("p", "Hall", 1.0, 0)[0] == "Hall"
    room, why = k.update("p", "Kitchen", 0.2, 2)  # one fix near the edge – stays
    assert room == "Hall"
    room, why = k.update("p", "Kitchen", 0.2, 4)  # second fix – changes
    assert room == "Kitchen" and why["why"] == "fixes" and why["fixes"] == 2
    room, why = k.update("p", "Bath", 0.8, 6)  # deep inside at once – changes
    assert room == "Bath" and why["why"] == "depth" and why["depth"] == 0.8
    assert bt.rect_depth([[0, 0, 4, 4]], 1, 2) == 1 and bt.rect_depth([[0, 0, 4, 4]], 5, 5) < 0


def test_rotating_test_is_right_for_static_addresses():
    assert not bt.is_rotating("C1:22:33:44:55:66")  # random static – Bermuda gets this one wrong
    assert bt.is_rotating("41:22:33:44:55:66") and bt.is_rotating("11:22:33:44:55:66")


def test_accuracy_circle_is_not_bigger_than_the_matching_points():
    samples = [{"floor": "F", "x": x, "y": y, "vec": {"G1": -50 - 3 * x, "G2": -50 - 3 * y}} for x in range(0, 6, 2) for y in range(0, 6, 2)]
    p = bt.knn({"G1": -56.0, "G2": -56.0}, samples)
    assert p["err"] <= 2.0 and p["err"] >= 0.5
    c = bt.centroid({"G1": -50.0, "G2": -60.0, "G3": -70.0}, {g: {"floor": "F", "x": i, "y": 0} for i, g in enumerate(("G1", "G2", "G3"))})
    assert c["err"] <= 1.5
