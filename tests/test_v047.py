"""0.47: floor switch – the current floor big, the other floors as small previews on the left (app live map and card)."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CC = ROOT / "custom_components" / "bifrost_bridge"
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
CARD = (CC / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")
DEMO = (ROOT / "tools" / "card_demo.html").read_text(encoding="utf-8")
NODE = pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")

# example houses: (name, level, outside only)
H3 = [("Untergeschoss", -1, False), ("Erdgeschoss", 0, False), ("Obergeschoss", 1, False)]
H5 = [("Erdgeschoss", 0, False), ("Garten", 0, True), ("Obergeschoss", 1, False), ("Keller", -1, False), ("Dachgeschoss", 2, False)]
H2 = [("Erdgeschoss", 0, False), ("Obergeschoss", 1, False)]


def ref_order(floors, cur):
    """The rule in plain Python: higher floors at the top, lower floors at the bottom, the nearest next to the middle."""
    lv = {n: (-0.5 if o else lv0) for n, lv0, o in floors}
    rest = sorted((f for f in floors if f[0] != cur), key=lambda f: (-lv[f[0]], floors.index(f)))
    return [f[0] for f in rest if lv[f[0]] > lv[cur]], [f[0] for f in rest if lv[f[0]] <= lv[cur]]


def _between(src: str, start: str, end: str) -> str:
    a = src.index(start)
    return src[a : src.index(end, a)]


def _cut_card() -> str:
    a = CARD.index("function floorLevel(f)")
    b = CARD.index("function floorStep(")
    return CARD[a : CARD.index("\n", b) + 1]


def app_code() -> str:
    a = HTML.index("function fswLevel(f)")
    b = HTML.index("function fswShort(")
    return HTML[a : HTML.index("}\n", HTML.index("\n", b) + 1) + 2]


def run_node(js: str):
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30, check=True).stdout  # noqa: S603, S607
    return json.loads(out)


def both_orders(floors, cur, steps=()):
    fl = [{"fi": i, "name": n, "level": lv, "outOnly": o} for i, (n, lv, o) in enumerate(floors)]
    js = (
        _cut_card()
        + app_code()
        + f"\nconst FL = {json.dumps(fl)}, C = FL.find(f => f.name === {json.dumps(cur)});"
        + "\nconst nm = o => [o.up.map(f => f.name), o.down.map(f => f.name)];"
        + "\nconst st = (fn, d) => { const f = fn(FL, C, d); return f ? f.name : null; };"
        + "\nconsole.log(JSON.stringify({card: nm(floorSwitchOrder(FL, C)), app: nm(fswOrder(FL, C)),"
        + " cup: st(floorStep, 1), cdn: st(floorStep, -1), aup: st(fswStep, 1), adn: st(fswStep, -1)}));"
    )
    return run_node(js)


# ---------- one order rule ----------
@NODE
@pytest.mark.parametrize(
    "floors,cur",
    [(H3, "Erdgeschoss"), (H3, "Untergeschoss"), (H3, "Obergeschoss"), (H2, "Erdgeschoss"), (H2, "Obergeschoss")] + [(H5, n) for n, _, _ in H5],
)
def test_preview_order_is_the_same_in_card_and_app(floors, cur):
    r = both_orders(floors, cur)
    up, down = ref_order(floors, cur)
    assert r["card"] == r["app"] == [up, down]
    # arrow up = the nearest higher floor (last in the top group); arrow down = the nearest lower floor
    assert r["cup"] == r["aup"] == (up[-1] if up else None)
    assert r["cdn"] == r["adn"] == (down[0] if down else None)


@NODE
def test_order_for_ug_eg_og():
    r = both_orders(H3, "Erdgeschoss")
    assert r["card"] == [["Obergeschoss"], ["Untergeschoss"]]
    r = both_orders(H3, "Untergeschoss")
    assert r["card"] == [["Obergeschoss", "Erdgeschoss"], []]  # EG next to the middle
    r = both_orders(H3, "Obergeschoss")
    assert r["card"] == [[], ["Erdgeschoss", "Untergeschoss"]]


@NODE
def test_order_for_many_floors_with_outside_only():
    r = both_orders(H5, "Erdgeschoss")
    # garden (outside only) counts as -0.5: below EG, above the cellar
    assert r["card"] == [["Dachgeschoss", "Obergeschoss"], ["Garten", "Keller"]]
    assert r["cup"] == "Obergeschoss" and r["cdn"] == "Garten"


# ---------- short names ----------
@NODE
def test_short_names_match_the_card():
    names = ["Erdgeschoss", "Obergeschoss", "Untergeschoss", "Dachgeschoss", "Ground floor", "Basement", "EG", "Annex West"]
    names += ["Outside", "Ground level annex", "Wintergarten"]
    helpers = 'const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);\nconst lc = s => String(s || "").trim().toLowerCase();\n'
    card_short = run_node(helpers + _between(CARD, "function shortName(", "\n}") + "\n}\nconsole.log(JSON.stringify(" + json.dumps(names) + ".map(shortName)));")
    app_short = run_node(app_code() + "\nconsole.log(JSON.stringify(" + json.dumps(names) + ".map(fswShort)));")
    assert app_short == card_short
    assert app_short[:4] == ["EG", "OG", "UG", "DG"]


# ---------- markup, aria, keyboard ----------
def test_card_previews_are_buttons_with_aria_label():
    assert 'aria-label="${esc(lb)}"' in CARD and 'lb = tx("floorGo", { f: f.name })' in CARD
    assert 'id="mapbox" tabindex="0" aria-keyshortcuts="ArrowUp ArrowDown"' in CARD
    assert '$("#mapbox").addEventListener("keydown", e => this._floorKey(e));' in CARD
    key = _between(CARD, " _floorKey(e) {", "\n }\n")
    assert 'e.key !== "ArrowUp" && e.key !== "ArrowDown"' in key
    assert "INPUT|SELECT|TEXTAREA" in key and "e.preventDefault()" in key
    assert 'k.style === "stack"' in key  # the stacked 3D view keeps its own look


def test_app_previews_are_buttons_with_aria_label():
    assert '<button type="button" class="fsw-pv" data-fsw="' in HTML
    assert "aria-label=\"'+esc(lb)+'\"" in HTML and 'fmtK("fsw_go",{f:fl.name' in HTML
    assert 'class="fsw" id="fsw" tabindex="0" aria-keyshortcuts="ArrowUp ArrowDown"' in HTML
    key = _between(HTML, "function fswKey(e){", "\nfunction hmBindLive")
    assert 'e.key!=="ArrowUp"&&e.key!=="ArrowDown"' in key
    assert 'tg==="INPUT"||tg==="SELECT"||tg==="TEXTAREA"' in key
    assert "box.contains(e.target)" in key  # only when the map has the focus
    assert "if(!V4.hmFs&&!V4.medit&&fswKey(e))return;" in HTML
    # the key handler is bound in the live map too, not only in the editor
    assert _between(HTML, "function hmBindLive(){", "\n  var box=").count('document.addEventListener("keydown",hmKey)') == 1


# ---------- animation and reduced motion ----------
def test_card_animation_and_reduced_motion():
    sf = _between(CARD, " _setFloor(fi, from) {", " _floorKey(e) {")
    assert '"(prefers-reduced-motion: reduce)"' in sf
    assert "duration: red ? 150 : 300" in sf and "duration: red ? 150 : 500" in sf
    assert "red ? [{ opacity: 1 }, { opacity: 0 }]" in sf and "red ? [{ opacity: 0 }, { opacity: 1 }]" in sf
    assert "scale(.18)" in sf and "cubic-bezier(.2,.8,.2,1)" in sf
    assert "if (!svg || !svg.animate) { go(); return; }" in sf


def test_app_animation_and_reduced_motion():
    go = _between(HTML, "function fswGo(name,from){", "\nfunction fswKey")
    assert "red=HM_RM()" in go
    assert "duration:red?150:300" in go and "duration:red?150:500" in go
    assert "red?[{opacity:1},{opacity:0}]" in go and "red?[{opacity:0},{opacity:1}]" in go
    assert "scale(.18)" in go and "cubic-bezier(.2,.8,.2,1)" in go
    assert "if(!mn||!mn.animate){go();return;}" in go
    assert "@media (prefers-reduced-motion:reduce){.fsw-main{animation:none!important}}" in HTML


# ---------- one floor: no switch ----------
def test_no_switch_with_one_floor():
    assert 'mode==="live"&&FL.length>1&&cols===1' in HTML  # the option "side by side" keeps the grid
    assert 'const on = k.layers.floors && k.floors.length > 1 && k.style !== "stack"' in CARD
    assert 'bd.hidden = !(k.floors.length > 1 && k.style !== "stack")' in CARD
    assert "if (!k.F || k.floors.length < 2" in CARD


# ---------- 390 px ----------
def test_compact_layout_at_phone_width():
    assert "@media (max-width:600px){.fsw{grid-template-columns:52px minmax(0,1fr)" in HTML and ".fsw-pv svg{display:none}" in HTML
    assert '.fcard[data-size="xs"] .rail svg{display:none}' in CARD
    assert "A = [rr + aw / 2, ah / 2]" in CARD  # the map moves right of the rail and is never covered


# ---------- texts ----------
def test_texts_in_german_and_english():
    for key in ("fsw_go:", "fsw_others:", "fsw_aria:"):
        assert HTML.count(key) == 2, key
    assert 'fsw_go:"Zu {f} wechseln"' in HTML and 'fsw_go:"Go to {f}"' in HTML
    assert CARD.count("floorGo: ") == 2
    assert 'floorGo: "Zu {f} wechseln"' in CARD and 'floorGo: "Go to {f}"' in CARD
    assert "Other floors small on the left" in CARD and "Andere Stockwerke klein links" in CARD


def test_demo_has_two_and_three_floors():
    assert "/floors=2/.test(location.search)" in DEMO and "/house=gross/.test(location.search)" in DEMO
    assert len(re.findall(r'\{ name: "(Untergeschoss|Erdgeschoss|Obergeschoss)", level: -?\d', DEMO)) >= 3


def test_version_and_changelog():
    from bifrost_app import __version__

    assert __version__ == "0.47.0"
    assert 'const CARD_VERSION = "0.47.0"' in CARD
    assert 'version: "0.47.0"' in (ROOT / "bifrost" / "config.yaml").read_text(encoding="utf-8")
    assert json.loads((CC / "manifest.json").read_text(encoding="utf-8"))["version"] == "0.47.0"
    assert 'VERSION = "0.47.0"' in (CC / "const.py").read_text(encoding="utf-8")
    log = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [0.47.0] – 2026-12-03" in log
    assert log == (ROOT / "bifrost" / "CHANGELOG.md").read_text(encoding="utf-8")
    docs = (ROOT / "bifrost" / "DOCS.md").read_text(encoding="utf-8")
    assert "### New in 0.47" in docs and "### Neu in 0.47" in docs
