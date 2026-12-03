"""0.40: map presets (neon / white / grey) with own colours per preset, and the clearer menu."""

import importlib
import json
import re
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


def test_presets_have_every_colour_light_and_dark():
    assert set(housemap.PRESETS) == {"neon", "white", "grey"}
    assert housemap.PRESETS["neon"]["light"] == {} and housemap.PRESETS["neon"]["dark"] == {}  # neon = the built-in look
    for p in ("white", "grey"):
        for s in ("light", "dark"):
            cols = housemap.PRESETS[p][s]
            assert set(cols) == set(housemap.COLOR_KEYS), (p, s)
            assert all(re.match(r"^#[0-9a-f]{6}$", v) for v in cols.values())
    assert housemap.PRESETS["white"]["light"]["walls"] == "#ffffff"
    assert housemap.DEFAULT_PRESET == "white"


def test_settings_new_old_and_bad():
    assert housemap.color_settings(None) == {"preset": "white", "own": {}, "shadow": {}}
    old = {"light": {"walls": "#ffd400"}, "dark": {}}
    assert housemap.color_settings(old) == {"preset": "neon", "own": {"neon": {"light": {"walls": "#ffd400"}, "dark": {}}}, "shadow": {}}
    # the old form sets the own colours of the current preset
    st = housemap.validate_color_settings({"light": {"doors": "#FF2BD6"}}, {"preset": "grey", "own": {}})
    assert st == {"preset": "grey", "own": {"grey": {"light": {"doors": "#ff2bd6"}, "dark": {}}}, "shadow": {}}
    # choosing a preset keeps the own colours of every preset
    st2 = housemap.validate_color_settings({"preset": "white"}, st)
    assert st2["preset"] == "white" and st2["own"]["grey"]["light"]["doors"] == "#ff2bd6"
    # "Default" for a preset = empty own colours, which are dropped
    st3 = housemap.validate_color_settings({"preset": "grey", "own": {"grey": {"light": {}, "dark": {}}}}, st2)
    assert st3 == {"preset": "grey", "own": {}, "shadow": {}}
    for bad in ([], {"preset": "pink"}, {"own": {"pink": {}}}, {"own": []}, {"own": {"grey": {"light": {"walls": "red"}}}}, {"light": {"sky": "#000000"}}):
        with pytest.raises(ValueError):
            housemap.validate_color_settings(bad, None)


def test_effective_colours_are_preset_plus_own():
    st = {"preset": "white", "own": {"white": {"light": {"doors": "#ff2bd6"}, "dark": {}}}}
    eff = housemap.effective_colors(st)
    assert eff["preset"] == "white" and eff["tint"] and eff["solid"] and not eff["glow"]
    assert eff["light"]["doors"] == "#ff2bd6" and eff["light"]["walls"] == "#ffffff"
    assert eff["dark"]["doors"] == housemap.PRESETS["white"]["dark"]["doors"]
    neon = housemap.effective_colors({"preset": "neon", "own": {}})
    assert neon["glow"] and neon["light"] == {} and neon["dark"] == {}


def test_service_reset_and_card(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "c.db"))
    svc.set_map_colors({"preset": "grey", "own": {"grey": {"light": {"walls": "#ffd400"}, "dark": {}}}})
    mc = svc.map_colors()
    assert mc["preset"] == "grey" and mc["light"]["walls"] == "#ffd400" and set(mc["presets"]) == {"neon", "white", "grey"}
    assert svc.card_map()["colors"]["preset"] == "grey"
    svc.set_map_colors({"preset": "grey", "own": {}})  # the "Default" button
    assert svc.map_colors()["light"]["walls"] == housemap.PRESETS["grey"]["light"]["walls"]


def test_bridge_keeps_the_preset():
    assert card.PRESET_IDS == tuple(housemap.PRESETS)
    assert card._colors({"preset": "white", "light": {"walls": "#ffffff"}}) == {"light": {"walls": "#ffffff"}, "preset": "white"}
    assert card._colors({"preset": "<script>"}) is None


def test_card_flags_match_python():
    m = re.search(r"const PRESET_FLAGS = (\{.*?\});\n", CARD)
    js = json.loads(re.sub(r"(\w+):", r'"\1":', m.group(1)))
    for p, v in housemap.PRESETS.items():
        assert js[p] == {k: v[k] for k in ("tint", "glow", "solid", "simple")}, p
    assert "pf().solid" in CARD and "pf().tint" in CARD and "pf().glow" in CARD


def test_app_css_and_editor():
    assert "[data-mp=white]" in HTML and "[data-mp=grey]" in HTML and "--h3edge" in HTML
    assert 'MAPCOL_PRESETS=["neon","white","grey"]' in HTML
    assert 'id="mcReset"' in HTML and "data-mpp=" in HTML and 'role="radiogroup"' in HTML
    for k in ("mp_neon", "mp_white", "mp_grey", "mp_own", "mp_default", "mp_reset_done"):
        assert HTML.count(k + ":") == 2, k  # German and English
    # the stored colours are applied on every page that shows a map, also while the editor is open
    assert "mapColorsApply(V4.mapCol?mcView(V4.mapCol):V4.house.map_colors)" in HTML


def test_clearer_menu():
    assert 'NAV_MOB=["home","map","people","safety"]' in HTML
    assert 'data-more="1"' in HTML and "moresheet" in HTML
    assert "ptitle" in HTML
    for k in ("nav_more", "navq_home", "navq_map", "navq_setup"):
        assert HTML.count(k + ":") == 2, k
    assert "#tabs.tabs button[data-more]{display:none}" in HTML


def test_simple_looks_are_calm():
    """Light and Grey: no technical layers, room tone for everything in a room, white pins, low walls in 3D."""
    assert not housemap.PRESETS["neon"]["simple"] and housemap.PRESETS["white"]["simple"] and housemap.PRESETS["grey"]["simple"]
    off = re.search(r"const SIMPLE_OFF = \{(.*?)\};", CARD).group(1)
    for k in ("chips", "covers", "devices", "gateways", "grid", "climate", "roomValues", "lampPct"):
        assert k + ": false" in off, k
    for fn in ("function renderStatic(style, c, L, id) {\n L = lay(L);", "function renderDyn(style, c, L, id, V) {\n L = lay(L);"):
        assert fn in CARD, fn
    assert "function roomTone(c, F, x, y)" in CARD and "RC = pf().simple ? roomTone(" in CARD  # furniture in the room tone
    assert "function lowWall(g, P, F, c, z, z0)" in CARD and "weather: null" in CARD  # 0.47.1: z0 = lintel
    assert 'const ICON_AUTO = { neon: "chip", white: "drop", grey: "clay" };' in CARD  # 0.44: the white pins are now drop and clay
    # the app hides the same clutter and colours the 3D view the same way
    assert ':is(.hmgrid,.hmcloud,.hmerr,.hmmov[data-anim^="b:"]){display:none}' in HTML
    assert '.h3svg :is(.cl,.gw,.dv:not([r="7"])){display:none}' in HTML and "var(--h3mix,26%)" in HTML


def test_night_doors_windows_and_light():
    """Day and night stays in the simple looks: unlit rooms get dark, lit rooms stay warm; real doors and windows."""
    off = re.search(r"const SIMPLE_OFF = \{(.*?)\};", CARD).group(1)
    assert "dayNight" not in off
    assert "function roomLit(V, F, rid)" in CARD and "X.nite = { k: nk, lit: new Set() }" in CARD
    assert "${id}nd" in CARD and "${id}nw" in CARD  # walls and furniture darker at night, warm in lit rooms (3D)
    assert "mix-blend-mode:screen" in CARD  # the lamp light adds up at night
    assert "function doorReal(m, wa, col, pr, c, t)" in CARD and "function windowReal(m, wa, col, tilt, pr, c)" in CARD
    assert 'pf().simple && m.k !== "gate" ? doorReal(' in CARD


def test_shadow_option_per_preset(tmp_path):
    """0.40 (maintainer): soft shadows like a model house – off / soft / strong per preset, with a default per preset."""
    assert housemap.SHADOWS == ("off", "soft", "strong")
    assert {p: v["shadow"] for p, v in housemap.PRESETS.items()} == {"neon": "off", "white": "soft", "grey": "soft"}
    st = housemap.validate_color_settings({"preset": "white", "shadow": "strong"}, None)
    assert st["shadow"] == {"white": "strong"} and housemap.effective_colors(st)["shadow"] == "strong"
    assert housemap.effective_colors(housemap.validate_color_settings({"preset": "grey"}, st))["shadow"] == "soft"  # grey keeps its default
    assert housemap.validate_color_settings({"preset": "white", "shadow": "soft"}, st)["shadow"] == {}  # = the default, not stored
    assert housemap.validate_color_settings({"preset": "white", "shadow": None}, st)["shadow"] == {}  # "Default" button
    for bad in ("dark", 1, True, "<b>"):
        with pytest.raises(ValueError):
            housemap.validate_color_settings({"shadow": bad}, None)
    assert housemap.color_settings({"preset": "neon", "own": {}, "shadow": {"neon": "x", "pink": "soft"}})["shadow"] == {}
    from demo import build

    svc = build(str(tmp_path / "s.db"))
    svc.set_map_colors({"preset": "neon", "shadow": "strong"})
    assert svc.map_colors()["shadow"] == "strong" and svc.map_colors()["own_shadow"] == {"neon": "strong"}
    assert svc.card_map()["colors"]["shadow"] == "strong"
    assert card._colors({"preset": "grey", "shadow": "soft"})["shadow"] == "soft"
    assert "shadow" not in (card._colors({"preset": "grey", "shadow": "<x>"}) or {})
    # the card draws them in every style; the app reads data-msh
    m = re.search(r"const SHADOW_K = (\{.*?\});", CARD)
    assert set(json.loads(re.sub(r"(\w+):", r'"\1":', m.group(1)))) == set(housemap.SHADOWS)
    for k in ("${id}ao", "${id}hs", "${id}fs", "${id}inA", "cols.shadow"):
        assert k in CARD, k
    for k in ('id="hmish"', "[data-msh=soft]", "dataset.msh", "data-mshv", "shadow:null", 'msh_strong:"Stark"', 'msh_strong:"Strong"'):
        assert k in HTML, k
    assert ".catch(fail)" not in HTML[HTML.index("function mapColorBind") : HTML.index("function hmEditStart")]
