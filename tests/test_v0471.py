"""0.47.1: polish of the map styles – real wall gaps, contour clouds, glass tiles, 3D names, high walls, narrow card, no app badge."""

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
NODE = pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")


def _fn(src: str, start: str) -> str:
    a = src.index(start)
    return src[a : src.index("\n}\n", a) + 3]


def _node(js: str):
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30, check=True).stdout
    return json.loads(out)


@NODE
def test_walls_are_cut_at_doors_and_windows():
    js = (
        "const clamp = (v, a, b) => Math.max(a, Math.min(b, v));\n"
        + _fn(CARD, "function cutWalls(")
        + "\nconst d = [1, 0], marks = [{ x: 2, y: 0, d, len: 1 }, { x: 5, y: 0.05, d, len: 0.8 }, { x: 3, y: 2, d, len: 1 }, { x: 0, y: 1, d: [0, 1], len: 1 }];"
        + "\nconst out = cutWalls([[0, 0, 8, 0]], marks, true);"
        + "\nconsole.log(JSON.stringify({ segs: out.map(g => g.map(v => +v.toFixed(2))), ext: out.every(g => g.ext === 1),"
        + " inner: cutWalls([[0, 5, 4, 5]], marks).map(g => !!g.ext) }));"
    )
    r = _node(js)
    # gaps 1.5–2.5 and 4.6–5.4; the mark 2 m away and the vertical mark do not cut this wall
    assert r["segs"] == [[0, 0, 1.5, 0], [2.5, 0, 4.6, 0], [5.4, 0, 8, 0]]
    assert r["ext"] is True and r["inner"] == [False]


def test_cut_walls_are_used_in_flat_and_3d():
    assert "f.cut = { ext: cutWalls(f.ext, f.marks, true), room: cutWalls(f.roomSegs, f.marks), iw: cutWalls(f.iw, f.marks) };" in CARD
    st = _fn(CARD, "function renderStatic(")
    assert "const cR = F.cut.room.concat(F.cut.iw), cE = F.cut.ext;" in st
    assert 'F.roomSegs.concat(F.iw).forEach(g => { h += line(P(g[0], g[1]), P(g[2], g[3]), `stroke="${c.wall}"' not in st
    dyn = _fn(CARD, "function renderDyn(")
    assert "sm3 ? [...F.cut.ext, ...F.cut.room, ...F.cut.iw]" in dyn and "markWall(mm, g, P, F, c, wz, wa, L.openings)" in dyn
    # no fake gap line on the ground colour any more
    assert 'stroke="${c.ground}" stroke-width="12"' not in _fn(CARD, "function doorSVG(")


def test_openings_use_the_state_colours():
    mw = _fn(CARD, "function markWall(")
    assert "mixHex(c.calm, c.open, Math.min(1, wa))" in mw  # threshold: calm, open = orange
    assert "winZ(m, z)" in mw and "lowWall(g, P, F, c, z, s1)" in mw and "lowWall(g, P, F, c, z, 2 * M)" in mw  # sill, lintel
    assert "lowWall(g, P, F, c, s0)" in mw  # the sill
    door = _fn(CARD, "function doorSVG(")
    assert "${opn ? col : c.calm}" in door  # open = orange arc, closed = calm
    assert "0.47.1: the window is a real gap in the wall" in CARD and "${opn ? col : c.calm}" in _fn(CARD, "function openingsSVG(")
    assert "function lowWall(g, P, F, c, z, z0) {" in CARD and "!!g.ext || F.ext.includes(g)" in CARD


@NODE
def test_window_heights():
    js = _fn(CARD, "function winZ(") + "\nconsole.log(JSON.stringify([winZ({}, 0.44), winZ({}, 1.05), winZ({ tall: true }, 1.05)].map(a => a.map(v => +v.toFixed(3)))));"
    half, high, tall = _node(js)
    assert half == [0.22, 0.44]  # half wall: sill at half its height, glass up to the top
    assert high == [0.378, 0.882]  # high wall: sill 0.9 m, glass up to 2.1 m, lintel above
    assert tall[0] == 0


def test_signal_cloud_is_contour_lines():
    cr = _fn(CARD, "function cloudRings(")
    assert "c.radio" in cr and "filter" not in cr and "stroke-dasharray" in cr
    assert 'if (X.style === "aurora") g0 += cloudRings(hd, c, sq);' in CARD


def test_glass_tiles_have_radius_22():
    assert "const GLASS_R = 22;" in CARD
    tp = _fn(CARD, "function tilePath(")
    assert "GLASS_R" in tp and "Q" in tp and "const e = 0.1" in tp
    st = _fn(CARD, "function renderStatic(")
    assert "tilePath(P, q, r)" in st and "rgbaSplit(c.floor)" in st


@NODE
def test_rgba_split():
    js = _fn(CARD, "function rgbaSplit(") + '\nconsole.log(JSON.stringify([rgbaSplit("rgba(255,255,255,.22)"), rgbaSplit("#ffffff")]));'
    assert _node(js) == [["rgb(255,255,255)", 0.22], ["#ffffff", 1]]


def test_high_walls_only_on_the_current_floor():
    assert 'function h3WallMode(mode,cur){return mode==="high"&&!cur?"half":mode;}' in HTML
    assert "top=h3WallTop(wm,front,wh)" in HTML and "wm=h3WallMode(op.walls,o.cur)" in HTML
    assert "flo.forEach(function(o){o.cur=o.fl===curF;});" in HTML
    # the card draws walls only for the shown floor; walls toward the viewer stay half (0.46 rule)
    assert 'const wallTop = (mode, front, wh) => mode === "flat" ? 0.2 : mode === "high" && !front ? wh : wh * 0.42;' in CARD
    assert "lowWall" not in _fn(CARD, "function renderStatic(")


def test_app_3d_room_names_readable():
    assert "font-size:max(calc(12px * var(--u,1)),min(calc(20px * var(--u,1)),var(--fit,99px)))" in HTML
    assert "var H3_NAME={min:12,max:20,fit:0.85};" in HTML and "function h3NameFit(name,b,k)" in HTML
    assert 'querySelectorAll("svg.hmsvg,svg.h3svg")' in HTML and "text.h3rn[data-w]" in HTML
    assert "+nameL;}" in HTML  # names after the walls of their floor


def test_app_has_no_floor_badge_card_keeps_it():
    assert "fsw-badge" not in HTML
    assert 'id="fbadge"' in CARD or "fbadge" in CARD


def test_narrow_card_is_calm():
    assert "return out.slice(0, X.small ? 1 : 3);" in CARD
    assert 'class="calmdot"' in CARD and "if (!act && X && X.small && X.pxk" in CARD
    # the symbols stay 20–28 px
    assert "12 * clamp(r / 12.5, 0.85, 1.12) / X.pxk" in CARD


def test_design_and_card_doc():
    design = (ROOT / "DESIGN.md").read_text(encoding="utf-8")
    assert "0.47.1" in design and "12–20 px" in design


def test_version_and_changelog():
    from bifrost_app import __version__

    assert __version__ == "0.47.1"
    assert 'const CARD_VERSION = "0.47.1"' in CARD
    assert 'version: "0.47.1"' in (ROOT / "bifrost" / "config.yaml").read_text(encoding="utf-8")
    assert json.loads((CC / "manifest.json").read_text(encoding="utf-8"))["version"] == "0.47.1"
    assert 'VERSION = "0.47.1"' in (CC / "const.py").read_text(encoding="utf-8")
    log = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [0.47.1] – 2026-12-03" in log
    assert log == (ROOT / "bifrost" / "CHANGELOG.md").read_text(encoding="utf-8")
    docs = (ROOT / "bifrost" / "DOCS.md").read_text(encoding="utf-8")
    assert "### New in 0.47.1" in docs and "### Neu in 0.47.1" in docs
    assert re.search(r"0\.47\.1", (ROOT / "NEXT.md").read_text(encoding="utf-8"))
