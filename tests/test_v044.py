"""0.44: five icon designs (chip, bubble, drop, clay, cube) and the setting "Icon style" – app, card feed, bridge, card."""

import importlib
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
DESIGNS = ("chip", "bubble", "drop", "clay", "cube")


def test_lists_are_the_same_everywhere():
    assert housemap.ICON_STYLES == ("auto", *DESIGNS)
    assert card.ICON_STYLE_IDS == housemap.ICON_STYLES
    js = '["' + '", "'.join(housemap.ICON_STYLES) + '"]'
    assert f"const ICON_STYLES = {js};" in CARD
    assert 'var ICON_STYLES=["auto","chip","bubble","drop","clay","cube"],ICON_AUTO={neon:"chip",white:"drop",grey:"clay"}' in HTML
    assert 'const ICON_AUTO = { neon: "chip", white: "drop", grey: "clay" };' in CARD
    assert housemap.ICON_AUTO == {"neon": "chip", "white": "drop", "grey": "clay"}
    assert set(housemap.ICON_AUTO) == set(housemap.PRESETS)


def test_validation_stores_only_a_fixed_design():
    st = housemap.validate_color_settings({"preset": "white", "icon_style": "cube"}, None)
    assert st["icon_style"] == "cube"
    # another change keeps the design; "auto" and null remove it
    st2 = housemap.validate_color_settings({"preset": "grey"}, st)
    assert st2["icon_style"] == "cube" and st2["preset"] == "grey"
    assert "icon_style" not in housemap.validate_color_settings({"preset": "grey", "icon_style": "auto"}, st)
    assert "icon_style" not in housemap.validate_color_settings({"preset": "grey", "icon_style": None}, st)
    for bad in ("<script>", "Chip", 3, "", ["chip"]):
        with pytest.raises(ValueError):
            housemap.validate_color_settings({"preset": "neon", "icon_style": bad}, None)


def test_stored_values_are_cleaned():
    assert housemap.color_settings({"preset": "neon", "icon_style": "bubble"})["icon_style"] == "bubble"
    assert "icon_style" not in housemap.color_settings({"preset": "neon", "icon_style": "evil"})
    assert "icon_style" not in housemap.color_settings({"preset": "neon", "icon_style": "auto"})


@pytest.mark.parametrize("preset", ["neon", "white", "grey"])
def test_auto_follows_the_preset(preset):
    eff = housemap.effective_colors({"preset": preset, "own": {}})
    assert eff["icon_style"] == "auto" and eff["icon"] == housemap.ICON_AUTO[preset]
    eff2 = housemap.effective_colors({"preset": preset, "own": {}, "icon_style": "drop"})
    assert eff2["icon_style"] == "drop" and eff2["icon"] == "drop"


def test_service_card_feed_and_bridge(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "c.db"))
    svc.set_map_colors({"preset": "neon", "icon_style": "clay"})
    assert svc.map_colors()["icon_style"] == "clay" and svc.map_colors()["icon"] == "clay"
    assert svc.card_map()["colors"]["icon_style"] == "clay"
    svc.set_map_colors({"preset": "neon", "icon_style": "auto"})
    assert svc.map_colors()["icon"] == "chip"
    assert "icon_style" not in (svc.card_map().get("colors") or {})
    assert card._colors({"preset": "white", "icon_style": "bubble"}) == {"preset": "white", "icon_style": "bubble"}
    assert card._colors({"preset": "white", "icon_style": "<b>"}) == {"preset": "white"}


def test_card_yaml_key_is_validated():
    assert 'if (config.icon_style != null) { if (!ICON_STYLES.includes(config.icon_style)) fail("errIcon");' in CARD
    assert CARD.count("errIcon:") == 2  # DE and EN
    assert 'cols.icon_style = ICON_STYLES.includes(cm.icon_style) ? cm.icon_style : "auto";' in CARD
    # the YAML wins, then the app setting, then auto per preset
    g = CARD[CARD.index("const icStyle = () =>") :]
    g = g[: g.index("};") + 2]
    assert g.index("X.iconYaml") < g.index("X.colors.icon_style") < g.index("ICON_AUTO[")


def test_card_draws_every_design_and_keeps_the_size():
    d = CARD[CARD.index("const disc = (x, y, r, f, g, extra) =>") :]
    d = d[: d.index("const T = (x, y, s, o) =>")]
    assert "/ X.pxk : r * ICS;" in d and "occAdd(" in d  # 0.45: one size on screen; no overlap
    for st in ("bubble", "drop", "clay", "cube"):
        assert f'st === "{st}"' in d, st
    assert "/* chip */" in d
    assert "IC_OFF.test(" in d  # calm (grey / off) is not active
    assert "ICS = clamp(1 / vw.k, 0.3, 4);" in CARD  # 0.45


def test_app_draws_every_design_for_every_state():
    f = HTML[HTML.index("function icShape(st,col,act,gp,o){") :]
    f = f[: f.index("return s;}") + 10]
    for st in ("bubble", "drop", "clay", "cube"):
        assert f'st==="{st}"' in f, st
    assert "/* chip */" in f
    # calm = grey, active = the state colour; motion pulses
    assert 'var c=act?col:stc("calm")' in f and "icpulse" in f
    assert "@media(prefers-reduced-motion:reduce){.icpulse{animation:none" in HTML
    # every device kind has a line symbol
    gn = re.search(r"var HM_GNAME=\{([^}]*)\}", HTML).group(1)
    for kind, sym in re.findall(r'(\w+):"(\w+)"', gn):
        assert re.search(r"\b" + sym + r"\s*:", HTML[HTML.index("var LINE_SET") :]), (kind, sym)
    # the icon keeps its screen size (--u counter-scale) and the person shows the name
    h = HTML[HTML.index("function hmIcon(kind,x,y,o){") :]
    h = h[: h.index("</g>';}") + 7]
    assert "scale(var(--u))" in h and "icNameY(st)" in h and "icShape(st,col,act,gp" in h


def test_lists_keep_the_disc_and_the_map_follows_the_design():
    assert 'if(!list)return icShape(HM_IS,c?"var("+c+")":stc("calm"),!!c,b[1]);' in HTML
    assert "HM_IS=iconStyleOf(c);document.documentElement.dataset.mis=HM_IS;" in HTML


def test_setting_ui_texts_de_en():
    for key in ("mp_icon:", "mp_icon_hint:", "mp_icon_auto:", "mp_icon_set:", *(f"mis_{v}:" for v in housemap.ICON_STYLES)):
        assert HTML.count(key) == 2, key
    assert 'mp_icon_hint:"How devices and people look on the map."' in HTML
    assert 'mp_icon_hint:"Wie Geräte und Personen auf der Karte aussehen."' in HTML
    assert 'api("api/map/colors",{preset:M.preset,icon_style:v})' in HTML
    assert 'role="radiogroup"' in HTML and "data-misv" in HTML
    # the open colours menu previews the chosen design at once
    assert 'return {preset:p,shadow:mcShadow(M,p),icon_style:M.icon||"auto",' in HTML


def test_version_and_changelog():
    from bifrost_app import __version__

    assert __version__ >= "0.44.0"  # the exact version is checked by the newest test
    assert "## [0.44.0]" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
