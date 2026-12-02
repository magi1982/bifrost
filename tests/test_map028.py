"""0.28: lamps, LED strips, furniture, hidden lights, no auto-placement, the editor layout and the dashboard card."""

import importlib
import re
import sys
import types
from datetime import UTC, datetime
from pathlib import Path

import pytest

from bifrost_app import cardfeed, housemap, mapversions

ROOT = Path(__file__).resolve().parent.parent
CC = ROOT / "custom_components" / "bifrost_bridge"
_pkg = types.ModuleType("bbridge")
_pkg.__path__ = [str(CC)]
sys.modules.setdefault("bbridge", _pkg)
card = importlib.import_module("bbridge.card")
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
CARD_JS = (CC / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")
NOW = datetime(2026, 11, 30, 20, 0, tzinfo=UTC)
FLOORS = {"Erdgeschoss": ["Küche", "Wohnen"]}


def body(**kw):
    b = {"floor": "Erdgeschoss", "w": 10, "h": 8, "rooms": [{"area": "Küche", "rects": [[0, 0, 4, 4]]}, {"area": "Wohnen", "rects": [[4, 0, 6, 4]]}]}
    b.update(kw)
    return b


def test_lamps_strips_furniture_and_hidden_lights_are_checked():
    _, m = housemap.validate_map(
        body(
            devices=[{"id": "light.esstisch", "kind": "sensor", "x": 2, "y": 2, "lamp": "pendant"}, {"id": "light.decke", "kind": "sensor", "x": 6, "y": 2}],
            strips=[{"id": "light.led_sofa", "pts": [[4.2, 0.2], [9.8, 0.2], [9.8, 3.8]], "level": "wall"}],
            furniture=[{"kind": "island", "r": [1, 1.5, 1.8, 0.9]}, {"kind": "sofa", "r": [5, 3, 2.2, 0.9]}],
            hide=["light.status_led", "light.decke", "light.status_led"],
        ),
        FLOORS,
    )
    assert m["devices"][0]["lamp"] == "pendant" and "lamp" not in m["devices"][1]
    assert m["strips"] == [{"id": "light.led_sofa", "pts": [[4.2, 0.2], [9.8, 0.2], [9.8, 3.8]], "level": "wall"}]
    assert m["furniture"][0] == {"kind": "island", "r": [1.0, 1.5, 1.8, 0.9]}
    assert m["hide"] == ["light.status_led"]  # a placed light is never hidden, no doubles
    assert housemap.clean(m, ["Küche", "Wohnen"])["strips"] == m["strips"]  # stored maps keep them
    old = housemap.validate_map(body(), FLOORS)[1]
    assert old["strips"] == [] and old["furniture"] == [] and old["hide"] == []  # old maps stay valid


@pytest.mark.parametrize(
    ("extra", "why"),
    [
        ({"devices": [{"id": "binary_sensor.x", "kind": "sensor", "x": 1, "y": 1, "lamp": "spot"}]}, "lamp"),
        ({"devices": [{"id": "light.x", "kind": "sensor", "x": 1, "y": 1, "lamp": "disco"}]}, "lamp"),
        ({"strips": [{"id": "light.x", "pts": [[1, 1]]}]}, "points"),
        ({"strips": [{"id": "switch.x", "pts": [[1, 1], [2, 2]]}]}, "LED strip"),
        ({"strips": [{"id": "light.x", "pts": [[1, 1], [20, 2]]}]}, "x"),
        ({"strips": [{"id": "light.x", "pts": [[1, 1], [2, 2]], "level": "roof"}]}, "height"),
        ({"devices": [{"id": "light.x", "kind": "sensor", "x": 1, "y": 1}], "strips": [{"id": "light.x", "pts": [[1, 1], [2, 2]]}]}, "LED strip"),
        ({"furniture": [{"kind": "piano", "r": [1, 1, 1, 1]}]}, "furniture"),
        ({"furniture": [{"kind": "bed", "r": [9, 7, 2, 2]}]}, "outside"),
        ({"hide": ["Not an id"]}, "hide"),  # 0.29: any entity can be hidden, but it must be an entity id
        ({"furniture": [{"kind": "wc", "r": [1, 1, 0.4, 0.6]}] * 121}, "120"),
    ],
)
def test_bad_lamps_strips_and_furniture_are_refused(extra, why):
    with pytest.raises(ValueError, match=why):
        housemap.validate_map(body(**extra), FLOORS)


def test_versions_count_furniture_and_light_changes():
    a = housemap.validate_map(body(), FLOORS)[1]
    b = housemap.validate_map(body(furniture=[{"kind": "table", "r": [1, 1, 1.8, 0.9]}], hide=["light.led"]), FLOORS)[1]
    assert mapversions.diff(a, b) == {"furniture_changed": 1, "lights_changed": 1}


def test_card_gets_strips_furniture_and_hidden_lights_and_the_bridge_checks_them():
    _, m = housemap.validate_map(
        body(
            devices=[{"id": "light.esstisch", "kind": "sensor", "x": 2, "y": 2, "lamp": "pendant"}],
            strips=[{"id": "light.led_sofa", "pts": [[4.2, 0.2], [9.8, 0.2]], "level": "ceiling"}],
            furniture=[{"kind": "kitchen", "r": [0.2, 0.2, 3.6, 0.6]}],
            hide=["light.status_led"],
        ),
        FLOORS,
    )
    f = cardfeed.map_payload([{"name": "Erdgeschoss", "level": 0, "map": m}], None, NOW)["floors"][0]
    assert f["strips"] and f["furniture"] and f["hide"] == ["light.status_led"]
    c = card.clean_map({"floors": [f]})["floors"][0]
    assert c["devices"][0]["lamp"] == "pendant" and c["strips"][0]["level"] == "ceiling"
    assert c["furniture"] == [{"kind": "kitchen", "r": [0.2, 0.2, 3.6, 0.6]}] and c["hide"] == ["light.status_led"]
    with pytest.raises(card.CardDataError):
        card.clean_map({"floors": [{**f, "strips": [{"id": "light.x", "pts": [[1, 1]]}]}]})
    with pytest.raises(card.CardDataError):
        card.clean_map({"floors": [{**f, "devices": [{"id": "light.x", "kind": "sensor", "x": 1, "y": 1, "lamp": "disco"}]}]})
    # an old bridge simply drops what it does not know – the card still works
    assert "strips" not in {k: v for k, v in f.items() if k in ("name", "rooms")}


def test_service_places_nothing_by_itself_and_offers_every_light(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "m.db"))
    v = svc.live_view()
    assert not any(d.get("auto") for lay in v["layouts"].values() for d in lay["map"]["devices"])
    lights = {x["id"]: x for x in v["placeable"]["lights"]}
    assert {"light.living_ceiling", "light.sofa_strip", "light.living_all"} <= set(lights)
    assert lights["light.living_all"]["group"] is True and lights["light.sofa_strip"]["group"] is False
    floor = next(f for f in v["floors"] if any(a["name"] == "Living" for a in f["areas"]))
    names = [a["name"] for a in floor["areas"]]
    m = {
        "floor": floor["name"],
        "w": 12,
        "h": 8,
        "rooms": [{"area": names[0], "rects": [[0, 0, 6, 8]]}, {"area": names[1], "rects": [[6, 0, 6, 8]]}],
        "devices": [{"id": "light.living_ceiling", "kind": "sensor", "x": 3, "y": 3, "lamp": "ceiling"}],
        "strips": [{"id": "light.sofa_strip", "pts": [[0.5, 0.5], [5.5, 0.5]], "level": "wall"}],
        "furniture": [{"kind": "sofa", "r": [1, 6, 2.2, 0.9]}],
        "hide": ["light.living_all"],
    }
    svc.set_map(m)
    saved = svc._maps()[floor["name"]]
    assert saved["strips"][0]["id"] == "light.sofa_strip" and saved["furniture"][0]["kind"] == "sofa" and saved["hide"] == ["light.living_all"]
    info = svc.device_info()
    assert info["light.sofa_strip"]["on"] is True and info["light.sofa_strip"]["rgb"] == "#ff3db8" and info["light.sofa_strip"]["bri"] == 59
    sug = svc.suggest_map({"floor": floor["name"], "mode": "replace", "preview": True})
    assert sug["map"]["hide"] == ["light.living_all"]  # a new drawing keeps the hidden lights


def test_editor_layout_has_a_tool_bar_a_context_pane_and_no_sheet_over_the_map():
    assert '<nav class="pe-tbar"' in HTML and 'class="pe-side2"' in HTML and "peSide(d,F,fl,m,E)" in HTML  # 0.34: the pane follows the tool and the selection
    assert '<nav class="pe-bar"' not in HTML  # the old bottom bar is gone
    assert ".pe-side2 .pe-sheet{position:static" in HTML  # details sit in the pane, never over the map
    assert "data-pechip" in HTML and "function peDrop" in HTML
    assert "dg.pc" in HTML and "hmInnerWalls(m).filter" in HTML  # a tap opens or closes the whole wall
    assert 'id="peSpRoom"' in HTML and "s.pts=[[q0[0]+i,q0[1]+i]" in HTML  # an LED strip round the room in one tap
    assert "drag.moved=true;redraw();}}return;}" in HTML  # dragging along a wall still opens only parts of it
    for key in ("pe_sp_room", "pe_t_walls", "pe_t_furn", "pe_tab_dev", "pe_tab_furn", "fu_island", "lamp_pendant", "lev_ceiling", "pe_to_strip", "pe_walls_tap", "sum_furniture_changed"):
        assert HTML.count(key + ":") == 2, key  # German and English


def test_card_draws_lamps_strips_furniture_and_names_on_far_walls():
    assert re.search(r'const CARD_VERSION = "0\.(2[89]|[3-9]\d)\.', CARD_JS)  # 0.28 or later
    assert "only far walls" in CARD_JS and 'c.text, dark ? ".8"' in CARD_JS  # names on the far walls, one colour
    assert "dry = true; order.forEach(run)" in CARD_JS  # one size: the median of what fits
    assert "hidden.has(eid) || (Array.isArray(at.entity_id)" in CARD_JS  # hidden lights and groups are no lamps
    assert "F.furn.length" in CARD_JS and "F.strips.forEach" in CARD_JS and "placedIn(r.id)" in CARD_JS
    assert 'icoSVG("drop")' in CARD_JS and "const vline = (r, o, u, d, off, fs)" in CARD_JS  # 0.35: values under the room name
