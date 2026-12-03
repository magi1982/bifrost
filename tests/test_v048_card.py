"""0.48 dashboard card: three styles with 2D/3D, walls ¾, doors and windows cut or shown, no replay,
grouped Content tab without a Floors tab, old configs load, one solid wall body, light without blur filters."""

import json
import re
import subprocess
from pathlib import Path

import pytest

from bifrost_app import cardfeed, housemap

ROOT = Path(__file__).resolve().parents[1]
CARD = (ROOT / "custom_components" / "bifrost_bridge" / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
BRIDGE = (ROOT / "custom_components" / "bifrost_bridge" / "card.py").read_text(encoding="utf-8")


def _js_list(src: str, name: str) -> list[str]:
    m = re.search(r"const " + name + r" = \[([^\]]*)\]", src)
    assert m, name
    return re.findall(r'"([^"]+)"', m.group(1))


def _keys(lang: str) -> set[str]:
    i = CARD.index(f"\n {lang}: {{")
    j = CARD.index("\n }", i)
    return set(re.findall(r"(?:^|[,{])\s*([A-Za-z_][A-Za-z0-9_]*):\s*[\"'`]", CARD[i + 6 : j], re.M))


def test_three_styles_and_the_same_lists_as_the_app():
    assert _js_list(CARD, "MAP_STYLES") == list(housemap.MAP_STYLES) == ["standard", "clay", "diorama"]
    assert _js_list(CARD, "WALL_MODES") == list(housemap.WALL_MODES) == ["flat", "half", "three_quarter", "high"]
    assert _js_list(CARD, "OPENINGS") == list(housemap.CARD_OPENINGS) == ["cut", "shown"]
    assert _js_list(CARD, "VIEWS") == list(housemap.MAP_VIEWS) == ["3d", "2d"]
    assert set(_js_list(CARD, "OLD_STYLES")) <= set(housemap.LEGACY_MAP_STYLES)
    assert 'var MAP_STYLES=["standard","clay","diorama"]' in HTML
    assert 'MAP_STYLE_IDS = ("standard", "clay", "diorama")' in BRIDGE


def test_old_style_names_map_to_standard():
    for old in housemap.LEGACY_MAP_STYLES:
        assert housemap.map_style_of(old) == "standard"
        assert housemap.color_settings({"preset": "neon", "map_style": old}).get("map_style") is None  # standard = default
    assert housemap.map_style_of("clay") == "clay" and housemap.map_style_of("nonsense") is None
    assert housemap.validate_color_settings({"map_style": "glass"}).get("map_style") is None  # old name = standard
    assert housemap.validate_color_settings({"map_style": "clay"})["map_style"] == "clay"
    with pytest.raises(ValueError):
        housemap.validate_color_settings({"map_style": "nonsense"})


def test_wall_top_three_quarter():
    assert housemap.wall_top("three_quarter", False, 2.5) == pytest.approx(1.875)
    assert housemap.wall_top("three_quarter", True, 2.5) == pytest.approx(1.05)  # walls toward the viewer stay half
    assert housemap.view_options({"walls": "three_quarter", "openings": "shown"}) == {"stand": True, "walls": "three_quarter", "openings": "shown"}
    with pytest.raises(ValueError):
        housemap.view_options({"openings": "open"})
    assert 'mode === "three_quarter" ? wh * 0.75' in CARD and 'mode==="three_quarter"&&!front?wh*0.75' in HTML


def test_card_language_from_the_app():
    m = cardfeed.map_payload([], None, __import__("datetime").datetime(2026, 1, 1), None, None, "en")
    assert m["lang"] == "en"
    assert "lang" not in cardfeed.map_payload([], None, __import__("datetime").datetime(2026, 1, 1), None, None, "xx")
    assert 'out["lang"] = m["lang"]' in BRIDGE


def test_no_replay_and_no_removed_styles_left():
    for gone in ("REPLAY_MS", "_loadHistory", "_snapshot", "_scrubText", "#tline", 'rueckblick"', "STYLE_CARDS", "CFG2INT", "glassy", "pr.stack", "_renderAlign", "tabFl", "pane-fl"):
        assert gone not in CARD.replace('"rueckblick"];', ""), gone  # OLD_STYLES keeps the names only to load old configs
    assert "history/period" not in CARD


def test_settings_sheet_two_tabs_grouped_content_and_icon_style():
    assert 'id="tab-look"' in CARD and 'id="tab-lay"' in CARD and 'id="tab-fl"' not in CARD
    for g in ("people", "light", "openings", "devices", "radio", "info", "map"):
        assert f"grp_{g}:" in CARD and f"gd_{g}:" in CARD
    assert 'seg("iseg"' in CARD and "icon_style: b.dataset.i" in CARD
    assert 'id="vseg"' in CARD and 'seg("dseg"' in CARD and 'seg("oseg"' in CARD
    assert "repeat(2,minmax(0,1fr))" in CARD[CARD.index(".stabs{") :][:80]


def test_german_and_english_texts_have_the_same_keys():
    de, en = _keys("de"), _keys("en")
    assert de == en, de ^ en
    for k in ("hView", "st_standard", "st_clay", "st_diorama", "hOpen", "oCut", "oShown", "w34", "hIcon", "ic_auto", "ic_cube", "grp_people", "gd_map"):
        assert k in de, k
    for k in ("tabFl", "hFloors", "replay", "scrub"):
        assert k not in de, k


def test_solid_walls_depth_order_and_light_without_blur():
    assert "function wallSet(" in CARD and "function depthOrder(" in CARD and "function boxFront(" in CARD
    assert "stemSlots(" in CARD  # pin stands go into the depth order
    assert 'X.furnIso[id + "|" + F.fi]' in CARD  # each drawing keeps its own furniture (no loss on a switch)
    assert "/* 0.48: light in 3D without blur filters" in CARD
    assert "}bl2)" not in CARD  # LED strips: no big blur any more
    assert 'fill-opacity="${(op * 0.35).toFixed(2)}" filter=' not in CARD  # the old blurred spot triangle
    assert 'F.wh * 0.85)])}" fill="${gl.col}"' not in CARD  # the old blurred wall glow
    assert " spot: '" in CARD and "spot:'" in HTML


def test_node_logic_wall_body_and_style_mapping():
    """Run the pure helpers of the card in node: old styles, the wall body and the depth order."""
    js = r"""
const fs = require('fs');
const src = fs.readFileSync(process.argv[1], 'utf8');
const pick = (name) => {
  const i = src.indexOf(name); if (i < 0) throw new Error(name); let d = 0;
  for (let k = src.indexOf('{', i); k < src.length; k++) { if (src[k] === '{') d++; else if (src[k] === '}') { d--; if (!d) return src.slice(i, k + 1); } }
};
const line = (name) => { const i = src.indexOf(name); return src.slice(i, src.indexOf('\n', i)); };
const code = [line('const MAP_STYLES = '), line('const OLD_STYLES = '), line('const styleOf = '), line('const corners = '),
  pick('function qBox('), pick('function boxFront('), pick('function depthOrder(')].join('\n');
const f = new Function(code + '\nreturn { styleOf, boxFront, depthOrder, qBox };');
const L = f();
const out = {};
out.styles = ['signal', 'glass', 'modell', 'stockwerke', 'rueckblick', 'clay', 'diorama', 'standard', 'x'].map(L.styleOf);
const pr = { rot: (x, y) => [x, y] };
const box = (r) => Object.assign({ r }, L.qBox(pr, r));
// a long back wall, a short wall in front of its right end, furniture between them
const back = box([0, 0, 10, 0.2]), front = box([8, 3, 2, 0.2]), sofa = box([8.2, 1, 1.5, 0.8]);
out.order = L.depthOrder([front, sofa, back]).map(i => ['front', 'sofa', 'back'][i]);
out.f1 = L.boxFront(front, back);
process.stdout.write(JSON.stringify(out));
"""
    r = subprocess.run(["node", "-e", js, str(ROOT / "custom_components/bifrost_bridge/frontend/bifrost-floor-card.js")], capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    assert out["styles"] == ["standard", "standard", "standard", "standard", "standard", "clay", "diorama", "standard", None]
    assert out["order"] == ["back", "sofa", "front"]
    assert out["f1"] == 1


def test_old_card_configs_load_without_an_error():
    """setConfig with every old style name: no error, the nearest new style."""
    js = r"""
const fs = require('fs');
const src = fs.readFileSync(process.argv[1], 'utf8');
global.window = { customCards: [] }; global.document = { createElement: () => ({}) , addEventListener() {}, hidden: false };
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };
class HTMLElement { attachShadow() { this.shadowRoot = { innerHTML: '', querySelector: () => null, querySelectorAll: () => [] }; return this.shadowRoot; } }
global.HTMLElement = HTMLElement; const defs = {};
global.customElements = { define: (n, c) => { defs[n] = c; }, get: (n) => defs[n] };
eval(src);
const C = defs['bifrost-floor-card'];
const res = [];
for (const style of ['signal', 'glass', 'aurora', 'modell', 'stockwerke', 'rueckblick', 'standard', 'clay', 'diorama']) {
  const c = new C(); c._render = () => {}; c._full = () => {};
  try { c.setConfig({ style, walls: 'three_quarter', openings: 'shown', view: '2d' }); res.push([style, c._k.sname, c._k.view, c._k.style, c._k.openCut]); }
  catch (e) { res.push([style, 'ERR ' + e.message]); }
}
const c2 = new C(); let err = '';
try { c2.setConfig({ style: 'nonsense' }); } catch (e) { err = 'err'; }
res.push(['nonsense', err]);
process.stdout.write(JSON.stringify(res));
"""
    r = subprocess.run(["node", "-e", js, str(ROOT / "custom_components/bifrost_bridge/frontend/bifrost-floor-card.js")], capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stderr
    res = json.loads(r.stdout.strip().splitlines()[-1])
    for row in res[:6]:
        assert row[1:] == ["standard", "2d", "aurora", False], row
    assert res[7][1] == "clay" and res[8][1] == "diorama"
    assert res[9] == ["nonsense", "err"]


def test_round2_depth_names_light_and_rail():
    """0.48 review: the alarm line follows the wall tops in the depth order, names lie on free floor,
    rooms are clearly lit, people stands are sorted, the floor maps sit next to the house."""
    assert "if (SH && it.ext) h += shellLine(" in CARD and "if (!pr.iso && VD.shell && !VD.prot" in CARD
    assert 'if (pr.iso) { X.floorL += h; h = ""; }' in CARD  # alarm tint under the walls
    assert "X.floorL && markF >= 0" in CARD
    assert "pplPin.set(w, pin3(w.x, w.y, 0, true))" in CARD and "pplPin.get(w) ||" in CARD
    assert "blockedAt(o[0] + u[0] * x + d[0] * y" in CARD and "run = r => { if (!pr.iso) flat(r); else ground(r); }" in CARD
    assert "h.slice(0, mark1) + nm.g + nm.w + h.slice(mark1)" in CARD  # names after walls and furniture in 3D
    assert "const wallLight = it =>" in CARD and "h += wallLight(it);" in CARD
    assert "wash.set(wk," in CARD and "/* 0.48 r2: a lit room is clearly lit" in CARD
    assert "room ? x0 - w - 24" in CARD


def test_round2_point_in_polygon_and_hull():
    js = r"""
const fs = require('fs');
const src = fs.readFileSync(process.argv[1], 'utf8');
const pick = (name) => {
  const i = src.indexOf(name); let d = 0;
  for (let k = src.indexOf('{', i); k < src.length; k++) { if (src[k] === '{') d++; else if (src[k] === '}') { d--; if (!d) return src.slice(i, k + 1); } }
};
const f = new Function(pick('function inPoly(') + '\n' + pick('function hullOf(') + '\nreturn { inPoly, hullOf };')();
const sq = [[0, 0], [4, 0], [4, 4], [0, 4]];
const h = f.hullOf([[0, 0], [4, 0], [4, 4], [0, 4], [2, 2], [1, 3]]);
process.stdout.write(JSON.stringify([f.inPoly(2, 2, sq), f.inPoly(5, 2, sq), f.inPoly(-1, -1, sq), h.length]));
"""
    r = subprocess.run(["node", "-e", js, str(ROOT / "custom_components/bifrost_bridge/frontend/bifrost-floor-card.js")], capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == [True, False, False, 4]
