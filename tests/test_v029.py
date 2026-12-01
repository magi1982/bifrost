"""0.29: fresh air, windows left open, test switch with reason, hide anything, furniture with a device, the card."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from bifrost_app import airwatch, housemap

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
CARD_JS = (ROOT / "custom_components" / "bifrost_bridge" / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")
T0 = datetime(2026, 12, 1, 20, 0, tzinfo=UTC)
FLOORS = {"UG": ["Keller", "Hobby"]}


def test_co2_sensors_are_found():
    assert airwatch.is_co2("sensor.esp32_eco2", "Keller eCO2", None, "ppm")
    assert airwatch.is_co2("sensor.x", "Luft", "carbon_dioxide", "ppm")
    assert not airwatch.is_co2("sensor.keller_temperature", "Keller", "temperature", "°C")


def test_fresh_air_hint_with_hysteresis():
    w = airwatch.AirWatch()
    assert w.air([("sensor.k_eco2", "Keller", 950)], T0) == {}
    need = w.air([("sensor.k_eco2", "Keller", 1250)], T0)
    assert need["Keller"]["level"] == "air"
    assert w.air([("sensor.k_eco2", "Keller", 1500)], T0)["Keller"]["level"] == "urgent"
    assert "Keller" in w.air([("sensor.k_eco2", "Keller", 950)], T0)  # still above 900: no flicker
    assert w.air([("sensor.k_eco2", "Keller", 850)], T0) == {}


def test_windows_left_open_once_when_the_house_turns_away():
    w = airwatch.AirWatch()
    assert w.windows("home", ["Fenster Bad"]) is None
    assert w.windows("away", ["Fenster Bad"]) == ["Fenster Bad"]
    assert w.windows("away", ["Fenster Bad"]) is None  # once per change
    assert w.left_open == ["Fenster Bad"]
    w.windows("away", [])
    assert w.left_open == []


def body(**kw):
    b = {"floor": "UG", "w": 10, "h": 8, "rooms": [{"area": "Keller", "rects": [[0, 0, 5, 8]]}, {"area": "Hobby", "rects": [[5, 0, 5, 8]]}]}
    b.update(kw)
    return b


def test_furniture_with_a_device_spots_bedside_and_hide_anything():
    _, m = housemap.validate_map(
        body(
            devices=[{"id": "light.nacht", "kind": "sensor", "x": 1, "y": 1, "lamp": "bedside"}],
            strips=[{"id": "light.spots", "pts": [[1, 2], [2, 2], [3, 2]], "style": "spots"}],
            furniture=[{"kind": "tv", "r": [6, 1, 1.8, 0.45], "link": "media_player.tv"}, {"kind": "mirror", "r": [1, 7, 0.8, 0.15], "link": "light.spiegel"}],
            hide=["sensor.server_rx", "light.gruppe"],
        ),
        FLOORS,
    )
    assert m["devices"][0]["lamp"] == "bedside" and m["strips"][0]["style"] == "spots"
    assert m["furniture"][0]["link"] == "media_player.tv" and m["hide"] == ["sensor.server_rx", "light.gruppe"]
    with pytest.raises(ValueError, match="linked device"):
        housemap.validate_map(body(furniture=[{"kind": "tv", "r": [6, 1, 1.8, 0.45], "link": "light.x"}]), FLOORS)
    with pytest.raises(ValueError, match="linked device"):
        housemap.validate_map(body(furniture=[{"kind": "sofa", "r": [6, 1, 1.8, 0.45], "link": "light.x"}]), FLOORS)


def test_switch_a_signal_off_for_a_test_keeps_the_reason(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "t.db"))
    eid = next(e for e, x in svc.snap.entities.items() if x.status == "included")
    svc.sensorcheck_test({"entity_id": eid, "on": False, "key": "no_information", "detail": "no information in 14 days"})
    assert svc.snap.entities[eid].status == "ignored"
    r = svc.sensorcheck_view()["off_reasons"][eid]
    assert r["key"] == "no_information" and r["detail"].startswith("no information")
    svc.sensorcheck_test({"entity_id": eid, "on": True})
    assert svc.snap.entities[eid].status == "included" and eid not in svc.sensorcheck_view()["off_reasons"]
    with pytest.raises(ValueError):
        svc.sensorcheck_test({"entity_id": "sensor.does_not_exist", "on": False})


def test_air_and_left_open_are_published(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "a.db"))
    svc.evaluate()
    assert "sensor.bifrost_fresh_air" in svc.out.entities and "binary_sensor.bifrost_window_left_open" in svc.out.entities


def test_ui_and_card_have_the_new_parts():
    assert "function checkLine" in HTML and "checkLine(e)" in HTML and "data-sktest" in HTML
    assert "function petsList" in HTML and "petsList()" in HTML  # every motion sensor in the pets card
    assert 'id="peTrayQ"' in HTML and 'clk("hmUndo")' in HTML and "ctrlKey||ev.metaKey" in HTML and 'id="peDup"' in HTML
    for key in ("sk_test_off", "sk_off_why", "pets_list", "lamp_bedside", "fu_tv", "pe_style_spots", "pe_search"):
        assert HTML.count(key + ":") == 2, key
    assert 'const CARD_VERSION = "0.' in CARD_JS and "D.links" in CARD_JS
    for part in ("D.night", "D.weather", "D.asleep", "D.air", "D.ring", '"tv" && L0 && L0.playing', "tq.spots", 'querySelector("#mapbox")'):
        assert part in CARD_JS, part


def test_left_open_and_air_text_in_card_are_german_and_english():
    assert 'air: "Lüften"' in CARD_JS and 'air: "Air the room"' in CARD_JS
