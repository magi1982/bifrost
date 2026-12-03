"""0.46: 3D map styles Diorama and Clay model, the pin rule, and the 3D options Stand and Walls."""

import importlib
import json
import re
import shutil
import subprocess
import sys
import types
from pathlib import Path

import pytest

from bifrost_app import housemap

ROOT = Path(__file__).resolve().parent.parent
CC = ROOT / "custom_components" / "bifrost_bridge"
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
CARD = (CC / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")
DEMO = (ROOT / "tools" / "card_demo.html").read_text(encoding="utf-8")
_pkg = types.ModuleType("bbridge")
_pkg.__path__ = [str(CC)]
sys.modules.setdefault("bbridge", _pkg)
card = importlib.import_module("bbridge.card")
ISLAND = {"kind": "island", "r": [2.0, 2.0, 2.0, 0.9]}
WALLS = [[0, 0, 10, 0], [0, 0, 0, 8], [10, 0, 10, 8], [0, 8, 10, 8]]


def js_list(t):
    return '["' + '", "'.join(t) + '"]'


def js_obj(text: str) -> dict:
    return {k: float(v) for k, v in re.findall(r"(\w+): ?([0-9.]+)", text)}


# ---------- lists in sync ----------
def test_style_lists_are_the_same_in_app_card_and_bridge():
    assert housemap.MAP_STYLES == ("signal", "glass", "diorama", "clay")
    assert housemap.MAP_STYLES_3D == ("diorama", "clay")
    assert card.MAP_STYLE_IDS == housemap.MAP_STYLES
    assert f"const MAP_STYLES = {js_list(housemap.MAP_STYLES)};" in CARD
    assert "var MAP_STYLES=[" + ",".join(f'"{s}"' for s in housemap.MAP_STYLES) + "]" in HTML
    assert 'MAP_STYLES_3D=["diorama","clay"]' in HTML
    assert f"const WALL_MODES = {js_list(housemap.WALL_MODES)};" in CARD
    assert 'WALL_MODES=["flat","half","high"]' in HTML
    # the card maps both 3D looks to the 3D model; "modell" stays (the model in the preset colours)
    m = re.search(r"const CFG2INT = \{([^}]*)\};", CARD).group(1)
    names = dict(re.findall(r'(\w+): "(\w+)"', m))
    assert names["diorama"] == names["clay"] == names["modell"] == "iso"
    assert 'const STYLE_CARDS = ["signal", "glass", "diorama", "clay", "modell", "stockwerke", "rueckblick"];' in CARD
    assert 'data-style="diorama"' in DEMO and 'data-style="clay"' in DEMO


def test_furniture_heights_and_pin_constants_match():
    card_h = js_obj(re.search(r"const FURN_H = \{([^}]*)\};", CARD).group(1))
    app_h = js_obj(re.search(r"var H3_FURN_H=\{([^}]*)\};", HTML).group(1))
    assert card_h == app_h == {k: float(v) for k, v in housemap.FURN_H.items()}
    for k in ("pool", "pergola", "jacuzzi", "car", "cupboard"):
        assert k not in housemap.FURN_H  # no furniture for a pin (cupboard = wall height)
    assert "const PIN_HEAD = 1.55, PIN_PERSON = 1.75, PIN_MIN = 0.45;" in CARD and "const PIN_GAP = 0.25;" in CARD
    assert "H3_PIN={head:1.55,person:1.75,min:0.45,gap:0.25}" in HTML
    assert (housemap.PIN_HEAD, housemap.PIN_PERSON, housemap.PIN_MIN, housemap.PIN_GAP) == (1.55, 1.75, 0.45, 0.25)


# ---------- the 3D options ----------
def test_view_options_validate_stand_and_walls():
    assert housemap.view_options(None) == {"stand": True, "walls": "half"}
    assert housemap.view_options({"stand": False, "walls": "high"}) == {"stand": False, "walls": "high"}
    for bad in ({"stand": "no"}, {"stand": 0}, {"walls": "tall"}, {"walls": "<b>"}, {"walls": 2}, [], "x"):
        with pytest.raises(ValueError):
            housemap.view_options(bad)
    # card YAML: the same checks, clear errors in both languages
    assert 'if (config.stand != null) { if (typeof config.stand !== "boolean") fail("errStand");' in CARD
    assert 'if (config.walls != null) { if (!WALL_MODES.includes(config.walls)) fail("errWalls");' in CARD
    assert 'errStand: "stand must be true or false", errWalls: "walls must be flat, half or high"' in CARD
    assert 'errStand: "stand muss true oder false sein", errWalls: "walls muss flat, half oder high sein"' in CARD
    # stored view: only valid values come back from local storage
    assert 'if (typeof o.stand === "boolean") ov.stand = o.stand;' in CARD and "if (WALL_MODES.includes(o.walls)) ov.walls = o.walls;" in CARD
    assert 'k.stand = e.stand !== false; k.walls = WALL_MODES.includes(e.walls) ? e.walls : "half";' in CARD
    # app: per device, in local storage with try/catch (hmPref/hmSetPref)
    assert 'hmPref("map.stand","on")!=="off"' in HTML and 'hmPref("map.walls","half")' in HTML
    assert 'if(WALL_MODES.indexOf(b.dataset.mbw)<0)return;hmSetPref("map.walls",b.dataset.mbw)' in HTML
    assert "function hmPref(k,def){try{" in HTML and "function hmSetPref(k,v){try{" in HTML


def test_wall_heights_flat_half_high():
    assert housemap.wall_top("flat", False) == 0.2 and housemap.wall_top("flat", True) == 0.2
    assert housemap.wall_top("half", False) == pytest.approx(1.05) and housemap.wall_top("half", True) == pytest.approx(1.05)
    assert housemap.wall_top("high", False) == 2.5
    assert housemap.wall_top("high", True) == pytest.approx(1.05)  # a wall toward the viewer stays half
    assert housemap.wall_top("high", False, 2.7) == 2.7
    assert 'const wallTop = (mode, front, wh) => mode === "flat" ? 0.2 : mode === "high" && !front ? wh : wh * 0.42;' in CARD
    assert 'function h3WallTop(mode,front,wh){return mode==="flat"?0.2:mode==="high"&&!front?wh:wh*0.42;}' in HTML
    assert "h += lowWall(g, P, F, c, wz)" in CARD and "bt = P(g[2], g[3], wz), atp = P(g[0], g[1], wz)" in CARD


# ---------- pin rule ----------
def test_pin_on_a_kitchen_island_stands_on_it():
    p = housemap.pin_place([ISLAND], 3.0, 2.4)
    assert p["foot"] == pytest.approx(0.92) and p["head"] == pytest.approx(1.55) and p["stand"]
    floor = housemap.pin_place([ISLAND], 6.0, 5.0)
    assert floor["foot"] == 0 and floor["head"] == p["head"]  # every head at the same height
    person = housemap.pin_place([ISLAND], 6.0, 5.0, person=True)
    assert person["head"] == pytest.approx(1.75)  # people a bit higher


def test_pin_stand_is_at_least_045_above_high_furniture():
    p = housemap.pin_place([{"kind": "wardrobe", "r": [1, 1, 2, 0.6]}], 2, 1.3)
    assert p["foot"] == 2 and p["head"] == pytest.approx(2.45)
    c = housemap.pin_place([{"kind": "cupboard", "r": [1, 1, 2, 0.6]}], 2, 1.3, wall_h=2.7)
    assert c["foot"] == 2.7 and c["head"] == pytest.approx(3.15)


def test_pool_and_pergola_are_no_furniture():
    for kind in ("pool", "pergola", "jacuzzi", "car"):
        assert housemap.pin_place([{"kind": kind, "r": [0, 0, 5, 5]}], 2, 2)["foot"] == 0


def test_stand_off_floats_with_a_shadow_dot():
    p = housemap.pin_place([ISLAND], 3.0, 2.4, stand=False)
    assert p["stand"] is False and p["shadow"] is True and p["head"] == pytest.approx(1.55)
    assert "if (X.stand !== false) sv += line(fo, hd," in CARD  # card: stand only when on, the shadow dot always
    assert '(op.stand?\'<line class="h3st"' in HTML


def test_pin_is_never_in_a_wall():
    x, y = housemap.pin_nudge(WALLS, 0.05, 4.0)
    assert x == pytest.approx(0.25) and y == pytest.approx(4.0)
    x, y = housemap.pin_nudge(WALLS, 5.0, 7.9)
    assert y == pytest.approx(7.75)
    assert housemap.pin_nudge(WALLS, 5.0, 4.0) == (5.0, 4.0)
    p = housemap.pin_place([], 9.98, 4.0, walls=WALLS)
    assert p["x"] == pytest.approx(9.75)


@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
def test_card_js_pin_rule_matches_python():
    a = CARD.index("const FURN_H = {")
    b = CARD.index("}", CARD.index("function pinNudge(")) + 1
    b = CARD.index("\n}", b - 1) + 2
    code = CARD[a:b]
    fl = {"wh": 2.5 * 0.42, "furn": [ISLAND, {"kind": "pool", "r": [0, 0, 9, 9]}]}
    js = (
        code
        + f"\nconst F = {json.dumps(fl)};"
        + "\nconst ft = furnTop(F, 3, 2.4), q = pinNudge("
        + json.dumps(WALLS)
        + ", 0.05, 4);"
        + "\nconsole.log(JSON.stringify([ft, pinHead(ft, false), pinHead(0, true), wallTop('high', true, 2.5), wallTop('high', false, 2.5), wallTop('flat', false, 2.5), q]));"
    )
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30, check=True).stdout  # noqa: S603, S607
    ft, head, person, front, high, flat, q = json.loads(out)
    assert ft == pytest.approx(housemap.furn_top(fl["furn"], 3, 2.4))
    assert head == pytest.approx(housemap.pin_place(fl["furn"], 3, 2.4)["head"])
    assert person == pytest.approx(housemap.PIN_PERSON)
    assert (front, high, flat) == (pytest.approx(housemap.wall_top("high", True)), housemap.wall_top("high", False), 0.2)
    assert q == pytest.approx(list(housemap.pin_nudge(WALLS, 0.05, 4)))


def test_pins_use_the_rule_at_every_device_in_3d():
    for snip in (
        "[p, ps] = pin3(q[0], q[1]), ok = M.on",  # presence
        "[p, ps] = pin3(q[0], q[1]), age = motionAge(M, now)",  # motion
        "[tvp, ps] = pin3(q[0], q[1]);",  # tv
        "[sp, ps] = pin3(q[0], q[1]);",  # music
        "const [p, ps] = pin3(g.x, g.y);",  # receivers
        ": pin3(d.x, d.y);",  # Bluetooth devices
        "const [hd, ps] = pin3(w.x, w.y, 0, true);",  # people
    ):
        assert snip in CARD, snip
    assert 'h += topL; topL = ""; h += pinL; pinL = "";' in CARD  # pins after the walls
    assert "H3_PINS+=pins.map" in HTML  # app: pins after all floors


# ---------- looks ----------
def test_looks_and_icon_designs():
    assert "const LOOKS = { diorama: { tint: true, glow: false, solid: true, simple: true }, clay: { tint: false, glow: false, solid: true, simple: true } };" in CARD
    assert 'const LOOK_ICON = { diorama: "drop", clay: "clay" };' in CARD
    assert 'if (X && X.look && X.style === "iso" && LOOK_ICON[X.look]) return LOOK_ICON[X.look];' in CARD
    assert 'var ist=look==="diorama"?"drop":"clay";' in HTML
    # Clay model: matt white, no room colours – only states have colour
    assert 'if (X && X.look === "clay" && style === "iso") Object.assign(c, CLAY[mode]);' in CARD
    assert 'act?"color-mix(in srgb,"+sc+" 32%,var(--h3clay))":"var(--h3clay)"' in HTML
    assert 'sv==="open"?"var(--open)":sv==="light"?"var(--lightc)":"var(--motion)"' in HTML  # the 0.42 state colours
    # Diorama: strong room colours, white walls, real openings
    assert 'X && X.look === "diorama" && X.style === "iso" ? (c.mode === "dark" ? .62 : .58)' in CARD
    assert ".h3f polygon.h3gl.open{fill:var(--open)" in HTML and ".h3f .h3th{stroke:var(--open)" in HTML
    assert 'if(u.kind==="bed")' in HTML  # beds with pillows


def test_texts_de_and_en():
    for key in ("ms_diorama:", "ms_diorama_hint:", "ms_clay:", "ms_clay_hint:", "mb_stand:", "mb_stand_hint:", "mb_walls:", "mb_w_flat:", "mb_w_half:", "mb_w_high:"):
        assert HTML.count(key) == 2, key
    assert 'ms_clay:"Ton-Modell"' in HTML and 'ms_clay:"Clay model"' in HTML
    for key in ("st_diorama:", "sub_diorama:", "st_clay:", "sub_clay:", "hStand:", "dStand:", "hWalls:", "wFlat:", "wHalf:", "wHigh:"):
        assert CARD.count(key) == 2, key
    assert 'st_clay: "Ton-Modell"' in CARD and 'st_clay: "Clay model"' in CARD


def test_yaml_shows_the_3d_keys():
    assert "y += `stand: ${this._k.stand}\\nwalls: ${this._k.walls}\\n`;" in CARD
    assert "style: ${this._k.look || INT2CFG[this._k.style]" in CARD


def test_version_and_changelog():
    from bifrost_app import __version__

    assert __version__ == "0.46.0"
    assert 'const CARD_VERSION = "0.46.0"' in CARD
    assert 'version: "0.46.0"' in (ROOT / "bifrost" / "config.yaml").read_text(encoding="utf-8")
    assert json.loads((CC / "manifest.json").read_text(encoding="utf-8"))["version"] == "0.46.0"
    assert 'VERSION = "0.46.0"' in (CC / "const.py").read_text(encoding="utf-8")
    log = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [0.46.0] – 2026-12-03" in log
    assert log == (ROOT / "bifrost" / "CHANGELOG.md").read_text(encoding="utf-8")
    docs = (ROOT / "bifrost" / "DOCS.md").read_text(encoding="utf-8")
    assert "### New in 0.46" in docs and "### Neu in 0.46" in docs
