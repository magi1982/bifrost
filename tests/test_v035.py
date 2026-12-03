"""0.35: windows like doors, stairs round a corner, glow per lamp, things on the map, map colours, one scale, the card."""

import importlib
import sys
import types
from datetime import UTC, datetime
from pathlib import Path

import pytest

from bifrost_app import cardfeed, housemap
from bifrost_app import house3d as h3
from bifrost_app.blehub import BleHub
from bifrost_app.store import Store

ROOT = Path(__file__).resolve().parent.parent
CC = ROOT / "custom_components" / "bifrost_bridge"
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
CARD = (CC / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")
_pkg = types.ModuleType("bbridge")
_pkg.__path__ = [str(CC)]
sys.modules.setdefault("bbridge", _pkg)
card = importlib.import_module("bbridge.card")

FLOORS = {"Ground": ["Kitchen", "Living", "Hall"], "Upper": ["Bedroom", "Landing"]}


def body(floor="Ground", **kw):
    b = {
        "floor": floor,
        "w": 12,
        "h": 8,
        "rooms": [{"area": "Kitchen", "rects": [[0, 0, 4, 4]]}, {"area": "Living", "rects": [[4, 0, 8, 4]]}, {"area": "Hall", "rects": [[0, 4, 12, 4]]}],
    }
    if floor == "Upper":
        b["rooms"] = [{"area": "Bedroom", "rects": [[0, 0, 6, 4]]}, {"area": "Landing", "rects": [[6, 0, 6, 4]]}]
    b.update(kw)
    return b


# --- 1 + 2 · windows open like doors; a window without a sensor only shows its blind -----------------------
def test_window_opening_types_and_sides():
    marks = [
        {"kind": "window", "x": 2, "y": 0, "opening": "tilt_turn", "hinge": "right", "swing": "in", "len": 1.2},
        {"kind": "window", "x": 6, "y": 0, "opening": "tilt", "cover": "cover.living_blind", "side": "a"},
        {"kind": "door", "x": 6, "y": 4, "entity_id": "binary_sensor.front_door", "role": "entrance", "side": "b"},
    ]
    _, m = housemap.validate_map(body(marks=marks), FLOORS)
    assert m["marks"][0]["opening"] == "tilt_turn" and m["marks"][1] == {"kind": "window", "x": 6.0, "y": 0.0, "opening": "tilt", "side": "a", "cover": "cover.living_blind"}
    assert m["marks"][2]["role"] == "entrance" and m["marks"][2]["side"] == "b"
    for bad in ({"kind": "door", "opening": "tilt"}, {"kind": "window", "opening": "gate"}, {"kind": "window", "side": "c"}, {"kind": "door", "role": "garage"}):
        with pytest.raises(ValueError):
            housemap.validate_map(body(marks=[{"x": 2, "y": 0, **bad}]), FLOORS)
    # the card checks the same words
    out = card.accept({"map": {"floors": [{"name": "Ground", "w": 12, "h": 8, "rooms": [], "marks": marks}]}})["map"]["floors"][0]["marks"]
    assert out[0]["opening"] == "tilt_turn" and out[1]["opening"] == "tilt" and out[1]["side"] == "a" and "role" not in out[2]


def test_editor_offers_window_types_and_the_nosensor_hint():
    for key in ("pe_win_tilt_turn", "pe_win_tilt", "pe_win_slide", "pe_win_nosensor", "pe_role_learned", "pe_side_out"):
        assert key + ':"' in HTML
    assert "function hmWinShape(p,open)" in HTML and 'hmDoorPicker(mk)+\'<label class="hmsize pe-wide">' in HTML


# --- 3 · cupboards ----------------------------------------------------------------------------------------
def test_new_cupboards():
    furn = [{"kind": k, "r": [1, 1, 1, 0.4]} for k in ("sideboard", "shelf", "cupboard")]
    _, m = housemap.validate_map(body(furniture=furn), FLOORS)
    assert [f["kind"] for f in m["furniture"]] == ["sideboard", "shelf", "cupboard"]
    assert [f["kind"] for f in card.accept({"map": {"floors": [{"name": "G", "w": 5, "h": 5, "rooms": [], "furniture": furn}]}})["map"]["floors"][0]["furniture"]] == ["sideboard", "shelf", "cupboard"]
    assert "sideboard: 0.8, shelf: 1.9, cupboard: F.wh / 0.42" in CARD and "fu_cupboard:" in HTML


# --- 4 + 17 · stairs round a corner, linked stairs, floors by their outer walls -------------------------------
def test_stair_info_is_checked_and_kept():
    info = [{"dir": "up", "to": "Upper", "link": True, "path": [[8, 4.5], [10, 4.5], [10, 7]], "w": 1.1}]
    _, m = housemap.validate_map(body(stairs=[[8, 4, 3, 3.5]], stair_info=info), FLOORS)
    assert m["stair_info"] == info
    assert housemap.clean(m, FLOORS["Ground"])["stair_info"] == info
    _, plain = housemap.validate_map(body(stairs=[[8, 4, 3, 3.5]]), FLOORS)
    assert "stair_info" not in plain  # nothing marked: nothing stored
    for bad in ([{"dir": "sideways"}], [{"to": "Moon"}], [{"link": "yes"}], [{"path": [[1, 1]]}], [{"w": 9}], [{}, {}]):
        with pytest.raises(ValueError):
            housemap.validate_map(body(stairs=[[8, 4, 3, 3.5]], stair_info=bad), FLOORS)


def test_suggestion_uses_outer_walls_unless_a_stair_connects():
    ground = {**body(), "stairs": [[1, 5, 2, 2]]}
    upper = {**body("Upper"), "stairs": [[9, 1, 2, 2]], "align": {"turn": 0, "dx": 1.5, "dy": 2.0}}
    maps, levels = {"Ground": ground, "Upper": upper}, {"Ground": 0, "Upper": 1}
    sug = h3.suggest_align(maps, levels, "Upper")
    assert sug["by"] == "outline" and sug["dev_m"] < 0.05  # two separate stairs: the outer walls decide
    assert h3.stairs_offset(maps, levels, "Upper") is None  # no warning for stairs that do not connect
    linked = {**upper, "stair_info": [{"link": True}]}
    maps2 = {"Ground": ground, "Upper": linked}
    assert h3.suggest_align(maps2, levels, "Upper")["by"] == "stairs" and h3.stairs_offset(maps2, levels, "Upper") is not None
    assert h3.linked_stairs(linked) == [[9, 1, 2, 2]] and h3.linked_stairs(upper) == [[9, 1, 2, 2]]


def test_editor_has_stairs_round_a_corner_and_floor_drag():
    for fn in ("function stairPath(q,shape,dir,side)", "function stairSync(m)", "function peAlignDrag(m,bm,o,dx,dy)", "stair_info:stairSync(m)"):
        assert fn in HTML
    assert 'drag.mode==="afloor"' in HTML and "pe_stairs_free" in HTML
    assert "function stairSVG(q, si, pr, c, F)" in CARD


# --- 5 · map colours --------------------------------------------------------------------------------------------
def test_map_colours_are_validated():
    cols = housemap.validate_colors({"light": {"walls": "#123456"}, "dark": {"glow": "#FFBF66"}})
    assert cols == {"light": {"walls": "#123456"}, "dark": {"glow": "#ffbf66"}}
    for bad in ({"light": {"walls": "red"}}, {"light": {"roof": "#123456"}}, {"dark": []}, "x"):
        with pytest.raises(ValueError):
            housemap.validate_colors(bad)
    payload = cardfeed.map_payload([], None, datetime(2026, 12, 2, tzinfo=UTC), cols)
    assert payload["colors"] == cols
    assert "colors" not in cardfeed.map_payload([], None, datetime(2026, 12, 2, tzinfo=UTC), {"light": {}, "dark": {}})
    clean = card.accept({"map": {"floors": [], "colors": {"light": {"walls": "#123456", "evil": "#000000"}, "dark": {"glow": "url(x)"}}}})["map"]
    assert clean["colors"] == {"light": {"walls": "#123456"}, "dark": {}}
    assert "function mapColorCard(d,inSheet)" in HTML and 'api("api/map/colors",{preset:M.preset,own:M.own})' in HTML  # 0.40: preset + own colours


def test_map_colours_are_stored(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "c.db"))
    assert svc.map_colors()["preset"] == "white"  # 0.40: a new house starts with the "white" preset
    svc.set_map_colors({"preset": "neon", "light": {"stairs": "#b44dff"}, "dark": {}})
    assert svc.map_colors()["light"]["stairs"] == "#b44dff"
    assert svc.card_map()["colors"]["light"]["stairs"] == "#b44dff"


# --- 6 + 19a · same scale, real wall height -----------------------------------------------------------------------
def test_card_gets_wall_height_and_uses_one_scale():
    floors = [{"name": "Ground", "level": 0, "map": {"w": 10, "h": 8, "rooms": [], "height_m": 2.7, "stair_info": [{"link": True}], "stairs": [[1, 1, 2, 2]]}}]
    f0 = cardfeed.map_payload(floors, None, datetime(2026, 12, 2, tzinfo=UTC))["floors"][0]
    assert f0["height_m"] == 2.7 and f0["stair_info"] == [{"link": True}]
    out = card.accept({"map": {"floors": [{"name": "G", "w": 5, "h": 5, "rooms": [], "height_m": 12, "stairs": [[1, 1, 2, 2]], "stair_info": [{"link": True, "path": [[1, 1], [3, 1]], "evil": 1}]}]}})
    fl = out["map"]["floors"][0]
    assert fl["height_m"] == 8.0 and fl["stair_info"] == [{"link": True, "path": [[1.0, 1.0], [3.0, 1.0]]}]
    assert '["sameScale", "grid", "calm", true]' in CARD and "L.sameScale && X.floors.length > 1" in CARD
    assert "f.wh = clamp(fd.height || 2.5, 1.8, 8) * 0.42;" in CARD  # 0.48: 3D stairs are drawn in the depth order


# --- 7 + 16 · lamp type in the popup, glow per lamp ---------------------------------------------------------------
def test_glow_per_lamp():
    devs = [{"id": "light.floor_lamp", "kind": "sensor", "x": 2, "y": 2, "lamp": "floor", "glow_r": 2.4, "glow_p": 140}]
    strips = [{"id": "light.strip", "pts": [[1, 1], [3, 1]], "glow_r": 1, "glow_p": 50}]
    _, m = housemap.validate_map(body(devices=devs, strips=strips), FLOORS)
    assert m["devices"][0]["glow_r"] == 2.4 and m["devices"][0]["glow_p"] == 140 and m["strips"][0]["glow_p"] == 50
    for bad in ({"glow_r": 0.1}, {"glow_r": 9}, {"glow_p": 5}, {"glow_p": 300}):
        with pytest.raises(ValueError):
            housemap.validate_map(body(devices=[{**devs[0], **bad}]), FLOORS)
    out = card.accept({"map": {"floors": [{"name": "G", "w": 5, "h": 5, "rooms": [], "devices": devs, "strips": strips}]}})["map"]["floors"][0]
    assert out["devices"][0]["glow_r"] == 2.4 and out["devices"][0]["glow_p"] == 140 and out["strips"][0]["glow_r"] == 1.0
    assert "function peGlowRow(v,kind)" in HTML and "X.wallGlow.push" in CARD and 'tx("lampKind"' in CARD


# --- 9 + 13 + 15 · values under the room name, no Bluetooth groups, no blind symbol ---------------------------------
def test_card_values_under_the_name_and_no_groups():
    assert "const vline = (r, o, u, d, off, fs) =>" in CARD and 'tx("bleN", { n: bl.length })' in CARD
    assert "function bleGroups" not in CARD and 'devicesN", { n: g.length }), c.violet' not in CARD
    assert '["unknownBle", "bt", "calm", false]' in CARD
    assert 'h += disc(cen[0], cen[1], 10, c.violet, "blind")' not in CARD  # no blind symbol at the window
    assert 'Math.round(b * 100) + " %"' in CARD  # light level under its lamp


# --- 10 + 18 · editor zoom and the "More" sheet --------------------------------------------------------------------
def test_editor_zoom_and_more_without_doubles():
    assert "z=Math.round(clamp(z,1,8)*100)/100" in HTML and 'hmPref("peWheelScroll","0")==="1"' in HTML
    more = HTML[HTML.index('if(E.sheet==="more"){var it=') :]
    more = more[: more.index("];")]
    for gone in ('["zone",', '["outside",', '["stairs",', '["hull",', '["plan",', '["walls",', '["erase",', '["size",', '["align",'):
        assert gone not in more
    for kept in ('["suggest",', '["versions",'):  # 0.43: size and floor position are in step 1 "Floors & size"
        assert kept in more


# --- 11 + 12 + 19b · everything placeable, reasons, things ----------------------------------------------------------
def test_things_are_placeable_and_validated():
    devs = [{"id": "media_player.living_tv", "kind": "thing", "x": 2, "y": 2}, {"id": "climate.living", "kind": "thing", "x": 3, "y": 2}]
    _, m = housemap.validate_map(body(devices=devs), FLOORS)
    assert [d["kind"] for d in m["devices"]] == ["thing", "thing"]
    with pytest.raises(ValueError, match="thing"):
        housemap.validate_map(body(devices=[{"id": "binary_sensor.motion", "kind": "thing", "x": 1, "y": 1}]), FLOORS)
    assert card.accept({"map": {"floors": [{"name": "G", "w": 5, "h": 5, "rooms": [], "devices": devs}]}})["map"]["floors"][0]["devices"][0]["kind"] == "thing"


def test_placeable_lists_every_light_and_the_things(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "p.db"))
    d = svc.live_view()
    p = d["placeable"]
    ids = {x["id"] for x in p["lights"]}
    assert "light.reading_lamp" in ids  # no HA area and not used by Bifrost – still placeable
    things = {x["id"]: x for x in p["things"]}
    assert things["media_player.living_tv"]["kind"] == "tv" and things["media_player.kitchen_echo"]["kind"] == "alexa"
    assert things["switch.garden_plug"]["kind"] == "plug" and things["climate.living_thermostat"]["group"] == "climate"
    assert "media_player.living_tv" in d["devinfo"]
    assert "function peTodo(d,fl,m,E)" in HTML and "pe_why_placed" in HTML and "pe_gw_unplaced" in HTML


# --- 14 · only placed and moving Bluetooth devices on the maps ------------------------------------------------------
def test_only_moving_or_placed_devices_reach_the_card():
    rows = [
        {"pos": {"floor": "G", "x": 1, "y": 1}, "moving": True, "icon": "tag", "label": "Tag"},
        {"pos": {"floor": "G", "x": 2, "y": 1}, "moving": False, "icon": "tv", "label": "TV"},
        {"pos": {"floor": "G", "x": 3, "y": 1}, "moving": False, "room_src": "placed", "icon": "speaker", "label": "Speaker"},
    ]
    live = cardfeed.live_payload([], rows, {}, datetime(2026, 12, 2, tzinfo=UTC))
    assert [b["name"] for b in live["ble"]] == ["Tag", "Speaker"]
    assert "function bleShown(r)" in HTML and "||!bleShown(r))return;" in HTML


def test_rows_say_whether_a_device_moves():
    hub = BleHub(Store(":memory:"))
    hub.tracker.ingest([{"address": "AA:BB:CC:DD:EE:01", "source": "AA:00:00:00:00:01", "rssi": -60, "name": "JBL Flip 6", "manufacturer_data": {"87": "00"}}], now=10)
    row = hub.positions({}, [], {}, {}, now=11)[0]
    assert row["moving"] is False  # a speaker that stays on one spot
    hub.rooms_seen[row["key"]] = {"Kitchen", "Living"}
    assert hub.positions({}, [], {}, {}, now=12)[0]["moving"] is True  # seen in two rooms: it moves


# --- 19c · the door role from the map is the owner's answer ---------------------------------------------------------
def test_door_role_from_the_map(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "r.db"))
    mk = {"entity_id": "binary_sensor.terrace_door", "role": "inside_only"}
    svc._map_roles({"marks": [mk]})  # noqa: SLF001
    stored = {o["door"]: o["role"] for o in svc.store.list_objs("door_role")}
    assert stored["binary_sensor.terrace_door"] == "inside_only"


# --- 0.35.1 · resize handles keep their size at every zoom ---------------------------------------------------------
def test_handles_scale_with_the_screen():
    assert 'scale(var(--u))"><rect class="hmhandle h-' in HTML and 'scale(var(--u))"><circle class="hmsp"' in HTML
    assert "x=\"'+(h[1]-7)+'\"" not in HTML
    gui = (ROOT / "tools" / "gui_check.py").read_text(encoding="utf-8")
    assert ".hmhandle, svg.hmsvg .hmsp" in gui


# --- 0.35.2 · the list stays after a drop, full names; windows open into the house and keep their frame -------------
def test_tray_keeps_its_place_and_shows_full_names():
    assert "if(fromTray){E.lastPlaced=id;E.backTray=" in HTML and "E.sideScroll" in HTML  # 0.36.1: the menu opens, the list waits
    assert 'class="pe-eid"' in HTML and "#peTray .pe-chips{display:grid" in HTML and "pe_placed_ok:" in HTML


def test_windows_open_into_the_house_and_keep_their_frame():
    assert "function hmInSide(m,p,rot)" in HTML and "hmDoorFlip(p,ws)" in HTML and "hmDoorFlip(p,-hmInSide(m,p,rot))" in HTML
    shape = HTML[HTML.index("function hmWinShape(p,open)") :]
    shape = shape[: shape.index("function hmWinPrev")]
    assert shape.count("return frame") >= 4  # every open state keeps the frame in the wall
    assert 'if (m.swing === "out") m = Object.assign({}, m, { n: [-m.n[0], -m.n[1]] });' in CARD


def test_map_colours_also_in_the_editor():
    assert '["colors","palette","mc_title","sheet3"]' in HTML and 'E.sheet==="colors"' in HTML and "mapColorCard(d,true)" in HTML


def test_door_or_window_and_its_sensor_are_chosen_on_the_map(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "o.db"))
    ops = {o["id"]: o for o in svc.live_view()["placeable"]["openings"]}
    assert "binary_sensor.front_door" in ops and "binary_sensor.living_window_garden" in ops
    assert "function peMarkRow(d,E,m,mk)" in HTML and 'id="peMarkSensor"' in HTML and "data-pemkind" in HTML
    assert "  if(E.sel){var si=hmSelInfo" in HTML  # the properties show in every tool, also right after drawing a door


def test_floor_length_windows():
    _, m = housemap.validate_map(body(marks=[{"kind": "window", "x": 2, "y": 0, "tall": True}]), FLOORS)
    assert m["marks"][0]["tall"] is True
    for bad in ({"kind": "door", "tall": True}, {"kind": "window", "tall": "yes"}):
        with pytest.raises(ValueError):
            housemap.validate_map(body(marks=[{"x": 2, "y": 0, **bad}]), FLOORS)
    out = card.accept({"map": {"floors": [{"name": "G", "w": 5, "h": 5, "rooms": [], "marks": [{"kind": "window", "x": 1, "y": 0, "tall": True}]}]}})
    assert out["map"]["floors"][0]["marks"][0]["tall"] is True
    assert 'id="peWinTall"' in HTML and "z0 = m.tall ? 0.02 : 0.35" in CARD


def test_arrow_keys_move_everything_and_the_pane_follows_the_kind():
    assert "E._nudge=function(dir)" in HTML and 'if(s2.t==="l")' in HTML and '["s","h","z"].indexOf(s2.t)>=0' in HTML
    assert HTML.count("peNudgeRow()") >= 3  # the pane, furniture and LED strips
    assert "pe_garage_hint:" in HTML and 'class="pe-seg pe-kindsw"' in HTML


def test_long_choice_lists_get_a_search_field():
    # 0.36.6: the search sits at the top of the opened list (no field above it any more)
    assert 'class="inp combo-q"' in HTML and "sel.options.length<=8" in HTML


def test_room_values_are_chosen_by_the_owner(tmp_path):
    rooms = [{"area": "Kitchen", "rects": [[0, 0, 4, 4]], "temp": "sensor.room_temp", "hum": "sensor.room_hum", "values": ["sensor.redox", "sensor.redox"]}]
    _, m = housemap.validate_map(body(rooms=rooms), FLOORS)
    r = m["rooms"][0]
    assert r["temp"] == "sensor.room_temp" and r["hum"] == "sensor.room_hum" and r["values"] == ["sensor.redox"]
    for bad in ({"temp": "light.x"}, {"values": ["sensor.a"] * 7}, {"values": "sensor.a"}):
        with pytest.raises(ValueError):
            housemap.validate_map(body(rooms=[{**rooms[0], **bad}]), FLOORS)
    f0 = cardfeed.map_payload([{"name": "Ground", "level": 0, "map": m}], None, datetime(2026, 12, 2, tzinfo=UTC))["floors"][0]
    assert f0["rooms"][0]["temp"] == "sensor.room_temp" and f0["rooms"][0]["values"] == ["sensor.redox"]
    assert card.clean_map({"floors": [f0]})["floors"][0]["rooms"][0]["hum"] == "sensor.room_hum"
    from demo import build

    vals = {v["id"]: v for v in build(str(tmp_path / "v.db")).live_view()["placeable"]["values"]}
    assert vals["sensor.bath_humidity"]["dc"] == "humidity" and vals["sensor.hot_water_out"]["unit"] == "°C"
    assert "function peRoomValues(d,ro)" in HTML and 'id="peRValAdd"' in HTML or "peRValAdd" in HTML
    assert "if (eid === pk.temp)" in CARD and "&& !pk.temp" in CARD


def test_a_floor_can_be_a_little_bigger_or_smaller_in_the_house():
    assert housemap.validate_align({"turn": 0, "dx": 0, "dy": 0, "scale": 1.02})["scale"] == 1.02
    assert "scale" not in housemap.validate_align({"turn": 0, "dx": 0, "dy": 0, "scale": 1})
    with pytest.raises(ValueError):
        housemap.validate_align({"turn": 0, "scale": 3})
    m = {**body(), "align": {"turn": 90, "dx": 1.0, "dy": -2.0, "scale": 1.04}}
    hx, hy, _ = h3.to_house(m, 3.0, 1.0)
    x, y = h3.from_house(m, hx, hy)
    assert abs(x - 3.0) < 1e-9 and abs(y - 1.0) < 1e-9
    plain = h3.to_house({**m, "align": {"turn": 90, "dx": 1.0, "dy": -2.0}}, 3.0, 1.0)
    assert abs(hx - plain[0]) + abs(hy - plain[1]) > 0.05  # the size changes the house position, not the plan
    out = card.accept({"map": {"floors": [{"name": "G", "w": 5, "h": 5, "rooms": [], "align": {"turn": 0, "dx": 0, "dy": 0, "scale": 0.97}}]}})
    assert out["map"]["floors"][0]["align"]["scale"] == 0.97
    assert "data-pealign" in HTML and ".pe-align>svg{" in HTML and "sx = al.sx || 1" in CARD


def test_a_spot_becomes_several_spots_of_one_light():
    assert 'id="pe2spots"' in HTML and 'style:"spots"' in HTML and "pe_spots_many_hint:" in HTML
