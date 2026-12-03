"""0.36: corner sofa, pergola with louvred roof and side blinds, values at pool and jacuzzi."""

import importlib
import sys
import types
from pathlib import Path

import pytest

from bifrost_app import housemap

ROOT = Path(__file__).resolve().parent.parent
CC = ROOT / "custom_components" / "bifrost_bridge"
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
CARD = (CC / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")
_pkg = types.ModuleType("bbridge")
_pkg.__path__ = [str(CC)]
sys.modules.setdefault("bbridge", _pkg)
card = importlib.import_module("bbridge.card")

FLOORS = {"Ground": ["Living"]}


def body(furn):
    return {"floor": "Ground", "w": 20, "h": 12, "rooms": [{"area": "Living", "rects": [[0, 0, 10, 8]]}], "furniture": furn}


def test_corner_sofa():
    _, m = housemap.validate_map(body([{"kind": "sofa_corner", "r": [1, 1, 3, 2], "turn": 2, "depth": 0.95}]), FLOORS)
    assert m["furniture"][0] == {"kind": "sofa_corner", "r": [1.0, 1.0, 3.0, 2.0], "turn": 2, "depth": 0.95}
    for bad in ({"turn": 4}, {"turn": True}, {"depth": 3}):
        with pytest.raises(ValueError):
            housemap.validate_map(body([{"kind": "sofa_corner", "r": [1, 1, 3, 2], **bad}]), FLOORS)
    assert "function sofaL(q,turn,depth)" in HTML and "function sofaArms(q, turn, depth)" in CARD


def test_pergola_roof_and_sides():
    pg = {"kind": "pergola", "r": [12, 1, 4, 3], "roof": "cover.roof", "sides": {"left": "cover.left", "top": "cover.back"}, "height": 2.6}
    _, m = housemap.validate_map(body([pg]), FLOORS)
    assert m["furniture"][0]["sides"] == {"top": "cover.back", "left": "cover.left"} and m["furniture"][0]["roof"] == "cover.roof"
    for bad in ({"roof": "light.x"}, {"sides": {"front": "cover.a"}}, {"sides": {"left": "switch.a"}}, {"height": 9}):
        with pytest.raises(ValueError):
            housemap.validate_map(body([{**pg, **bad}]), FLOORS)
    out = card.accept({"map": {"floors": [{"name": "G", "w": 20, "h": 12, "rooms": [], "furniture": [{**pg, "sides": {"left": "cover.left", "evil": "cover.x"}}]}]}})
    f = out["map"]["floors"][0]["furniture"][0]
    assert f["sides"] == {"left": "cover.left"} and f["roof"] == "cover.roof" and f["height"] == 2.6
    assert "function pergolaSVG(u, pr, c, D, hit, rid)" in CARD and 'peCoverSel(d,"pePgRoof"' in HTML


def test_pool_values():
    pool = {"kind": "pool", "r": [12, 5, 6, 3], "values": ["cover.pool_cover", "sensor.pool_ph", "sensor.pool_redox", "sensor.pool_ph"]}
    _, m = housemap.validate_map(body([pool]), FLOORS)
    assert m["furniture"][0]["values"] == ["cover.pool_cover", "sensor.pool_ph", "sensor.pool_redox"]
    with pytest.raises(ValueError):
        housemap.validate_map(body([{**pool, "values": ["light.x"]}]), FLOORS)
    with pytest.raises(ValueError):
        housemap.validate_map(body([{**pool, "values": ["sensor.a"] * 7}]), FLOORS)
    out = card.accept({"map": {"floors": [{"name": "G", "w": 20, "h": 12, "rooms": [], "furniture": [pool]}]}})
    assert out["map"]["floors"][0]["furniture"][0]["values"][0] == "cover.pool_cover"
    assert 'id="peFValAdd"' in HTML and "D.fv[e]" in CARD and 'u0 === "mV" && x.v < 650' in CARD


def test_spots_are_small_lamp_discs():
    assert "if (on) h += spotSVG(q0[0], q0[1], col" in CARD  # 0.48: a spot is a cone with a pool
    assert 'scale(calc(var(--u) * .6))"><circle r="12"' in HTML


def test_any_lamp_can_be_cloned_and_the_menu_opens_after_a_drop():
    from bifrost_app import housemap as hm

    st = {"id": "light.ceiling", "pts": [[1, 1], [3, 1]], "style": "spots", "lamp": "ceiling"}
    _, m = hm.validate_map(body([]) | {"strips": [st]}, FLOORS)
    assert m["strips"][0]["lamp"] == "ceiling"
    with pytest.raises(ValueError):
        hm.validate_map(body([]) | {"strips": [{**st, "lamp": "lantern"}]}, FLOORS)
    out = card.accept({"map": {"floors": [{"name": "G", "w": 20, "h": 12, "rooms": [], "strips": [st]}]}})
    assert out["map"]["floors"][0]["strips"][0]["lamp"] == "ceiling"
    assert "pe_lamp_clone:" in HTML and 'if(kind!=="spot")st.lamp=kind;' in HTML
    assert 'id="peBackTray"' in HTML and "E.backTray={sheet:E.sheet" in HTML


def test_floor_width_and_length_measure_and_the_floor_above():
    from bifrost_app import house3d as h3

    al = housemap.validate_align({"turn": 0, "dx": 0, "dy": 0, "scale_x": 1.0549, "scale_y": 0.995})
    assert al["scale_x"] == 1.0549 and al["scale_y"] == 0.995  # four decimals – a measured factor is kept
    with pytest.raises(ValueError):
        housemap.validate_align({"turn": 0, "scale_x": 3})
    m = {**body([]), "align": {"turn": 90, "dx": 0.5, "dy": 1.0, "scale_x": 1.05, "scale_y": 0.97}}
    hx, hy, _ = h3.to_house(m, 4.0, 3.0)
    x, y = h3.from_house(m, hx, hy)
    assert abs(x - 4.0) < 1e-9 and abs(y - 3.0) < 1e-9
    out = card.accept({"map": {"floors": [{"name": "G", "w": 5, "h": 5, "rooms": [], "align": {"turn": 0, "scale_x": 1.0549}}]}})
    assert out["map"]["floors"][0]["align"]["scale_x"] == 1.0549
    assert "function peAlignMeasure()" in HTML and "function hmFloorAbove(d,F,fl)" in HTML and "data-pesee" in HTML
    assert "sx = al.sx || 1, sy = al.sy || 1" in CARD


def test_zoom_in_ten_percent_steps_and_colours_are_sent_at_once():
    assert "setZoom(Math.round(((E.zoom||1)+0.1)*10)/10)" in HTML and "this._zoomAt(step(0.1)" in CARD
    svc = (ROOT / "bifrost" / "app" / "bifrost_app" / "svc_card.py").read_text(encoding="utf-8")
    assert 'json.dumps([m["floors"], m.get("colors"), m.get("weather"), m.get("lang")]' in svc  # 0.51: + lang
    assert "data-mchex" in HTML and 'mc_free:"' in HTML


def test_card_design_is_finer_and_what_to_see_is_a_choice():
    for key in ("roomValues", "waterValues", "lampPct"):
        assert f'["{key}", ' in CARD and f"l_{key}:" in CARD
    assert "vector-effect:non-scaling-stroke" in CARD  # the same line width on every floor
    assert "if (pr.iso) topL += lt; else h += lt;" in CARD  # lamps above walls and doors in 3D
    assert "url(#${id}wg)" in CARD and "function wallSet(" in CARD  # wall gradient; 0.48: one solid wall body
    assert "X.noName.push(" in CARD  # room names keep off pool, jacuzzi and pergola


def test_single_walls_inside_rooms():
    from datetime import UTC, datetime

    from bifrost_app import cardfeed

    _, m = housemap.validate_map(body([]) | {"walls": [[2, 1, 2, 4.5]]}, FLOORS)
    assert m["walls"] == [[2.0, 1.0, 2.0, 4.5]] and housemap.clean(m, ["Living"])["walls"] == [[2.0, 1.0, 2.0, 4.5]]
    for bad in ([[1, 1, 1, 1.1]], [[1, 1, 50, 1]], [[1, 1, 2]], "x"):
        with pytest.raises(ValueError):
            housemap.validate_map(body([]) | {"walls": bad}, FLOORS)
    f0 = cardfeed.map_payload([{"name": "Ground", "level": 0, "map": m}], None, datetime(2026, 12, 2, tzinfo=UTC))["floors"][0]
    assert f0["walls"] == [[2.0, 1.0, 2.0, 4.5]]
    assert card.clean_map({"floors": [f0]})["floors"][0]["walls"] == [[2.0, 1.0, 2.0, 4.5]]
    assert '["iwall","edit","hmt"]' in HTML and "function hmIwallSvg(m,k,E)" in HTML and "walls:m.walls||[]" in HTML
    assert "...F.roomSegs, ...F.iw]" in CARD


def test_furniture_shapes_light_idle_day_night_and_colours():
    # one furniture description for the card and the app editor
    for src in (CARD, HTML):
        assert "function furnShapes(kind, r, back, wallH, ex)" in src
        for kind in ('kind === "sofa"', 'kind === "bed"', 'kind === "kitchen"', 'kind === "bath"', 'kind === "wc"'):
            assert kind in src
    assert "h += furnSVG(F, u, pr, c);" in CARD and "function furnDetailSvg(m,f,k)" in HTML
    # light on, nobody there: the room outline, the hint inside the room
    assert 'stroke-dasharray="7 5"' in CARD and 'tx("lightIdle"), c.alert, { left: right(p), within:' in CARD
    # day and night can be switched off
    assert '["dayNight", "moon", "calm", true]' in CARD and "L.dayNight" in CARD
    assert 'l_dayNight: "Tag und Nacht"' in CARD and 'l_dayNight: "Day and night"' in CARD
    # map colours for light and dark together
    assert 'id="mcBoth"' in HTML and "V4.mapColBoth!==false" in HTML
    assert 'mc_both:"Hell und dunkel gleich ändern"' in HTML and 'mc_both:"Change light and dark together"' in HTML


def test_plan_picture_only_in_the_editor():
    # 0.36.2: outside the editor a floor with a plan picture looks like every other floor
    assert "var plans=(E?(lay.plans||[]):[])" in HTML
    assert '(E&&(lay.plans||[]).length?" hasplan":"")' in HTML


def test_turned_sofa_keeps_its_back_on_a_long_side():
    for src in (CARD, HTML):
        assert "if (Array.isArray(back))" in src and 'kind === "bed" || kind === "wc" ? shortS' in src
    assert "return dist; /* 0.36.2" in CARD and "return d;}" in HTML


def test_drag_ghost_is_a_small_card():
    assert ".pe-ghost.row{width:auto!important;max-width:min(260px,70vw)" in HTML


def test_floor_position_drag_only_moves_the_floor_in_fine_steps():
    assert 'if(E.sheet==="align"&&!(E.measure&&E.measure.floor&&E.measure.on)){if(!E.see||!E.belowM){toast(t("pe_align_see_first"));return;}' in HTML
    assert "X=-dx*0.5*(al.scale_x||al.scale||1)" in HTML and "return Math.abs(v)<0.1;})" in HTML
    assert 'pe_align_see_first:"Blende zuerst' in HTML and 'pe_align_see_first:"Show the floor' in HTML


def test_magnet_on_the_see_through_floor_and_finer_grid():
    # 0.36.3: walls and stairs of the shown floor are magnets, on every side of a resize
    assert "function hmMagnet(m,r,resize,dir)" in HTML and "E.see&&E.belowM" in HTML
    assert "hmUntrn(m,P[0],P[1])" in HTML and "hmMagnet(m,drag.r,true,drag.dir)" in HTML
    assert '[[0.01,"1 cm"],[0.05,"5 cm"],[0.1,"10 cm"]' in HTML
    assert "peSeeRow(d,F,fl,E)+hmStepRow(E)" in HTML


def test_proxies_and_bluetooth_devices_look_and_list_apart():
    # 0.36.4: a proxy has a radio ring, a placed Bluetooth device its own symbol in its group colour
    assert 'if(kind==="gw")inner=\'<circle cy="\'+hd+\'" r="17" class="hmgwring"/>\'+inner;' in HTML  # 0.44: around the head
    assert "glyph:bb[1]" in HTML and 'return o.kind==="scanner"&&Math.hypot' in HTML
    assert '(P.ble||[]).map(function(x){return {id:x.id,name:x.name,area:x.area,category:"ble",thing:"ble"};})' in HTML
    assert 'pe_g_ble:"Bluetooth-Geräte"' in HTML and 'pe_g_ble:"Bluetooth devices"' in HTML
    svc = (ROOT / "bifrost" / "app" / "bifrost_app" / "svc_house.py").read_text(encoding="utf-8")
    assert '"icon": r.get("icon") or "bt",  # 0.36.4' in svc
    # the card: never the Bluetooth logo for a device, the ring for a proxy
    assert 'g0 += disc(p[0], p[1], 9, c.lime, "bt")' not in CARD and "a proxy has a radio ring" in CARD


def test_calibration_lists_only_placed_proxies():
    # 0.36.4: during calibration only Bluetooth proxies placed on a map are shown and counted
    from bifrost_app import blehub

    class _Store:
        def get_value(self, *_a, **_k):
            return None

        def set_value(self, *_a, **_k):
            return None

    hub = blehub.BleHub.__new__(blehub.BleHub)
    hub.cands = []
    hub.samples = []
    hub.labels = lambda _c: {"AA:AA:AA:AA:AA:01": {"name": "Proxy Office"}, "AA:AA:AA:AA:AA:02": {"name": "Relay"}}

    class _Cal:
        def status(self):
            return {"running": True, "live": {"AA:AA:AA:AA:AA:01": -61.0, "AA:AA:AA:AA:AA:02": -70.0}}

        def finish(self):
            return None

    hub.cal = _Cal()
    s = hub.cal_poll({"AA:AA:AA:AA:AA:01"})
    assert s["live"] == {"Proxy Office": -61.0}
    assert hub.cal_poll(None)["live"] == {"Proxy Office": -61.0, "Relay": -70.0}


def test_no_phone_person():
    # 0.36.4: "has no smartphone" – kept on save, and the person counts as set up
    from bifrost_app import people

    p = people.validate({"name": "Kid", "no_phone": True})
    assert p.no_phone is True
    keep = people.validate({"name": "Kid"}, existing=p)
    assert keep.no_phone is True
    assert people.validate({"name": "Kid", "no_phone": False}, existing=p).no_phone is False
    assert 'id="pf_nophone"' in HTML and 'no_phone:"Hat kein Smartphone"' in HTML and 'no_phone:"Has no smartphone"' in HTML
    brain = (ROOT / "bifrost" / "app" / "bifrost_app" / "brain.py").read_text(encoding="utf-8")
    assert "if p.sources or p.no_phone" in brain


def test_band_shows_time_of_every_change():
    # 0.51: the times sit under the bar of the new chart; close changes go to the next row – no text overlaps
    assert "function h24Rows(items,gap)" in HTML and "tRows=h24Rows(" in HTML


def test_pool_and_jacuzzi_heating_cover_and_screen():
    # 0.36.4: heating and cover of pool and jacuzzi, a projection screen with its projector – app and bridge alike
    furn = [
        {"kind": "pool", "r": [1, 1, 6, 3], "link": "binary_sensor.filter", "heat": "switch.pool_heat", "cover": "cover.pool_cover"},
        {"kind": "jacuzzi", "r": [8, 1, 2, 2], "heat": "climate.spa"},
        {"kind": "screen", "r": [1, 6, 2.4, 0.2], "link": "media_player.beamer", "throw": 3.5},
    ]
    _, m = housemap.validate_map(body([]) | {"furniture": furn}, FLOORS)
    pool, spa, scr = m["furniture"]
    assert pool["heat"] == "switch.pool_heat" and pool["cover"] == "cover.pool_cover" and pool["link"] == "binary_sensor.filter"
    assert spa["heat"] == "climate.spa" and scr["throw"] == 3.5 and scr["link"] == "media_player.beamer"
    for bad in ({"kind": "pool", "r": [1, 1, 6, 3], "heat": "light.x"}, {"kind": "pool", "r": [1, 1, 6, 3], "cover": "sensor.x"}, {"kind": "screen", "r": [1, 6, 2.4, 0.2], "throw": 20}):
        with pytest.raises(ValueError):
            housemap.validate_map(body([]) | {"furniture": [bad]}, FLOORS)
    out = []
    for fu in furn:
        item = {"kind": fu["kind"]}
        card._furn_extra(fu, item)
        out.append(item)
    assert out[0]["heat"] == "switch.pool_heat" and out[0]["cover"] == "cover.pool_cover" and out[2]["throw"] == 3.5
    for src in (CARD, HTML):
        assert 'kind === "screen"' in src and "function furnProj(r, b, thr)" in src
    assert "function waterFx(u, q, z, P, run, t, c)" in CARD and "a few air bubbles" in CARD and "jets in the long wall" in CARD
    assert 'data-pewater="' in HTML and 'id="peThrow"' in HTML and "screen:[2.4,0.2]" in HTML


def test_card_daytime_mode_motion_glow_window_frame():
    assert '["daytime", "cDaytime", ICO.daytime]' in CARD and "function daylight(hass, wc)" in CARD and '"auto", "light", "dark", "daytime"' in CARD
    assert "/fog|mist|haze/" in CARD  # fog: darker and a haze
    assert "no green room edge" in CARD and 'r.outl.forEach(g => { h += line(at(g[0], g[1]), at(g[2], g[3]), `stroke="${c.motionc}"' not in CARD
    assert "the frame in the wall stays" in CARD and "the window is a real gap in the wall" in CARD  # 0.47.1: gap + jambs
    assert "function mcPreview(o,s0,cur,key" in HTML  # map colours: a small map shows what changes


def test_people_do_not_push_labels_and_doors_without_sensor_are_passages():
    assert "people walk through the house – they never push room names" in CARD and "X.occ.length = Math.min(X.occ.length, occN)" in CARD
    assert '["doorPass", "door", "open", true]' in CARD and 'l_doorPass: "Türen ohne Sensor offen zeigen"' in CARD and 'l_doorPass: "Show doors without a sensor open"' in CARD
    assert 'isDoor && !m.eid && L.doorPass && m.k !== "gate"' in CARD


def test_daylight_for_the_app_and_vistapool_entities():
    from bifrost_app.service import daylight

    sun = {"sun.sun": {"state": "above_horizon", "attributes": {"elevation": 30}}}
    assert daylight({}) is None and daylight(sun) == 1.0
    assert daylight(sun | {"weather.home": {"state": "fog"}}) == 0.6
    assert daylight({"sun.sun": {"state": "below_horizon", "attributes": {"elevation": -12}}}) == 0.0
    # the app: a fourth design "time of day" that asks the server for the daylight
    assert 'var modes=["auto","light","dark","daytime"]' in HTML and "window.BF_DAY<0.45" in HTML and 'theme_daytime:"Tageszeit"' in HTML
    # Vistapool: a select or a status / power sensor may be the pump or the heater
    _, m = housemap.validate_map(body([]) | {"furniture": [{"kind": "pool", "r": [1, 1, 6, 3], "link": "select.vistapool_filtration", "heat": "sensor.vistapool_heating"}]}, FLOORS)
    assert m["furniture"][0]["link"] == "select.vistapool_filtration" and m["furniture"][0]["heat"] == "sensor.vistapool_heating"
    assert "function wetOn(x)" in CARD and "return v > 5;" in CARD
    svc = (ROOT / "bifrost" / "app" / "bifrost_app" / "svc_house.py").read_text(encoding="utf-8")
    assert "def _water_ents(self, ents: dict)" in svc and "vistapool" in svc


def test_weather_and_outdoor_light_settings():
    # 0.36.5: the owner picks weather and light entities; measured values beat the forecast
    from bifrost_app import cardfeed
    from bifrost_app.service import daylight

    cfg = housemap.validate_weather({"lux": "sensor.garden_brightness", "radiation": "sensor.garden_radiation", "rain": "sensor.garden_rain", "weather": "weather.home"})
    assert cfg["lux"] == "sensor.garden_brightness"
    for bad in ({"lux": "light.x"}, {"nope": "sensor.x"}, {"weather": "sensor.x"}, []):
        with pytest.raises(ValueError):
            housemap.validate_weather(bad)
    night = {"sun.sun": {"state": "below_horizon", "attributes": {"elevation": -12}}}
    assert daylight(night | {"sensor.garden_brightness": {"state": "2056"}}, cfg) > 0.8  # measured light wins over the sun
    assert daylight(night | {"sensor.garden_brightness": {"state": "3"}}, cfg) < 0.45
    assert daylight(night | {"sensor.pv": {"state": "350"}}, {"pv": "sensor.pv"}) == 0.5
    from datetime import UTC, datetime

    m = cardfeed.map_payload([], None, datetime(2026, 12, 2, tzinfo=UTC), None, cfg)
    assert m["weather"] == cfg and card.clean_map(m)["weather"] == cfg
    assert "k.wcfg = {}; if (m.weather" in CARD and "function daylight(hass, wc)" in CARD and "a real rain or hail sensor wins" in CARD
    assert "function weatherCard(d)" in HTML and 'wx_title:"Wetter und Licht draussen"' in HTML and 'api("api/weather"' in HTML


def test_editor_keeps_scroll_and_furniture_sorted_with_walls():
    # 0.36.6: the page keeps its place in the map editor; "Back to the list" returns there; the button sits in the menu
    assert "if(was&&V4.medit&&Math.abs(window.scrollY-y)>2)window.scrollTo(0,y);" in HTML  # 0.50: one step with _render4
    assert "pageY:V4.armY!=null?V4.armY:window.scrollY" in HTML and "window.scrollTo({top:b0.pageY" in HTML
    assert "'<div class=\"pe-detail has-sel\">'+(E.backTray?" in HTML
    # 3D: a piece of furniture is drawn just before the first wall in front of it
    assert 'X.furnIso[id + "|" + F.fi] = []' in CARD and "function depthOrder(" in CARD  # 0.48: one depth order


def test_searchable_lists_room_value_none_pergola_colour_and_real_metres():
    # long lists: a search at the top of the opened list, everywhere; the hidden <select> keeps every handler working
    assert "function comboAll()" in HTML and 'sel.dispatchEvent(new Event("change",{bubbles:true}))' in HTML and "pe-selq" not in HTML
    # room values: "automatic" or "none" at the top
    _, m = housemap.validate_map(body([]) | {"rooms": [{"area": "Living", "rects": [[0, 0, 4, 4]], "temp": "none", "hum": "sensor.living_humidity"}]}, FLOORS)
    assert m["rooms"][0]["temp"] == "none"
    assert 'pe_room_none:"– keine (nichts anzeigen) –"' in HTML and 'r.temp === "none" ? "none"' in CARD
    # the pergola has its own map colour
    assert "pergola" in housemap.COLOR_KEYS and "pergola" in card.COLOR_KEYS and "col = c.perg || c.violet" in CARD
    assert housemap.validate_colors({"light": {"pergola": "#123456"}, "dark": {}})["light"]["pergola"] == "#123456"
    # a stretched floor converts to real metres without moving in the house
    assert 'id="peAlignBake"' in HTML and "al.dx=hmR2((al.dx||0)+c0[0]-c1[0])" in HTML


def test_design_rules_are_written_down():
    design = (ROOT / "DESIGN.md").read_text(encoding="utf-8")
    for word in ("Principles", "Colours", "Sizes – dashboard card", "Sizes – app", "Interaction rules", "radius 17", "14 px"):
        assert word in design
    assert "DESIGN.md" in (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert "left: right(p), s: 9 }" in CARD  # water values in the small value size


def test_card_view_is_one_for_every_floor():
    # 0.36.6: style, colours, turn and layers are stored once – an old per-floor view is taken over and removed
    assert '_storeKey() { return "bifrost.card.view"; }' in CARD and "localStorage.removeItem(old)" in CARD


def test_measure_converts_the_plan_to_real_metres():
    # 0.36.7: measuring width or length converts the whole plan (before only the floor in the house was stretched)
    assert "E._scalePlan(horiz?f:sx0,horiz?sy0:f)" in HTML and "E._scalePlan=function(sx,sy)" in HTML
    assert 'pe_meas_done:"Umgerechnet: {a} m → {b} m.' in HTML and "base*L/cur" not in HTML


def test_only_heard_devices_are_gateways(tmp_path):
    # 0.36.8 → 0.51: only a device in the HA scanner list (or that sent adverts) is a gateway (not a clock with ESP32 firmware)
    from demo import build, demo_bluetooth

    svc = build(str(tmp_path / "b.db"))
    demo_bluetooth(svc)
    p = svc.live_view()["placeable"]
    assert "Shelly Plus 2PM Living" in {c["name"] for c in p["scanners"]}
    assert "Shelly 1 Bath" not in {c["name"] for c in p["scanners"]}
    assert any(b["name"] == "Shelly 1 Bath" and b["nogw"] for b in p["ble"])
    svc.ble.tracker.sources.clear()  # 0.51: a gateway heard once stays a gateway (gw_known)
    assert "Shelly Plus 2PM Living" in {c["name"] for c in svc.live_view()["placeable"]["scanners"]}
    assert "filter(function(x){return x.heard!==false;})" in HTML


def test_gateways_and_bluetooth_devices_per_floor():
    # 0.36.8: two groups, each filtered to this floor, with a button for all floors
    assert 'var PE_BTG=["gateway","ble"];' in HTML and "data-pebtall" in HTML
    assert 'pe_g_gateway:"Gateways (Bluetooth)"' in HTML and 'pe_bt_all:"Alle zeigen ({n})"' in HTML
    assert 'pe_bt_all:"Show all ({n})"' in HTML and 'pe_bt_floor:"Only this floor"' in HTML


def test_furniture_turns_a_full_circle():
    # 0.36.8: each turn is 90°; the back side moves on, so four turns make a full circle
    _, m = housemap.validate_map(body([{"kind": "sofa", "r": [1, 1, 2, 0.9], "back": 2}]), FLOORS)
    assert m["furniture"][0]["back"] == 2
    with pytest.raises(ValueError):
        housemap.validate_map(body([{"kind": "sofa", "r": [1, 1, 2, 0.9], "back": 4}]), FLOORS)
    item = {"kind": "sofa"}
    card._furn_extra({"back": 3}, item)
    assert item["back"] == 3
    rule = "if (ex && [0, 1, 2, 3].indexOf(ex.back) >= 0) b = ex.back;"
    assert rule in HTML and rule in CARD and " out.side = b;" in HTML and " out.side = b;" in CARD
    assert "f.back=(((pr0&&pr0.side!=null?pr0.side:0))+1)%4" in HTML and "f.turn=((f.turn||0)+1)%4" in HTML
    assert "furnProj(u.r, scs.side, u.throw || 3)" in CARD  # the projector stands in front of the screen


def test_day_band_shows_only_real_changes():
    # 0.36.8: the same state twice is one segment; a state shorter than 10 min gets no time of its own
    assert "if(L&&L[2]===p.state)L[1]=t1;else segs.push([t0,t1,p.state]);" in HTML
    assert "s[1]-s[0]<6e5" in HTML and "while(last[r]!=null&&it[0]<last[r]+gap)r++;" in HTML  # 0.51: rows instead of a stair


def test_map_colours_show_what_you_edit():
    # 0.36.8: a bigger map next to the list; the colour you edit lights up, the hex field follows the picker
    assert "function mcPreview(o,s0,cur,key" in HTML and 'G("pergola",' in HTML and "data-mcrow" in HTML
    assert ".mc-pv.mc-hl g.hit{opacity:1!important}" in HTML and 'mc_editing:"du änderst: {k}"' in HTML
    assert "top:calc(var(--abh,0px) + 8px)" in HTML and "if(hx)hx.value=v;" in HTML  # 0.40: v is lower case already
    assert "border:1px solid var(--div);background:color-mix(in srgb,var(--text) 3%,transparent)}.mc-row.on{" in HTML  # always framed
