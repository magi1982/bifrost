"""0.25: Bifrost Bridge – the integration's pure logic and the app side (status, stream, advert time, gone)."""

import importlib
import json
import sys
import threading
import types
from pathlib import Path

import pytest

from bifrost_app import __version__
from bifrost_app import bridge as appbridge
from bifrost_app.bluetooth import Tracker
from bifrost_app.ha_client import HAError

ROOT = Path(__file__).resolve().parent.parent
CC = ROOT / "custom_components" / "bifrost_bridge"
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")

# load diff.py and source.py without running __init__.py (that one needs Home Assistant)
_pkg = types.ModuleType("bbridge")
_pkg.__path__ = [str(CC)]
sys.modules.setdefault("bbridge", _pkg)
diff = importlib.import_module("bbridge.diff")
source = importlib.import_module("bbridge.source")


def sc(src, rows, name=None):
    return diff.Scanner(source=src, name=name or src, readings=rows)


# --- integration: diff ---------------------------------------------------------------------
def test_snapshot_then_only_changes():
    d = diff.Differ()
    a = diff.Reading(rssi=-60, mono=100.0, name="Phone", mfr=(("76", "1005"),))
    first = d.step([sc("GW1", {"AA": a}), sc("GW2", {})], mono_now=101.0, wall_now=1000.0)
    assert first["snapshot"] is True and [s["source"] for s in first["scanners"]] == ["GW1", "GW2"]
    assert first["add"] == [{"source": "GW1", "address": "AA", "rssi": -60, "time": 999.0, "name": "Phone", "manufacturer_data": {"76": "1005"}}]
    assert d.step([sc("GW1", {"AA": a}), sc("GW2", {})], 101.5, 1000.5) is None  # nothing changed
    b = diff.Reading(rssi=-70, mono=101.2, name="Phone", mfr=(("76", "1005"),))
    ch = d.step([sc("GW1", {"AA": b}), sc("GW2", {"AA": b})], 102.0, 1001.0)
    assert "scanners" not in ch and "snapshot" not in ch
    rows = {r["source"]: r for r in ch["add"]}
    assert rows["GW1"] == {"source": "GW1", "address": "AA", "rssi": -70, "time": 1000.2}  # only rssi/time: name already sent
    assert rows["GW2"]["name"] == "Phone"  # new for this gateway: full row
    gone = d.step([sc("GW1", {}), sc("GW2", {"AA": b})], 103.0, 1002.0)
    assert gone == {"remove": [{"source": "GW1", "address": "AA"}]}


def test_metadata_change_and_scanner_list_change_are_sent():
    d = diff.Differ()
    d.step([sc("GW1", {"AA": diff.Reading(-60, 1.0)})], 1.0, 10.0)
    ch = d.step([sc("GW1", {"AA": diff.Reading(-60, 1.0, name="Watch")}), sc("GW3", {})], 2.0, 11.0)
    assert ch["add"][0]["name"] == "Watch" and [s["source"] for s in ch["scanners"]] == ["GW1", "GW3"]


def test_monotonic_to_wall_time():
    assert diff.wall_time(95.0, 100.0, 1_700_000_000.0) == 1_699_999_995.0
    assert diff.wall_time(105.0, 100.0, 50.0) == 50.0  # never in the future


def test_limit_keeps_newest_devices():
    rows = {f"D{i}": diff.Reading(-50, float(i)) for i in range(10)}
    kept = diff.limit(rows, 3)
    assert sorted(kept) == ["D7", "D8", "D9"]


def test_split_keeps_every_row_and_stays_small():
    rows = [{"source": "GW1", "address": f"AA:BB:CC:DD:{i // 256:02X}:{i % 256:02X}", "rssi": -60, "time": 1.0, "name": "x" * 40} for i in range(3000)]
    msg = {"scanners": [{"source": "GW1", "name": "GW1", "last": 1.0}], "snapshot": True, "add": rows, "remove": [{"source": "GW2", "address": "11"}]}
    parts = diff.split(msg, 8 * 1024)
    assert len(parts) > 10 and all(diff.size(p) <= 8 * 1024 for p in parts)
    assert parts[0]["snapshot"] is True and "scanners" in parts[0]
    assert sum(len(p.get("add", [])) for p in parts) == 3000 and sum(len(p.get("remove", [])) for p in parts) == 1
    assert [p["part"] for p in parts] == list(range(1, len(parts) + 1))
    assert diff.split({"add": rows[:2]}) == [{"add": rows[:2]}]  # small: unchanged


def test_info_and_serialisation():
    i = diff.info("0.25.0", "2026.11.3", 4, 0.5)
    assert i == {"version": "0.25.0", "protocol": 1, "ha_version": "2026.11.3", "scanners": 4, "interval": 0.5, "error": None, "entities": True}
    json.dumps(i)


# --- integration: source.py against a fake scanner ------------------------------------------
class Adv:
    def __init__(self, rssi, name=None):
        self.rssi, self.local_name, self.tx_power = rssi, name, -12
        self.manufacturer_data = {76: b"\x10\x05"}
        self.service_data = {"0000fe9f-0000-1000-8000-00805f9b34fb": b"\x01"}
        self.service_uuids = ["0000180f-0000-1000-8000-00805f9b34fb"]


class FakeScanner:
    source, name = "aa:bb:cc:00:00:01", "Shelly Hall"

    def __init__(self):
        self.discovered_devices_and_advertisement_data = {"11:22:33:44:55:66": (None, Adv(-58, "Watch")), "11:22:33:44:55:77": (None, Adv(-80))}
        self.discovered_device_timestamps = {"11:22:33:44:55:66": 90.0}


def test_source_reads_every_device_of_every_gateway():
    rows = source.read([FakeScanner()], mono_now=100.0)
    assert rows[0].source == "AA:BB:CC:00:00:01" and rows[0].name == "Shelly Hall"
    r = rows[0].readings["11:22:33:44:55:66"]
    assert (r.rssi, r.mono, r.name, r.mfr, r.tx) == (-58, 90.0, "Watch", (("76", "1005"),), -12)
    assert rows[0].readings["11:22:33:44:55:77"].mono == 100.0  # no own time: now


def test_source_reports_a_changed_ha_api():
    class Broken:
        source = "X"

    with pytest.raises(source.ApiChangedError):
        source.read([Broken()], 1.0)


def test_websocket_commands_need_admin_and_versions_match():
    init = (CC / "__init__.py").read_text(encoding="utf-8")
    assert init.count("@websocket_api.require_admin") == 4  # info, subscribe, card_publish (0.27), entities (0.27.1)
    assert '"bifrost_bridge/entities"' in init
    assert '"bifrost_bridge/info"' in init and '"bifrost_bridge/subscribe"' in init
    # 0.27: the card may be read by any logged-in user, only the app may publish
    pub = init.split("def ws_card_publish")[0].rsplit("@websocket_api.require_admin", 1)[1]
    assert '"bifrost_bridge/card_publish"' in pub
    sub = init.split("def ws_card_subscribe")[0].rsplit("def ws_card_publish", 1)[1]
    assert "require_admin" not in sub.split("send_result")[-1]
    manifest = json.loads((CC / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["version"] == __version__ and manifest["domain"] == "bifrost_bridge" and manifest["dependencies"][0] == "bluetooth"
    assert f'VERSION = "{__version__}"' in (CC / "const.py").read_text(encoding="utf-8")
    assert diff.PROTOCOL == appbridge.PROTOCOL
    hacs = json.loads((ROOT / "hacs.json").read_text(encoding="utf-8"))
    assert hacs["name"] == "Bifrost Bridge"
    de = json.loads((CC / "translations" / "de.json").read_text(encoding="utf-8"))
    en = json.loads((CC / "translations" / "en.json").read_text(encoding="utf-8"))
    assert de.keys() == en.keys()


# --- app: status ---------------------------------------------------------------------------
def test_bridge_states():
    assert appbridge.from_error("unknown_command")["state"] == "missing"
    assert appbridge.from_error("not_loaded")["state"] == "not_set_up"
    assert appbridge.from_error("unauthorized") == {"state": "error", "error": "unauthorized", "need": "0.25.0"}
    assert appbridge.from_info({"version": "0.25.0", "protocol": 1})["state"] == "ok"
    assert appbridge.from_info({"version": "0.24.9", "protocol": 1})["state"] == "old"
    assert appbridge.from_info({"version": "0.26.0", "protocol": 2})["state"] == "old"
    assert appbridge.from_info({"version": "0.25.1", "protocol": 1, "error": "ha_api_changed"})["error"] == "ha_api_changed"


class FakeClient:
    def __init__(self, info=None, err=None):
        self.info, self.err = info, err

    def bridge_info(self):
        if self.err:
            raise HAError(self.err)
        return self.info


def test_service_without_bridge_has_no_bluetooth(tmp_path):
    from demo import build, demo_bluetooth

    svc = build(str(tmp_path / "b.db"))
    demo_bluetooth(svc)
    svc.client = FakeClient(err="unknown_command")
    assert svc.bridge_check()["state"] == "missing" and svc.ble.status["connected"] is False
    assert svc.status_view()["bridge"] == "missing"
    svc._ble_tick({})
    assert svc._ble_rows == []  # no locating without the bridge
    with pytest.raises(ValueError, match="Bifrost Bridge"):
        svc.calib_start({"floor": "x"})
    assert svc.bluetooth_view()["status"]["bridge"]["state"] == "missing"
    svc.client = FakeClient(info={"version": __version__, "protocol": 1, "ha_version": "2026.11.3", "scanners": 3})
    assert svc.bridge_recheck()["state"] == "ok" and svc._bridge_kick.is_set()


def test_stream_bridge_parses_events():
    from bifrost_app.ha_client import HAClient

    msgs = [{"id": 1, "type": "result", "success": True}, {"id": 1, "type": "event", "event": {"add": [{"address": "A"}]}}, {"id": 9, "type": "event", "event": {}}]
    got, connected, stop = [], [], threading.Event()

    class WS:
        sock = types.SimpleNamespace(settimeout=lambda s: None)

        def send_json(self, o):
            pass

        def recv_json(self):
            if not msgs:
                stop.set()
                raise HAError("WebSocket closed")
            return msgs.pop(0)

        def close(self):
            pass

    c = HAClient("http://localhost:8123", "x")
    c._ws_open = lambda: WS()
    with pytest.raises(HAError):
        c.stream_bridge(got.append, stop, on_connected=lambda: connected.append(1))
    assert got == [{"add": [{"address": "A"}]}] and connected == [1]


# --- app: tracker --------------------------------------------------------------------------
def test_tracker_uses_the_advert_time_and_drops_gone_values():
    t = Tracker()
    now = 10_000.0
    t.apply_bridge(
        {
            "scanners": [{"source": "GW1", "name": "Shelly Hall"}, {"source": "GW2", "name": "Shelly Office"}, {"source": "GW3", "name": "Proxy"}],
            "add": [{"source": "GW1", "address": "AA:BB:CC:DD:EE:01", "rssi": -60, "time": now - 4}, {"source": "GW2", "address": "AA:BB:CC:DD:EE:01", "rssi": -75, "time": now - 1}],
        },
        now=now,
    )
    d = t.devices["AA:BB:CC:DD:EE:01"]
    assert d.seen == {"GW1": now - 4, "GW2": now - 1} and d.last == now - 1  # the bridge's time, not our clock
    assert t.gateways == ["GW1", "GW2", "GW3"] and t.sources["GW3"]["name"] == "Proxy"
    t.apply_bridge({"remove": [{"source": "GW1", "address": "AA:BB:CC:DD:EE:01"}]}, now=now)
    assert set(d.seen) == {"GW2"} and "GW1" not in d.rssi
    t.ingest([{"source": "GW1", "address": "AA:BB:CC:DD:EE:01", "rssi": -60, "time": now - 9999}], now=now)
    assert d.seen["GW1"] == now  # an implausible time: our clock


def test_gateway_count_comes_from_the_bridge(tmp_path):
    from bifrost_app.blehub import BleHub
    from bifrost_app.store import Store

    hub = BleHub(Store(":memory:"))
    hub.tracker.apply_bridge({"scanners": [{"source": "A", "name": "A"}, {"source": "B", "name": "B"}]}, now=1.0)
    assert hub.view([], {}, now=2.0)["counts"]["gateways"] == 2


def test_ui_has_bridge_card_and_hints():
    for needle in ("function bridgeCard", "bridgeBanner(st.bridge)", "bridgeBanner((S.status||{}).bridge)", 'id="bridgeCheck"', "api/bluetooth/bridge/check", "br_s5:"):
        assert needle in HTML


def _png_size(path):
    import struct

    head = path.read_bytes()[:24]
    assert head[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", head[16:24])


def test_bridge_brings_its_own_logo():
    brand = CC / "brand"
    for name, size in (("icon.png", (256, 256)), ("icon@2x.png", (512, 512))):
        assert _png_size(brand / name) == size
    for name in ("logo.png", "logo@2x.png", "dark_logo.png", "dark_logo@2x.png"):
        w, h = _png_size(brand / name)
        assert w > h and 128 <= h <= 256  # landscape, shortest side 128–256 px


def test_bridge_diagnostics_count_messages_and_survive_bad_values(monkeypatch):
    t = Tracker()
    now = 20_000.0
    t.apply_bridge({"add": [{"source": "GW1", "address": "AA:BB:CC:DD:EE:02", "rssi": -61, "time": now - 2}]}, now=now)
    assert t.stream["msgs"] == 1 and t.stream["kept"] == 1 and t.stream["age"] == 2.0
    real = t.ingest

    def picky(rows, now=None):
        if len(rows) > 1 or rows[0]["address"].endswith("FF"):
            raise ValueError("bad advert")
        return real(rows, now)

    monkeypatch.setattr(t, "ingest", picky)
    rows = [{"source": "GW1", "address": "AA:BB:CC:DD:EE:03", "rssi": -60, "time": now}, {"source": "GW1", "address": "AA:BB:CC:DD:EE:FF", "rssi": -60, "time": now}]
    assert t.apply_bridge({"add": rows}, now=now) == 1  # the good one still arrives
    assert t.stream["bad"] == 1 and "bad advert" in t.stream["err"]


def test_ui_shows_bridge_diagnostics():
    assert "function bridgeDiag" in HTML and "br_diag:" in HTML and "br_diag_pos:" in HTML


def test_selects_are_translated_when_built_not_only_afterwards():
    # iOS keeps the text of a native picker: category names and filter labels must be German when the HTML is built
    assert "esc(trText(E.categories[k].name))" in HTML and 't("cat_pick")' in HTML
    assert 't("f_allareas")' in HTML and 't("f_allint")' in HTML and ">All areas<" not in HTML
    assert 'root.querySelectorAll("option")' in HTML
