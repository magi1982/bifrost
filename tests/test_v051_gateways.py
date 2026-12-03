"""0.51 G: a gateway is only a device that HA lists as a Bluetooth scanner (or that forwarded adverts).
Every other device with Bluetooth (example: a display) is a Bluetooth device. Example data only.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[1] / "bifrost" / "app"))

from demo import build, demo_bluetooth  # noqa: E402

from bifrost_app.blehub import BleHub  # noqa: E402
from bifrost_app.housemap import scanner_candidates  # noqa: E402
from bifrost_app.store import Store  # noqa: E402

ROOT = Path(__file__).parents[1]
HTML = (ROOT / "bifrost/app/bifrost_app/static/index.html").read_text(encoding="utf-8")
DISPLAY = "dev:displaykitchen"


def _demo(tmp_path):
    svc = build(str(tmp_path / "b.db"))
    demo_bluetooth(svc)
    return svc


def _ground(view):
    return next(m["map"] for f, m in view["layouts"].items() if m["map"].get("devices"))


def test_candidate_with_only_bluetooth_does_not_listen():
    devs = [
        {"id": "s1", "name": "Shelly Hall", "manufacturer": "Shelly", "connections": [["mac", "aa:bb:cc:00:00:01"]]},
        {"id": "d1", "name": "Display", "manufacturer": "Ulanzi", "connections": [["bluetooth", "aa:bb:cc:00:00:51"]]},
        {"id": "x1", "name": "Hue Bridge", "manufacturer": "Signify"},
    ]
    c = {x["id"]: x for x in scanner_candidates(devs, {}, {})}
    assert c["dev:s1"]["listen"] is True and c["dev:d1"]["listen"] is False and "dev:x1" not in c


def test_only_listed_scanners_are_gateways(tmp_path):
    svc = _demo(tmp_path)
    gw = svc.ble.gateway_ids(svc.scanners)
    assert {"dev:shellyhall01", "dev:shellyliving02", "dev:espproxy03"} <= gw
    assert DISPLAY not in gw
    p = svc.live_view()["placeable"]
    assert DISPLAY not in {c["id"] for c in p["scanners"]}
    row = next(b for b in p["ble"] if b["id"] == DISPLAY)
    assert row["nogw"] is True and row["icon"] == "bt"


def test_placed_display_keeps_its_place_as_bluetooth_device(tmp_path):
    svc = _demo(tmp_path)
    m = _ground(svc.live_view())
    d = next(v for v in m["devices"] if v["id"] == DISPLAY)
    assert d["kind"] == "ble" and d["nogw"] is True and (d["x"], d["y"]) == (6.0, 8.0)
    stored = next(v for mm in svc._maps().values() for v in mm.get("devices", []) if v["id"] == DISPLAY)
    assert stored["kind"] == "scanner"  # the stored map changes only when the owner saves
    card = next(v for f in svc._card_floors() for v in f["map"].get("devices", []) if v["id"] == DISPLAY)
    assert card["kind"] == "ble"  # the card draws it with the Bluetooth symbol, not as a blue gateway
    real = next(v for v in m["devices"] if v["id"] == "dev:shellyhall01")
    assert real["kind"] == "scanner" and "nogw" not in real


def test_place_all_gateways_skips_the_display(tmp_path):
    svc = _demo(tmp_path)
    ids = {c["id"] for c in svc._place_items("gateways")[0]}
    assert DISPLAY not in ids and "dev:shellyhall01" in ids


def test_before_any_bluetooth_data_all_are_pending(tmp_path):
    svc = build(str(tmp_path / "b.db"))
    assert not svc.ble.has_gw_data()
    p = svc.live_view()["placeable"]
    assert p["scanners"] and all(c.get("pending") and c["gw"]["state"] == "pending" for c in p["scanners"])
    assert not any(b.get("nogw") for b in p.get("ble", []))
    assert svc.gw_display({"devices": [{"id": DISPLAY, "kind": "scanner", "x": 1, "y": 1}]})["devices"][0]["kind"] == "scanner"


def test_known_gateways_survive_a_restart(tmp_path):
    svc = _demo(tmp_path)
    svc.ble.gateway_ids(svc.scanners)
    hub = BleHub(Store(str(tmp_path / "b.db")))  # a new start: no adverts, no bridge list yet
    assert hub.has_gw_data() and "dev:shellyhall01" in hub.gateway_ids(svc.scanners)
    assert DISPLAY not in hub.gateway_ids(svc.scanners)


def test_missing_list_skips_bluetooth_only_devices(tmp_path):
    svc = _demo(tmp_path)
    assert DISPLAY not in {c.get("id") for c in svc.ble.missing(svc.scanners)}


def test_ui_texts_and_hint():
    for k in ("gw_st_pending", "pe_nogw"):
        assert HTML.count(k + ':"') == 2, k  # German and English
    assert 'pending:"var(--calm)"' in HTML
    assert "function peNogw(" in HTML and 'fmtK("pe_nogw"' in HTML and HTML.count('pe_nogw1:"') == 2
    assert "Awtrix" not in HTML
