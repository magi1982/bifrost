"""0.48 D: the map builder – big steps, kinds as tools, furniture only in "Furnish", real walls, "View" instead of "More"."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
KINDS = ["gateway", "light", "sensor", "media", "climate", "other"]


def _steps() -> str:
    a = HTML.index("var PE_STEPS=[")
    return HTML[a : HTML.index("]]];", a) + 4]


def _step(name: str) -> str:
    s = _steps()
    a = s.index(f'["{name}",')
    b = s.find('\n ["', a + 1)
    return s[a : b if b > 0 else len(s)]


def _i18n_block() -> str:
    a = HTML.index("/* 0.48 D: map builder texts */")
    return HTML[a : a + 20000]


def test_device_step_offers_kinds_as_tools():
    tools = re.findall(r'\["(\w+)","k_\w+","kind"\]', _step("devices"))
    assert tools == KINDS
    assert '["dev",' not in _steps()  # one list for everything is gone
    assert f"var PE_DKINDS={KINDS!r}".replace("'", '"').replace(", ", ",") in HTML


def test_kind_of_every_device():
    assert 'function peDkindOf(k){return k==="gateway"?"gateway":k==="light"?"light"' in HTML
    assert '["motion","opening","access","presence"].indexOf(k)>=0?"sensor"' in HTML
    assert '["climate","cover","switch"].indexOf(k)>=0?"climate":"other"' in HTML
    # 0.51: P.scanners holds only HA Bluetooth scanners (Shelly, proxy) – they come first so they are never doubled;
    # a display with Bluetooth comes in P.ble with nogw and is kind "other"
    assert 'var all=(P.scanners||[]).filter(function(x){return x.heard!==false;}).map(function(x){return {id:x.id,name:x.name,area:x.area,kind:"gateway"' in HTML


def test_furnish_step_holds_furniture_only():
    f = _step("furnish")
    assert re.findall(r'\["(\w+)","\w+","(\w+)"', f) == [("select", "hmt"), ("furn", "furn")]
    assert "lamp" not in f and "k_light" not in f


def test_more_is_gone_and_everything_has_a_new_place():
    assert 'E.sheet==="more"' not in HTML and 'PE_ALWAYS=[["erase","trash","hmt"]]' in HTML
    assert '["suggest","bulb","act","pe_t_suggest"]' in _step("rooms")
    assert "data-pever" in HTML  # versions in the top bar
    for vid in ('id="pe3d"', 'id="peSee"', 'id="peViewNames"', 'id="hmMagnet"', 'id="peWheelScroll"'):
        assert HTML.count(vid) == 1, vid
    assert 'id="pePane"' not in HTML  # the side pane is always on


def test_clear_door_tool_with_hint():
    o = _step("openings")
    assert '["door","door","hmt"]' in o and '["walls","wallopen","hmt"]' in o
    assert "hm_how_walls:" in _i18n_block()


def test_walls_have_real_thickness_and_open_pieces_are_cut():
    assert "var PE_WALL_OUT=0.3,PE_WALL_IN=0.14;" in HTML
    assert "function peWallSegs(m)" in HTML and "function peWallSvg(m,k,E)" in HTML
    assert '+grid+(E?peWallSvg(m,k,E):"")+hmOpenSvg(m,k,E)+' in HTML
    assert "--pe-wall:" in HTML and "--pe-wall-in:" in HTML  # own colour in light and dark


def test_room_names_sit_in_the_corner_in_the_editor():
    assert '(E?" pe-rlab":"")' in HTML and "scale(calc(var(--u) * '+(E?1.2:1)+'))" in HTML


def test_map_colours_say_they_set_app_and_card():
    assert 'class="pe-colors" id="peColors"' in HTML and "mapColorCard(d,true)" in HTML
    b = _i18n_block()
    assert b.count("pe_colors_both:") == 2
    assert "Dashboard-Karte" in b and "dashboard card" in b


def test_every_new_text_in_german_and_english():
    b = _i18n_block()
    keys = ["pe_title", "pe_t_suggest", "pe_tab_todo", "pe_tab_placed", "pe_search_kind", "pe_auto_btn", "pe_v_show", "pe_v_draw"]
    keys += [f"pe_sd_{s}" for s in ("floors", "rooms", "openings", "devices", "furnish")]
    keys += [f"pe_k_{k}" for k in KINDS] + [f"pe_kh_{k}" for k in KINDS]
    for k in keys:
        assert b.count(f"{k}:") == 2, k


def test_phone_layout_keeps_the_map():
    # the two columns only from 901 px – below, the map and the pane stack
    assert "@media (min-width:901px){.pe-work{grid-template-columns:minmax(0,1fr) minmax(300px,360px)" in HTML
    assert ".pe-side2 .pe-eid{display:none!important}" in HTML  # no raw entity IDs in the lists
