"""0.31: editor (handles, guides, menu, draft, 3D, pan), card (water, car, shell, visitor, warnings, light switch), audit fixes."""

import importlib
import sys
import types
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from bifrost_app import blefresh, housemap, scorecard
from bifrost_app.bluetooth import Tracker
from bifrost_app.classifier import is_sleep_text

ROOT = Path(__file__).resolve().parent.parent
CC = ROOT / "custom_components" / "bifrost_bridge"
_pkg = types.ModuleType("bbridge")
_pkg.__path__ = [str(CC)]
sys.modules.setdefault("bbridge", _pkg)
card = importlib.import_module("bbridge.card")
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
CARD_JS = (CC / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")
T0 = datetime(2026, 12, 1, 20, 0, tzinfo=UTC)
FLOORS = {"EG": ["Garten", "Einfahrt"]}


def body(**kw):
    b = {"floor": "EG", "w": 20, "h": 10, "rooms": [{"area": "Garten", "rects": [[0, 0, 12, 10]], "outside": True}, {"area": "Einfahrt", "rects": [[12, 0, 8, 10]], "outside": True}]}
    b.update(kw)
    return b


def test_pool_jacuzzi_and_car_with_their_devices():
    fu = [
        {"kind": "pool", "r": [1, 1, 8, 4], "link": "switch.pool_pump"},
        {"kind": "jacuzzi", "r": [9.5, 1, 2.2, 2.2], "link": "switch.pool_pump"},
        {"kind": "car", "r": [13, 2, 2.5, 5], "link": "device_tracker.car"},
        {"kind": "car", "r": [16, 2, 2.5, 5], "link": "binary_sensor.car_home"},
    ]
    _, m = housemap.validate_map(body(furniture=fu), FLOORS)
    assert [f["link"] for f in m["furniture"]] == ["switch.pool_pump", "switch.pool_pump", "device_tracker.car", "binary_sensor.car_home"]
    for bad in ({"kind": "pool", "r": [1, 1, 8, 4], "link": "light.pool"}, {"kind": "car", "r": [13, 2, 2.5, 5], "link": "switch.car"}):
        with pytest.raises(ValueError, match="linked device"):
            housemap.validate_map(body(furniture=[bad]), FLOORS)
    c = card.clean_map({"floors": [{"name": "EG", "w": 20, "h": 10, "rooms": [{"area": "Garten", "rects": [[0, 0, 12, 10]]}], "furniture": fu}]})["floors"][0]
    assert [f.get("link") for f in c["furniture"]] == [f["link"] for f in fu]


def test_sleep_words_are_whole_words():
    assert is_sleep_text("input_boolean.bed_mode") and is_sleep_text("Nachtmodus") and is_sleep_text("Kinder schlafen")
    assert not is_sleep_text("light.bedroom") and not is_sleep_text("Weihnachtsbeleuchtung") and not is_sleep_text("Nachttisch")


def test_scorecard_forgives_a_few_minutes_at_an_arrival():
    segs = [{"start": T0, "end": T0 + timedelta(hours=1), "label": "home"}]
    dec = [{"ts": (T0 - timedelta(hours=1)).isoformat(), "state": "away"}, {"ts": (T0 + timedelta(minutes=5)).isoformat(), "state": "home"}]
    r = scorecard.score(segs, dec, T0, T0 + timedelta(minutes=30), datetime.fromisoformat)
    assert r["minutes"]["wrong_empty"] == 0 and r["minutes"]["right"] == 25


def test_unavailable_distance_is_not_seen_and_a_vague_advert_keeps_the_label():
    f = blefresh.Freshness()
    old = (T0 - timedelta(hours=2)).isoformat()
    states = {"device_tracker.x": {"state": "home", "last_updated": old}, "sensor.x_distance": {"state": "unavailable", "last_updated": T0.isoformat()}}
    f.observe("device_tracker.x", states, {"distance": ["sensor.x_distance"]}, None, T0)
    assert f.last_seen.get("device_tracker.x") != T0
    tr = Tracker()
    base = {"address": "AA:BB:CC:DD:EE:FF", "source": "11:22:33:44:55:66", "rssi": -60}
    tr.ingest([{**base, "manufacturer_data": {"76": "1005"}}], now=100.0)
    first = tr.devices["AA:BB:CC:DD:EE:FF"].label
    tr.ingest([base], now=101.0)  # a vague advert without data
    assert first != "Bluetooth" and tr.devices["AA:BB:CC:DD:EE:FF"].label == first


def test_editor_parts():
    for part in ("function peHandles", "data-hd=\"'+h[0]+'\"", "function peResize", "function peGuides", "peGuideSvg(m,k,E)", "function peMenu", 'contextmenu"', "lpT=setTimeout", 'mode:"pan"'):
        assert part in HTML, part
    assert 'var PE_DRAFT="bifrost.mapDraft"' in HTML and "beforeunload" in HTML and "peDraftDrop();toast(t(cropped" in HTML
    assert 'id="pe3d"' in HTML and ".pe-zoombox.pe-3d" in HTML and 'id="pePane"' in HTML and ".pe-work.pane-off .pe-side2{display:none}" in HTML
    assert 'class="pe-tg"' in HTML and "scale(calc(var(--u) * '+(E?1.35:1)+'))" in HTML
    assert 'data-hd="1"' not in HTML  # every resize handle names its direction
    for key in ("pe_g_draw", "pe_g_open", "pe_g_place", "pe_g_tools", "pe_t_zone", "pe_3d", "pe_pane", "pe_draft_q", "pe_dup_entity", "fu_pool", "fu_jacuzzi", "fu_car", "pe_link_switch", "nav_menu"):
        assert HTML.count(key + ":") == 2, key  # German and English


def test_card_parts():
    for part in ("D.water", "D.visit", "D.shell", "R.heat", 'tx("winHeat")', 'tx("lightIdle")', 'tx("visitor")', "data-tg", 'callService("light", "toggle"'):
        assert part in CARD_JS, part
    for key in ("winHeat", "lightIdle", "visitor", "switchOn", "switchOff"):
        assert CARD_JS.count(key + ": ") == 2, key
