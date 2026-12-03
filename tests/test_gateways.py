"""0.25.2: one gateway entry per real receiver, with the HA device name and area; renames reach Bifrost."""

import importlib
import sys
import threading
import types
from pathlib import Path

from bifrost_app import housemap as hm
from bifrost_app.blehub import BleHub, mac_match, match_source
from bifrost_app.bluetooth import Tracker
from bifrost_app.store import Store

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
_pkg = types.ModuleType("bbridge")
_pkg.__path__ = [str(ROOT / "custom_components" / "bifrost_bridge")]
sys.modules.setdefault("bbridge", _pkg)
diff = importlib.import_module("bbridge.diff")
source = importlib.import_module("bbridge.source")


def test_pro_3em_with_three_phases_is_one_gateway():
    devs = [{"id": "pro3em", "name": "Pro 3EM", "manufacturer": "Shelly", "model": "Shelly Pro 3EM", "connections": [["mac", "aa:bb:cc:00:01:00"]]}]
    devs += [{"id": f"phase{i}", "name": f"Pro 3EM phase {i}", "manufacturer": "Shelly", "via_device_id": "pro3em", "connections": [["mac", "aa:bb:cc:00:01:00"]]} for i in "abc"]
    devs.append({"id": "nomac", "name": "Shelly without MAC", "manufacturer": "Shelly"})
    assert [c["id"] for c in hm.scanner_candidates(devs, {}, {})] == ["dev:pro3em"]


def test_mac_rule_is_plus_zero_to_two():
    macs = ["aa:bb:cc:00:00:01"]
    assert [mac_match(f"AA:BB:CC:00:00:0{i}", macs) for i in range(1, 6)] == [True, True, True, False, False]


def test_device_id_wins_over_the_mac():
    cands = [{"id": "dev:a", "name": "A", "macs": ["aa:bb:cc:00:00:01"]}, {"id": "dev:b", "name": "B", "macs": ["aa:bb:cc:00:00:50"]}]
    assert match_source("AA:BB:CC:00:00:03", cands)["id"] == "dev:a"
    assert match_source("AA:BB:CC:00:00:03", cands, {"AA:BB:CC:00:00:03": "b"})["id"] == "dev:b"
    # two candidates within reach: +2 wins, then +0, then +1 (neighbouring MACs of two devices)
    near = [{"id": "dev:plus1", "name": "Plus one", "macs": ["aa:bb:cc:00:00:02"]}, {"id": "dev:plus2", "name": "Plus two", "macs": ["aa:bb:cc:00:00:01"]}]
    assert match_source("AA:BB:CC:00:00:03", near)["id"] == "dev:plus2"
    zero = [{"id": "dev:plus1", "name": "Plus one", "macs": ["aa:bb:cc:00:00:02"]}, {"id": "dev:same", "name": "Same", "macs": ["aa:bb:cc:00:00:03"]}]
    assert match_source("AA:BB:CC:00:00:03", zero)["id"] == "dev:same"


def test_shelly_and_its_bluetooth_source_are_one_gateway_with_the_ha_name(tmp_path):
    from demo import BLE_SOURCES, build, demo_bluetooth

    svc = build(str(tmp_path / "g.db"))
    demo_bluetooth(svc)
    svc.ble.tracker.apply_bridge({"scanners": [{"source": "AA:BB:CC:99:99:99", "name": "ESP32 unknown"}]}, now=1.0)
    p = svc._placeable(svc.snap.entities)
    ids = [x["id"] for x in p["scanners"]]
    assert f"ble:{BLE_SOURCES['hall']}" not in ids  # matched (MAC +2) – only the HA device is offered
    hall = next(x for x in p["scanners"] if x["id"] == "dev:shellyhall01")
    assert hall["alias"] == [f"ble:{BLE_SOURCES['hall']}"]
    unknown = next(x for x in p["scanners"] if x["id"] == "ble:AA:BB:CC:99:99:99")
    assert unknown["name"] == "ESP32 unknown"  # no HA device: the name the receiver reports
    gws = {g["source"]: g for g in svc.bluetooth_view()["scanners"]}
    assert gws[BLE_SOURCES["hall"]]["name"] == "Shelly Plus 1 Hall" and gws[BLE_SOURCES["hall"]]["ha"]
    assert (gws[BLE_SOURCES["living"]]["name"], gws[BLE_SOURCES["living"]]["area"]) == ("Shelly Plus 2PM Living", "Living")
    assert gws["AA:BB:CC:99:99:99"]["name"] == "ESP32 unknown" and not gws["AA:BB:CC:99:99:99"]["ha"]


def test_gateway_placed_under_its_ble_id_counts_as_placed():
    assert "function onHere(x)" in HTML and "x.alias" in HTML
    assert "!onHere(x)&&!onOther(x)" in HTML


def test_placed_ble_gateway_keeps_its_place_and_shows_the_ha_name(tmp_path):
    hub = BleHub(Store(":memory:"))
    hub.tracker.apply_bridge({"scanners": [{"source": "AA:BB:CC:00:00:03", "name": "shellyplus1-abc"}]}, now=1.0)
    cands = [{"id": "dev:hall", "name": "Hall light", "area": "Hall", "macs": ["aa:bb:cc:00:00:01"]}]
    maps = {"Ground": {"devices": [{"id": "ble:AA:BB:CC:00:00:03", "kind": "scanner", "x": 1.0, "y": 2.0}, {"id": "dev:hall", "kind": "scanner", "x": 9.0, "y": 9.0}]}}
    assert hub.scanner_positions(maps, cands)["AA:BB:CC:00:00:03"]["x"] == 1.0  # the old place stays
    assert hub.labels(cands)["AA:BB:CC:00:00:03"] == {"name": "Hall light", "area": "Hall", "ha": True}


# --- renames -----------------------------------------------------------------------------
def test_bridge_sends_a_renamed_receiver_and_its_device_id():
    d = diff.Differ()
    d.step([diff.Scanner("GW1", "shelly-abc")], 1.0, 10.0)
    assert d.step([diff.Scanner("GW1", "shelly-abc")], 2.0, 11.0) is None
    ch = d.step([diff.Scanner("GW1", "Hall light", device_id="dev123")], 3.0, 12.0)
    assert ch["scanners"] == [{"source": "GW1", "name": "Hall light", "last": None, "device_id": "dev123"}]

    class Sc:
        source, name = "aa:bb:cc:00:00:03", "x"
        discovered_devices_and_advertisement_data: dict = {}
        details = types.SimpleNamespace(device_id="abc123")

    assert source.read([Sc()], 1.0)[0].device_id == "abc123"
    t = Tracker()
    t.apply_bridge({"scanners": [{"source": "aa:bb:cc:00:00:03", "name": "Hall light", "device_id": "abc123"}, {"source": "X", "name": "Y", "device_id": "bad id!"}]}, now=1.0)
    assert t.gateway_devices == {"AA:BB:CC:00:00:03": "abc123"} and t.sources["AA:BB:CC:00:00:03"]["name"] == "Hall light"


def test_a_renamed_bluetooth_device_shows_its_new_name():
    t = Tracker()
    adv = {"source": "GW1", "address": "AA:BB:CC:DD:EE:20", "rssi": -60}
    t.ingest([{**adv, "name": "Old watch name"}], 100.0)
    t.ingest([{**adv, "name": "Old wat"}], 101.0)  # a shortened advert keeps the full name
    assert t.devices["AA:BB:CC:DD:EE:20"].name == "Old watch name"
    t.ingest([{**adv, "name": "Garden watch"}], 102.0)  # renamed
    assert t.devices["AA:BB:CC:DD:EE:20"].name == "Garden watch"


def test_a_rename_in_ha_triggers_one_scan(tmp_path, monkeypatch):
    from demo import build

    from bifrost_app import service as service_mod

    monkeypatch.setattr(service_mod, "REGISTRY_WAIT_S", 0.05)
    svc = build(str(tmp_path / "r.db"))
    svc._scan_requested.clear()
    for _ in range(5):
        svc.registry_changed("device_registry_updated")
    assert svc._scan_requested.wait(2)


def test_state_stream_forwards_registry_events():
    from bifrost_app.ha_client import HAClient, HAError

    stop = threading.Event()
    msgs = [
        {"id": 1, "type": "result", "success": True},
        {"id": 2, "type": "event", "event": {"event_type": "device_registry_updated", "data": {"action": "update"}}},
    ]
    sent, got = [], []

    class WS:
        sock = types.SimpleNamespace(settimeout=lambda s: None)

        def recv_json(self):
            if msgs:
                return msgs.pop(0)
            stop.set()
            raise HAError("closed")

        def send_json(self, o):
            sent.append(o)

        def close(self):
            pass

    c = HAClient("http://localhost:8123", "x")
    c._ws_open = lambda: WS()
    seq = [{"type": "auth_required"}, {"type": "auth_ok"}]
    real = WS.recv_json

    def first(self):
        return seq.pop(0) if seq else real(self)

    WS.recv_json = first
    import bifrost_app.ha_client as hc

    orig = hc._SimpleWebSocket
    hc._SimpleWebSocket = lambda url, timeout: WS()
    try:
        try:
            c.stream_state_changes(lambda *a, **k: None, stop, on_registry=lambda et, data: got.append(et))  # 0.49: type and data
        except HAError:
            pass
    finally:
        hc._SimpleWebSocket = orig
    assert got == ["device_registry_updated"]
    assert {o.get("event_type") for o in sent if o.get("type") == "subscribe_events"} >= {"state_changed", "device_registry_updated", "entity_registry_updated", "area_registry_updated"}
