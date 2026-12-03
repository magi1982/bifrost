"""0.27: new map fields (door type, floor position, open walls), open walls in the logic, the card channel."""

import importlib
import json
import sys
import types
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from bifrost_app import blocks, bluetooth, cardfeed, housemap
from bifrost_app.bleicons import group_of

ROOT = Path(__file__).resolve().parent.parent
CC = ROOT / "custom_components" / "bifrost_bridge"
_pkg = types.ModuleType("bbridge")
_pkg.__path__ = [str(CC)]
sys.modules.setdefault("bbridge", _pkg)
card = importlib.import_module("bbridge.card")

FLOORS = {"Erdgeschoss": ["Küche", "Wohnen", "Flur"]}


def body(**kw):
    b = {
        "floor": "Erdgeschoss",
        "w": 10,
        "h": 8,
        "rooms": [
            {"area": "Küche", "rects": [[0, 0, 4, 4]]},
            {"area": "Wohnen", "rects": [[4, 0, 6, 4]]},
            {"area": "Flur", "rects": [[0, 4, 10, 4]]},
            {"area": "Garten", "rects": [[0, 0, 1, 1]], "outside": True},
        ],
    }
    b.update(kw)
    return b


def test_old_maps_stay_valid_and_get_defaults():
    _, m = housemap.validate_map(body(), FLOORS)
    assert m["align"] == {"turn": 0, "dx": 0.0, "dy": 0.0} and m["open"] == []
    c = housemap.clean({"w": 5, "h": 5, "rooms": []}, [])
    assert c["align"]["turn"] == 0 and c["open"] == []


def test_door_type_fields():
    marks = [{"kind": "door", "x": 4, "y": 2, "opening": "double", "hinge": "right", "swing": "out", "len": 1.6}]
    _, m = housemap.validate_map(body(marks=marks), FLOORS)
    assert m["marks"][0] == {"kind": "door", "x": 4.0, "y": 2.0, "opening": "double", "hinge": "right", "swing": "out", "len": 1.6}
    for bad in ({"opening": "revolving"}, {"hinge": "top"}, {"swing": "up"}, {"len": 0.1}, {"len": 9}):
        with pytest.raises(ValueError):
            housemap.validate_map(body(marks=[{"kind": "door", "x": 4, "y": 2, **bad}]), FLOORS)


def test_floor_align():
    _, m = housemap.validate_map(body(align={"turn": 180, "dx": 3, "dy": -7.8}), FLOORS)
    assert m["align"] == {"turn": 180, "dx": 3.0, "dy": -7.8}
    for bad in ({"turn": 45}, {"turn": True}, {"turn": 0, "dx": 200}, "x"):
        with pytest.raises(ValueError):
            housemap.validate_map(body(align=bad), FLOORS)


def test_open_walls_are_checked_and_dropped_when_not_on_an_inner_wall():
    ok = [4, 0, 4, 2]  # between Küche and Wohnen
    outer = [0, 1, 0, 3]  # outer wall: not allowed, dropped
    _, m = housemap.validate_map(body(open=[ok, outer]), FLOORS)
    assert m["open"] == [[4.0, 0.0, 4.0, 2.0]]
    for bad in ([[0, 0, 3, 3]], [[4, 0, 4, 0.05]], [[4, 0, 4, 30]], [[1, 2, 3]], "x", [[4, 0, 4, 2]] * 201):
        with pytest.raises(ValueError):
            housemap.validate_map(body(open=bad), FLOORS)


def test_open_walls_drop_after_the_plan_changes():
    _, m = housemap.validate_map(body(open=[[4, 0, 4, 2]]), FLOORS)
    m["rooms"][1]["rects"] = [[5, 0, 5, 4]]  # Wohnen moved away: no wall at x=4 between two rooms any more
    assert housemap.clean_open(m) == []
    assert housemap.clean(m, ["Küche", "Wohnen", "Flur"])["open"] == []


def test_open_pairs():
    _, m = housemap.validate_map(body(open=[[4, 0, 4, 2], [0.5, 4, 2, 4]]), FLOORS)
    assert housemap.open_pairs(m) == {("Küche", "Wohnen"), ("Flur", "Küche")}
    assert housemap.open_pairs({"rooms": []}) == set()


def test_min_people_does_not_count_two_people_across_an_open_wall():
    now = datetime(2026, 11, 30, 12, tzinfo=UTC)
    model = {"sides": {"binary_sensor.a": {"side": "inside"}, "binary_sensor.b": {"side": "inside"}}, "neighbours": []}
    on = [{"entity_id": "binary_sensor.a", "_t": now - timedelta(seconds=2)}, {"entity_id": "binary_sensor.b", "_t": now - timedelta(seconds=1)}]
    assert blocks.min_people(model, on, now) == 2
    area_of = {"binary_sensor.a": "Küche", "binary_sensor.b": "Wohnen"}
    assert blocks.min_people(model, on, now, area_of=area_of, open_pairs={("Küche", "Wohnen")}) == 1


def test_bluetooth_room_change_across_an_open_wall_needs_one_fix_less():
    rk, rk2 = bluetooth.RoomKeeper(), bluetooth.RoomKeeper()
    pairs = {("Küche", "Wohnen")}
    for k in (rk, rk2):
        k.update("d", "Küche", 1.0, 0)
    need = bluetooth.ROOM_FIXES
    for i in range(need - 1):
        a = rk.update("d", "Wohnen", 0.1, i + 1, pairs)[0]
        b = rk2.update("d", "Wohnen", 0.1, i + 1)[0]
    assert a == "Wohnen" and b == "Küche"


# --- the card channel -------------------------------------------------------------------------
NOW = datetime(2026, 11, 30, 12, tzinfo=UTC)


def test_map_payload_has_only_what_the_card_draws():
    _, m = housemap.validate_map(body(open=[[4, 0, 4, 2]], align={"turn": 90, "dx": 1, "dy": 0}), FLOORS)
    m["layers"] = [{"n": 0, "x": 0, "y": 0, "w": 10, "rot": 0, "op": 0.5}]
    p = cardfeed.map_payload([{"name": "Erdgeschoss", "level": 0, "map": m}], "alarm_control_panel.haus", NOW)
    f = p["floors"][0]
    assert p["protection"] == "alarm_control_panel.haus" and "layers" not in f and "hull" not in f
    assert f["open"] == [[4.0, 0.0, 4.0, 2.0]] and f["align"]["turn"] == 90 and f["level"] == 0
    assert card.clean_map(p)["floors"][0]["rooms"][3] == {"area": "Garten", "rects": [[0.0, 0.0, 1.0, 1.0]], "outside": True}
    out_only = cardfeed.map_payload([{"name": "Aussen", "level": None, "map": {"rooms": [{"area": "Garten", "rects": [[0, 0, 2, 2]], "outside": True}]}}], None, NOW)
    assert out_only["floors"][0]["outside_only"] is True


def test_live_payload_people_and_bluetooth():
    avatars = [{"name": "Alex", "place": "room", "area": "Küche"}, {"name": "Sam", "place": "house", "area": None}]
    rows = [
        {"person": "Sam", "pos": {"floor": "Erdgeschoss", "x": 2.345, "y": 1}, "icon": "watch", "room": "Wohnen"},
        {"person": None, "pos": {"floor": "Erdgeschoss", "x": 5, "y": 5}, "icon": "tv", "full": "Fernseher", "moving": True},
        {"person": None, "pos": None, "icon": "bt"},
        {"person": None, "pos": {"floor": "Erdgeschoss", "x": 1, "y": 1}, "icon": "bt", "hidden": True},
    ]
    p = cardfeed.live_payload(avatars, rows, {"Küche": "Erdgeschoss"}, NOW)
    assert p["people"][0] == {"name": "Alex", "place": "room", "dev": "phone", "area": "Küche", "floor": "Erdgeschoss"}
    assert p["people"][1] == {"name": "Sam", "place": "room", "dev": "watch", "floor": "Erdgeschoss", "x": 2.35, "y": 1.0, "area": "Wohnen"}
    assert p["ble"] == [{"floor": "Erdgeschoss", "x": 5.0, "y": 5.0, "icon": "tv", "group": "entertainment", "name": "Fernseher"}]
    assert cardfeed.same_live(p, {**p, "ts": "later"}) and not cardfeed.same_live(None, p)
    assert card.clean_live(p)["people"][1]["x"] == 2.35


def test_icon_groups():
    assert group_of("iphone") == "personal" and group_of("tv") == "entertainment" and group_of("car") == "mobility"
    assert group_of("bt") == "unknown" and group_of("pool") == "sensors"


def test_card_publish_validation_and_limits():
    with pytest.raises(card.CardDataError):
        card.accept({})
    with pytest.raises(card.CardDataError):
        card.accept({"map": {"floors": [], "protection": "not an entity"}})
    with pytest.raises(card.CardDataError):
        card.accept({"live": {"people": [{"name": 5}]}})
    with pytest.raises(card.CardDataError):
        card.accept({"map": {"floors": [{"name": "x", "w": 5, "h": 5, "marks": [{"kind": "door", "x": 1, "y": 1, "entity_id": "<script>"}]}]}})
    big = {"live": {"ble": [{"floor": "x" * 50, "x": 1, "y": 1, "name": "y" * 40}] * 8000}}
    with pytest.raises(card.CardDataError):
        card.accept(big)
    many = card.accept({"live": {"ble": [{"floor": "EG", "x": 1e9, "y": -1e9, "group": "evil"}] * 400}})
    assert len(many["live"]["ble"]) == card.MAX_BLE and many["live"]["ble"][0]["x"] == 200.0 and many["live"]["ble"][0]["group"] == "unknown"
    with pytest.raises(card.CardDataError):
        card.accept({"live": {"ble": [{"floor": "EG", "x": float("nan"), "y": 1}]}})


def test_card_js_is_served_and_the_bridge_has_the_card_commands():
    init = (CC / "__init__.py").read_text(encoding="utf-8")
    assert "bifrost_bridge/card_publish" in init and "bifrost_bridge/card_subscribe" in init and "add_extra_js_url" in init
    js = CC / "frontend" / "bifrost-floor-card.js"
    assert js.exists()
    src = js.read_text(encoding="utf-8")
    assert 'CARD_TAG = "bifrost-floor-card"' in src and "customElements.define(CARD_TAG, BifrostFloorCard)" in src and "bifrost_bridge/card_subscribe" in src
    no_ns = src.replace('xmlns="http://www.w3.org/2000/svg"', "")
    assert "fonts.googleapis" not in src and "http://" not in no_ns and "https://" not in no_ns and "eval(" not in src and "new Function" not in src
    manifest = json.loads((CC / "manifest.json").read_text(encoding="utf-8"))
    assert "frontend" in manifest["dependencies"] and "http" in manifest["dependencies"]


# --- 0.27.2: every door and window has its own width ------------------------------------------
def test_width_per_door_and_window_with_defaults():
    marks = [
        {"kind": "door", "x": 4, "y": 2},
        {"kind": "window", "x": 2, "y": 0},
        {"kind": "door", "x": 4, "y": 3, "contact": "garage_door"},
        {"kind": "door", "x": 4, "y": 1, "opening": "gate"},
        {"kind": "door", "x": 4, "y": 1.5, "opening": "double"},
        {"kind": "window", "x": 3, "y": 0, "len": 2.35},
    ]
    _, m = housemap.validate_map(body(marks=marks), FLOORS)
    assert [housemap.mark_len(x) for x in m["marks"]] == [0.9, 1.2, 2.5, 2.5, 1.6, 2.35]
    assert "len" not in m["marks"][0] and m["marks"][5]["len"] == 2.35
    for bad in (0.39, 6.01, "1", True):
        with pytest.raises(ValueError):
            housemap.validate_map(body(marks=[{"kind": "window", "x": 2, "y": 0, "len": bad}]), FLOORS)
    p = cardfeed.map_payload([{"name": "Erdgeschoss", "level": 0, "map": m}], None, NOW)
    assert [x["len"] for x in p["floors"][0]["marks"]] == [0.9, 1.2, 2.5, 2.5, 1.6, 2.35]
    assert [x["len"] for x in card.clean_map(p)["floors"][0]["marks"]] == [0.9, 1.2, 2.5, 2.5, 1.6, 2.35]
    assert card.clean_map({"floors": [{"name": "x", "w": 5, "h": 5, "marks": [{"kind": "door", "x": 1, "y": 1, "len": 50}]}]})["floors"][0]["marks"][0]["len"] == 6.0


def test_width_is_used_by_every_map():
    html = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
    assert "function hmMarkLen(" in html and 'id="peMarkLen"' in html and "hmMarkLen(p),base=hmMarkBase(c,p),sc=L*k/base" in html  # 0.34: windows keep their depth
    for key in ("pe_door_len", "pe_win_len", "pe_len_hint", "pe_len_bad"):
        assert html.count(key + ":") == 2  # German and English
    js = (CC / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")
    assert "len: num(m.len, 0.4, 6, defLen(m))" in js and 'm.contact === "garage_door" || m.opening === "gate") ? 2.5' in js


# --- 0.27.2: a blind belongs to its window -------------------------------------------------------
def test_window_cover_field_is_checked():
    _, m = housemap.validate_map(body(marks=[{"kind": "window", "x": 2, "y": 0, "cover": "cover.rollladen_kueche"}]), FLOORS)
    assert m["marks"][0]["cover"] == "cover.rollladen_kueche"
    for bad in ("light.kueche", "cover.<x>", 5):
        with pytest.raises(ValueError):
            housemap.validate_map(body(marks=[{"kind": "window", "x": 2, "y": 0, "cover": bad}]), FLOORS)
    p = cardfeed.map_payload([{"name": "Erdgeschoss", "level": 0, "map": m}], None, NOW)
    assert card.clean_map(p)["floors"][0]["marks"][0]["cover"] == "cover.rollladen_kueche"
    with pytest.raises(card.CardDataError):
        card.clean_map({"floors": [{"name": "x", "w": 5, "h": 5, "marks": [{"kind": "window", "x": 1, "y": 1, "cover": "switch.x"}]}]})


def test_covers_link_by_name_in_the_same_area():
    assert housemap.norm_name("Fenster Küche") == housemap.norm_name("Rollladen Küche") == housemap.norm_name("Küche Fensterkontakt") == "kueche"
    m = {
        "rooms": [{"area": "Küche", "rects": [[0, 0, 4, 4]]}, {"area": "Wohnen", "rects": [[4, 0, 6, 4]]}],
        "marks": [
            {"kind": "window", "x": 2, "y": 0, "entity_id": "binary_sensor.fenster_kueche"},
            {"kind": "window", "x": 6, "y": 0, "entity_id": "binary_sensor.fenster_wohnen"},
        ],
    }
    names = {"binary_sensor.fenster_kueche": "Fenster Küche", "binary_sensor.fenster_wohnen": "Fenster Wohnen"}
    covers = [{"id": "cover.rollladen_kueche", "name": "Rollladen Küche", "area": "Küche"}, {"id": "cover.rollladen_wohnen", "name": "Rollladen Wohnen", "area": "Bad"}]
    links = housemap.link_covers(m, covers, names, {})
    assert links == [{"cover": "cover.rollladen_kueche", "mark": "binary_sensor.fenster_kueche"}]
    assert "cover" not in m["marks"][1]  # same name, but another area
    assert housemap.link_covers(m, covers, names, {}) == []  # nothing twice


def test_old_blind_devices_move_onto_the_nearest_window():
    m = {
        "rooms": [{"area": "Küche", "rects": [[0, 0, 4, 4]]}, {"area": "Wohnen", "rects": [[4, 0, 6, 4]]}],
        "marks": [{"kind": "window", "x": 2, "y": 0}, {"kind": "window", "x": 4.6, "y": 0}],
        "devices": [
            {"id": "cover.a", "kind": "sensor", "x": 2.4, "y": 0.3},
            {"id": "cover.b", "kind": "sensor", "x": 8, "y": 3},  # no window within 1 m: stays a device
            {"id": "binary_sensor.motion", "kind": "sensor", "x": 1, "y": 1},
        ],
    }
    attached, kept = housemap.attach_cover_devices(m, {"cover.a", "cover.b"})
    assert attached == ["cover.a"] and kept == ["cover.b"]
    assert m["marks"][0]["cover"] == "cover.a" and "cover" not in m["marks"][1]
    assert [d["id"] for d in m["devices"]] == ["cover.b", "binary_sensor.motion"]


def test_service_moves_blinds_to_windows_and_shows_devices_in_their_room(tmp_path, monkeypatch):
    from demo import build

    svc = build(str(tmp_path / "h.db"))
    v = svc.live_view()
    floor = next(f for f in v["floors"] if len(f["areas"]) >= 2)
    a1, a2 = floor["areas"][0]["name"], floor["areas"][1]["name"]
    # 0.28 (maintainer): nothing is placed by itself any more – the devices wait in "Not placed yet"
    assert not any(d.get("auto") for lay in v["layouts"].values() for d in lay["map"]["devices"])
    assert v["placeable"]["sensors"] or v["placeable"]["lights"]
    monkeypatch.setattr(svc, "_covers", lambda: [{"id": "cover.rollladen_a", "name": "Rollladen A", "area": a1}, {"id": "cover.b", "name": "Storen B", "area": a2}])
    monkeypatch.setattr(svc, "_contacts", lambda: [{"id": "binary_sensor.fenster_b", "area": a2, "contact": "window", "name": "Fenster B"}])
    svc.set_map(
        {
            "floor": floor["name"],
            "w": 10,
            "h": 8,
            "rooms": [{"area": a1, "rects": [[0, 0, 4, 4]]}, {"area": a2, "rects": [[4, 0, 6, 4]]}],
            "marks": [{"kind": "window", "x": 2, "y": 0}, {"kind": "window", "x": 7, "y": 0, "entity_id": "binary_sensor.fenster_b"}],
            "devices": [{"id": "cover.rollladen_a", "kind": "sensor", "x": 2.2, "y": 0.4}],
        }
    )
    assert svc.migrate_covers(floor["name"]) is True
    m = svc._maps()[floor["name"]]
    assert [mk.get("cover") for mk in m["marks"]] == ["cover.rollladen_a", "cover.b"]
    assert not [d for d in m["devices"] if d["id"].startswith("cover.")]
    assert svc.migrate_covers(floor["name"]) is False  # nothing new: no new version


# --- 0.27.3: room names on the floor or wall, only lights that are on -----------------------------
def test_room_names_are_text_on_the_floor_of_the_live_map():
    html = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
    assert "function hmFloorName(" in html and "labels+=hmFloorName(r,k,+u,hmObstacles(d,fl,m,k),hmStatus(d,ar,r),act);" in html  # 0.45: + status line; 0.51: zones get a chip
    assert ".hmfloorname{" in html and "function hmObstacles(" in html  # faint text, no chip, never under an icon


def test_card_has_lights_on_only_and_room_names_without_chips():
    js = (CC / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")
    assert "on_only" in js
