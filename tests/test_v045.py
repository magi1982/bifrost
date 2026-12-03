"""0.45: 2D map styles (Signal, Glass & Aurora), the status line per room and the map bar (2D/3D, shadow, glow)."""

import importlib
import re
import sys
import types
from datetime import UTC, datetime
from pathlib import Path

import pytest

from bifrost_app import cardfeed, housemap

ROOT = Path(__file__).resolve().parent.parent
CC = ROOT / "custom_components" / "bifrost_bridge"
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
CARD = (CC / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")
_pkg = types.ModuleType("bbridge")
_pkg.__path__ = [str(CC)]
sys.modules.setdefault("bbridge", _pkg)
card = importlib.import_module("bbridge.card")
FLOORS = {"Ground": ["Kitchen", "Living"]}


def body(rooms):
    return {"floor": "Ground", "w": 12, "h": 8, "rooms": rooms}


def js_list(t):
    return '["' + '", "'.join(t) + '"]'


# ---------- lists in sync ----------
def test_lists_are_the_same_in_app_card_and_bridge():
    assert housemap.MAP_STYLES[:2] == ("signal", "glass") and housemap.DEFAULT_MAP_STYLE == "signal"  # 0.46 adds the 3D styles
    assert card.MAP_STYLE_IDS == housemap.MAP_STYLES
    assert card.STATUS_IDS == housemap.STATUS_KEYS
    assert f"const MAP_STYLES = {js_list(housemap.MAP_STYLES)};" in CARD
    assert f"const STATUS_KEYS = {js_list(housemap.STATUS_KEYS)};" in CARD
    assert f"const STATUS_DEFAULT = {js_list(housemap.STATUS_DEFAULT)};" in CARD
    assert 'var MAP_STYLES=["signal","glass"' in HTML
    assert "var STATUS_KEYS=[" + ",".join(f'"{k}"' for k in housemap.STATUS_KEYS) + "]" in HTML
    assert 'STATUS_DEFAULT=["people","light","open"]' in HTML
    assert housemap.MAX_STATUS == 3 and set(housemap.STATUS_DEFAULT) <= set(housemap.STATUS_KEYS)


# ---------- map style: app, card feed, bridge ----------
def test_map_style_is_validated_and_stored_only_when_not_default():
    st = housemap.validate_color_settings({"preset": "neon", "map_style": "glass"}, None)
    assert st["map_style"] == "glass"
    assert housemap.validate_color_settings({"preset": "white"}, st)["map_style"] == "glass"  # another change keeps it
    assert "map_style" not in housemap.validate_color_settings({"preset": "neon", "map_style": "signal"}, st)
    assert "map_style" not in housemap.validate_color_settings({"preset": "neon", "map_style": None}, st)
    for bad in ("aurora", "glas", "Glass", "<b>", 3, ["glass"], "modell"):
        with pytest.raises(ValueError):
            housemap.validate_color_settings({"preset": "neon", "map_style": bad}, None)
    assert housemap.color_settings({"preset": "neon", "map_style": "glass"})["map_style"] == "glass"
    assert "map_style" not in housemap.color_settings({"preset": "neon", "map_style": "evil"})
    assert housemap.effective_colors({"preset": "neon", "own": {}})["map_style"] == "signal"
    assert housemap.effective_colors({"preset": "grey", "own": {}, "map_style": "glass"})["map_style"] == "glass"


def test_service_card_feed_and_bridge(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "s.db"))
    svc.set_map_colors({"preset": "neon", "map_style": "glass"})
    assert svc.map_colors()["map_style"] == "glass"
    assert svc.card_map()["colors"]["map_style"] == "glass"
    svc.set_map_colors({"preset": "neon", "map_style": "signal"})
    assert svc.map_colors()["map_style"] == "signal"
    assert "map_style" not in (svc.card_map().get("colors") or {})
    assert card._colors({"preset": "neon", "map_style": "glass"}) == {"preset": "neon", "map_style": "glass"}
    assert card._colors({"preset": "neon", "map_style": "aurora"}) == {"preset": "neon"}


# ---------- status line ----------
def test_status_line_is_validated():
    room = {"area": "Kitchen", "rects": [[0, 0, 4, 4]]}
    _, m = housemap.validate_map(body([{**room, "status": ["temp", "people", "temp"]}]), FLOORS)
    assert m["rooms"][0]["status"] == ["temp", "people"]
    _, m0 = housemap.validate_map(body([room]), FLOORS)
    assert "status" not in m0["rooms"][0]  # none = the default line
    _, me = housemap.validate_map(body([{**room, "status": []}]), FLOORS)
    assert me["rooms"][0]["status"] == []  # an empty line is a choice
    for bad in (["temp", "hum", "light", "open"], ["evil"], "temp", [3], ["<b>"]):
        with pytest.raises(ValueError):
            housemap.validate_map(body([{**room, "status": bad}]), FLOORS)


def test_status_line_reaches_the_card():
    room = {"area": "Kitchen", "rects": [[0, 0, 4, 4]], "status": ["air", "blinds"]}
    _, m = housemap.validate_map(body([room]), FLOORS)
    f0 = cardfeed.map_payload([{"name": "Ground", "level": 0, "map": m}], None, datetime(2026, 12, 3, tzinfo=UTC))["floors"][0]
    assert f0["rooms"][0]["status"] == ["air", "blinds"]
    r = card.clean_map({"floors": [f0]})["floors"][0]["rooms"][0]
    assert r["status"] == ["air", "blinds"]
    # the bridge keeps 3 known keys at most
    f1 = {**f0, "rooms": [{**f0["rooms"][0], "status": ["evil", "temp", "hum", "temp", "light", "open"]}]}
    assert card.clean_map({"floors": [f1]})["floors"][0]["rooms"][0]["status"] == ["temp", "hum"]
    assert "status: Array.isArray(r.status) ? [...new Set(r.status.filter(k0 => STATUS_KEYS.includes(k0)))].slice(0, 3) : null" in CARD


def test_card_draws_the_status_line_in_signal_only():
    f = CARD[CARD.index("function statusItems(r, R0, V, c) {") :]
    f = f[: f.index("\nfunction roomNames(")]
    for k in housemap.STATUS_KEYS:
        assert f'k0 === "{k}"' in f, k
    assert "r.status || STATUS_DEFAULT" in f and "out.slice(0, X.small ? 1 : 3)" in f  # 0.47.1: one value on a narrow card
    assert 'X.style === "aurora" ? statusItems(r, R0, V, c) : []' in CARD


def test_app_builder_has_a_status_picker():
    assert "function peRoomStatus(ro)" in HTML and "peRoomValues(d,ro)+peRoomStatus(ro)" in HTML
    assert "else if(cur.length<3)cur.push(k0)" in HTML  # never more than 3
    assert "function hmStatus(d,a,r)" in HTML and "return out.slice(0,3);}" in HTML


# ---------- card: style names, YAML keys, map bar ----------
def test_card_accepts_old_and_new_style_names():
    m = re.search(r"const CFG2INT = \{([^}]*)\};", CARD).group(1)
    names = dict(re.findall(r'(\w+): "(\w+)"', m))
    assert names["signal"] == names["aurora"] == "aurora" and names["glass"] == names["glas"] == "glas"
    for old in ("modell", "stockwerke", "rueckblick"):
        assert old in names
    assert 'const INT2CFG = { aurora: "signal", glas: "glass",' in CARD
    assert CARD.count("Allowed: signal, glass, diorama, clay, modell, stockwerke, rueckblick") == 1
    assert CARD.count("Erlaubt: signal, glass, diorama, clay, modell, stockwerke, rueckblick") == 1
    # no YAML style = the map style of the app
    assert '(this._map && this._map.colors && this._map.colors.map_style) || "signal"' in CARD
    assert 'cols.map_style = MAP_STYLES.includes(cm.map_style) ? cm.map_style : "signal";' in CARD


def test_card_shadow_and_glow_keys():
    assert 'if (config.shadow != null) { if (!own(SHADOW_K, config.shadow)) fail("errShadow");' in CARD
    assert 'if (config.glow != null) { if (typeof config.glow !== "boolean") fail("errGlow");' in CARD
    assert "(X && X.shadowOv) || (X && X.colors && X.colors.shadow)" in CARD
    assert "if (own(SHADOW_K, o.shadow)) ov.shadow = o.shadow;" in CARD and 'if (typeof o.glow === "boolean") ov.glow = o.glow;' in CARD
    for key in ("errShadow:", "errGlow:", "hView:", "hShadow:", "lGlow:", "dGlow:", "blindsN:"):
        assert CARD.count(key) == 2, key  # DE and EN
    assert 'id="dseg"' in CARD and 'id="shseg"' in CARD and 'id="glowsw"' in CARD


def test_glow_off_leaves_no_blur_filter_in_the_card():
    assert "const glowOn = () => pf().glow && !(X && X.glowOff);" in CARD
    assert "pf().glow &&" not in CARD.replace("const glowOn = () => pf().glow &&", "")
    for target in ('this.$("#gS").innerHTML = noGlow(', 'this.$("#gD").innerHTML = noGlow(', "sv.innerHTML = noGlow("):
        assert target in CARD
    # every blur filter that is not a shadow is one of the removed ones
    ids = set(re.findall(r'<filter id="\$\{id\}(\w+)"[^>]*><feGaussianBlur', CARD))
    assert ids <= {"bl", "bl2", "blob", "ao", "hs"}, ids
    assert 'if (st.glassy && !X.glowOff) h += `<filter id="${id}blob"' in CARD


def test_noglow_regex_strips_blur_elements():
    src = CARD[CARD.index("const noGlow = h =>") :]
    src = src[: src.index("\n")]
    pat_f = re.search(r'h\.replace\(/(.+?)/g, ""\)\.replace', src).group(1).replace("\\/", "/")
    pat_e = re.search(r'\.replace\(/(<\(\?:line.+?)/g, ""\)', src).group(1).replace("\\/", "/")
    svg = (
        '<defs><filter id="mbl" x="0"><feGaussianBlur stdDeviation="5"/></filter><filter id="mbl2"><feGaussianBlur stdDeviation="12"/></filter>'
        '<filter id="mao"><feGaussianBlur/></filter></defs><line x1="0" filter="url(#mbl)"/><path d="M0" filter="url(#mbl2)"/><circle r="3"/>'
    )
    out = re.sub(pat_e, "", re.sub(pat_f, "", svg))
    assert "mbl" not in out and 'id="mao"' in out and '<circle r="3"/>' in out


def test_app_glow_off_and_map_bar():
    assert "blur=grey||HM_GLOW||!!E" in HTML  # no blur filter on the live map without glow
    assert "L.on&&HM_GLOW?" in HTML
    assert '/^(soft|strong)$/.test(document.documentElement.dataset.msh||"")' in HTML  # shadow filter only with shadow
    assert "function hmMapBar(d)" in HTML and 'hmSetPref("map.shadow",' in HTML and 'hmSetPref("map.glow",' in HTML
    assert 'data-h3="0"' in HTML and 'data-h3="1"' in HTML
    # stored per device with try/catch
    assert 'function hmPref(k,def){try{var v=localStorage.getItem("bifrost."+k);' in HTML


def test_app_map_style_setting():
    assert 'api("api/map/colors",{preset:M.preset,map_style:v})' in HTML
    assert "document.documentElement.dataset.mst=HM_MST" in HTML
    assert "[data-mst=glass]" in HTML and "[data-mst=signal]" in HTML
    assert "rx:calc(22px * var(--u))" in HTML  # frosted tiles with radius 22


# ---------- icons ----------
def test_icon_heads_have_one_size_on_screen():
    d = CARD[CARD.index("const disc = (x, y, r, f, g, extra) =>") :]
    d = d[: d.index("\n")]
    assert "12 * clamp(r / 12.5, 0.85, 1.12) / X.pxk" in d  # 20.4 … 26.9 px
    assert 12 * 2 * 0.85 >= 20 and 12 * 2 * 1.12 <= 28
    assert "ICS = clamp(1 / vw.k, 0.3, 4);" in CARD
    # the calm glass bubble has a grey rim (was too pale on light backgrounds)
    assert 'stroke="${act ? (dk ? "rgba(255,255,255,.2)" : "rgba(20,24,38,.18)") : calm}"' in CARD
    assert 'class="icrim"\'+(act?"":\' style="stroke:\'+stc("calm")+\';stroke-width:1.5"\')' in HTML


# ---------- texts ----------
def test_texts_de_en():
    keys = ("ms_title:", "ms_hint:", "ms_signal:", "ms_glass:", "ms_set:", "mb_view:", "mb_preset:", "mb_glow:")
    for key in (*keys, "pe_status:", "pe_status_hint:", "pe_status_def:", "pe_status_n:", "pe_status_reset:"):
        assert len(re.findall(r"(?<![\w])" + key, HTML)) == 2, key
    for k in housemap.STATUS_KEYS:
        assert HTML.count(f"stk_{k}:") == 2, k
    for k in ("people", "light", "motion", "open", "media", "air", "power", "blinds"):
        assert HTML.count(f"hst_{k}:") == 2, k
    assert 'ms_glass:"Glass & Aurora"' in HTML and 'ms_glass:"Glas & Aurora"' in HTML
    assert 'st_aurora: "Signal"' in CARD and 'st_glas: "Glass & Aurora"' in CARD and 'st_glas: "Glas & Aurora"' in CARD


def test_version_and_changelog():
    from bifrost_app import __version__

    assert __version__ >= "0.45.0"  # 0.46 bumps it (test_v046)
    log = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [0.45.0] – 2026-12-03" in log
    assert log == (ROOT / "bifrost" / "CHANGELOG.md").read_text(encoding="utf-8")
