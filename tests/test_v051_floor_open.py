"""0.51 F: floor openings – the stair hole from linked stairs, the "Floor opening" tool, validation, locating, card and 3D."""

import importlib
import json
import shutil
import subprocess
import sys
import types
from datetime import UTC, datetime
from pathlib import Path

import pytest

from bifrost_app import cardfeed, housemap
from bifrost_app import gridloc as gl

ROOT = Path(__file__).resolve().parent.parent
CC = ROOT / "custom_components" / "bifrost_bridge"
_pkg = types.ModuleType("bbridge")
_pkg.__path__ = [str(CC)]
sys.modules.setdefault("bbridge", _pkg)
card = importlib.import_module("bbridge.card")
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
CARD_JS = (CC / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")
NOW = datetime(2026, 12, 3, 20, 0, tzinfo=UTC)
FLOORS = {"Ground": ["Hall", "Living"], "Upper": ["Gallery", "Room"]}


def ground(**kw):
    m = {
        "w": 12,
        "h": 8,
        "rooms": [{"area": "Hall", "rects": [[0, 0, 6, 8]]}, {"area": "Living", "rects": [[6, 0, 6, 8]]}],
        "stairs": [[1.0, 3.0, 3.6, 1.2]],
        "stair_info": [{"dir": "up", "to": "Upper"}],
    }
    m.update(kw)
    return m


def upper(**kw):
    m = {"w": 12, "h": 8, "rooms": [{"area": "Gallery", "rects": [[0, 0, 6, 8]]}, {"area": "Room", "rects": [[6, 0, 6, 8]]}], "stairs": []}
    m.update(kw)
    return m


def floors(g=None, u=None):
    return [{"name": "Ground", "level": 0, "map": g or ground()}, {"name": "Upper", "level": 1, "map": u or upper()}]


# --- the automatic stair hole ------------------------------------------------------------------------
def test_auto_hole_from_linked_stairs_same_place():
    auto = housemap.auto_floor_open(floors())
    assert auto["Ground"] == []
    assert auto["Upper"] == [{"rect": [1.0, 3.0, 3.6, 1.2], "kind": "stair", "auto": True}]


def test_auto_hole_follows_the_floor_position():
    # the upper floor is shifted by 1 m to the right in the house frame → the hole lies 1 m further left on it
    u = upper(align={"turn": 0, "dx": 1.0, "dy": 0.0})
    hole = housemap.auto_floor_open(floors(u=u))["Upper"][0]["rect"]
    assert hole == [0.0, 3.0, 3.6, 1.2]
    # turned by 90°: the long stair becomes a tall hole, the frame point of each corner stays the same
    u = upper(align={"turn": 90, "dx": 0.0, "dy": 0.0}, w=12, h=12, rooms=[{"area": "Gallery", "rects": [[2, 0, 8, 12]]}])
    hole = housemap.auto_floor_open(floors(u=u))["Upper"][0]["rect"]
    assert hole[2] == pytest.approx(1.2) and hole[3] == pytest.approx(3.6)
    um = u
    for fx, fy in ((1.0, 3.0), (4.6, 4.2)):
        bx, by = housemap.from_frame(um, *housemap.to_frame(ground(), fx, fy))
        assert hole[0] - 0.01 <= bx <= hole[0] + hole[2] + 0.01 and hole[1] - 0.01 <= by <= hole[1] + hole[3] + 0.01


def test_frame_round_trip():
    m = upper(align={"turn": 270, "dx": 2.5, "dy": -1.0, "scale": 1.1})
    for x, y in ((0, 0), (3.3, 7.1), (11, 2)):
        assert housemap.from_frame(m, *housemap.to_frame(m, x, y)) == pytest.approx((x, y))


def test_auto_hole_without_to_goes_to_the_next_floor_up_and_down_stairs_are_the_hole():
    g = ground(stair_info=[{"dir": "up"}])
    assert housemap.auto_floor_open(floors(g=g))["Upper"][0]["rect"] == [1.0, 3.0, 3.6, 1.2]
    # a stair drawn on the upper floor that goes down is itself the hole (no copy on the ground floor)
    g = ground(stairs=[], stair_info=[])
    u = upper(stairs=[[7.0, 1.0, 1.0, 3.0]], stair_info=[{"dir": "down"}])
    auto = housemap.auto_floor_open(floors(g=g, u=u))
    assert auto["Upper"] == [{"rect": [7.0, 1.0, 1.0, 3.0], "kind": "stair", "auto": True}] and auto["Ground"] == []
    # both drawn (up below, down above at the same place) → one hole, not two
    u = upper(stairs=[[1.0, 3.0, 3.6, 1.2]], stair_info=[{"dir": "down"}])
    assert len(housemap.auto_floor_open(floors(u=u))["Upper"]) == 1


def test_no_floor_above_no_hole_and_clamped_to_the_floor():
    assert housemap.auto_floor_open([{"name": "Ground", "level": 0, "map": ground()}]) == {"Ground": []}
    u = upper(align={"turn": 0, "dx": 3.0, "dy": 0.0})  # the hole would start at −2 m → cut at the floor edge
    hole = housemap.auto_floor_open(floors(u=u))["Upper"][0]["rect"]
    assert hole[0] == 0.0 and hole[2] == pytest.approx(1.6)


def test_stored_list_wins_even_empty():
    assert housemap.floor_open_of(floors())["Upper"][0]["auto"] is True
    own = [{"rect": [8, 1, 2, 2], "kind": "open"}]
    assert housemap.floor_open_of(floors(u=upper(floor_open=own)))["Upper"] == own
    assert housemap.floor_open_of(floors(u=upper(floor_open=[])))["Upper"] == []  # deleted = no hole comes back


# --- validation (app) ---------------------------------------------------------------------------------
def test_validation_inside_count_kind_size():
    _, m = housemap.validate_map({"floor": "Upper", **upper(floor_open=[{"rect": [1, 3, 3.6, 1.2], "kind": "stair"}])}, FLOORS)
    assert m["floor_open"] == [{"rect": [1.0, 3.0, 3.6, 1.2], "kind": "stair"}]
    _, m = housemap.validate_map({"floor": "Upper", **upper()}, FLOORS)
    assert "floor_open" not in m  # missing = automatic
    _, m = housemap.validate_map({"floor": "Upper", **upper(floor_open=[])}, FLOORS)
    assert m["floor_open"] == []
    bad = [
        [{"rect": [10, 1, 4, 2], "kind": "open"}],  # outside the floor
        [{"rect": [1, 1, 2, 2], "kind": "hole"}],  # unknown kind
        [{"rect": [1, 1, 0.2, 2], "kind": "open"}],  # too small
        [{"rect": [1, 1], "kind": "open"}],
        ["x"],
        [{"rect": [1, 1, 1, 1], "kind": "open"}] * 21,  # too many
        "x",
    ]
    for fo in bad:
        with pytest.raises(ValueError):
            housemap.validate_map({"floor": "Upper", **upper(floor_open=fo)}, FLOORS)


def test_clean_keeps_the_list():
    assert housemap.clean(upper(floor_open=[{"rect": [1, 1, 1, 1], "kind": "open"}]), ["Gallery", "Room"])["floor_open"] == [{"rect": [1, 1, 1, 1], "kind": "open"}]
    assert "floor_open" not in housemap.clean(upper(), ["Gallery", "Room"])


# --- locating -------------------------------------------------------------------------------------------
def test_room_at_is_none_in_an_opening():
    m = upper(floor_open=[{"rect": [1, 3, 3.6, 1.2], "kind": "stair"}])
    assert housemap.room_at(m, 2, 3.5) is None  # motion here = on the stairs, not in the gallery
    assert housemap.room_at(m, 2, 6) == "Gallery"


def _cells(g, floor):
    return [(g.cx[k], g.cy[k], g.stair[k]) for k in range(len(g.cf)) if g.cf[k] == floor]


def test_no_room_cells_in_an_open_space_and_stair_cells_in_a_stair_hole():
    gw = {"a": {"floor": "Ground", "x": 2, "y": 2}, "b": {"floor": "Upper", "x": 9, "y": 6}}
    maps = {"Ground": ground(), "Upper": upper(floor_open=[{"rect": [7, 1, 3, 3], "kind": "open"}])}
    g = gl.Grid(maps, {"Ground": 0, "Upper": 1}, gw, cell=1.0, garden=0)
    up = _cells(g, "Upper")
    assert up and not [c for c in up if 7 < c[0] < 10 and 1 < c[1] < 4]  # nobody stands in the open space
    # the automatic stair hole: its cells stay, as stair cells (the way between the floors)
    maps = {"Ground": ground(), "Upper": upper()}
    g = gl.Grid(maps, {"Ground": 0, "Upper": 1}, gw, cell=1.0, garden=0)
    hole = [c for c in _cells(g, "Upper") if 1 <= c[0] <= 4.6 and 3 <= c[1] <= 4.2]
    assert hole and all(c[2] for c in hole)
    assert not any(c[2] for c in _cells(g, "Upper") if c[0] > 6)


# --- card feed and bridge -------------------------------------------------------------------------------
def test_cardfeed_sends_the_openings_and_the_bridge_accepts_them():
    out = cardfeed.map_payload(floors(), None, NOW)["floors"]
    up = next(f for f in out if f["name"] == "Upper")
    assert up["floor_open"] == [{"rect": [1.0, 3.0, 3.6, 1.2], "kind": "stair"}]
    assert "floor_open" not in next(f for f in out if f["name"] == "Ground")
    c = card.clean_map({"floors": [up]})["floors"][0]
    assert c["floor_open"] == [{"rect": [1.0, 3.0, 3.6, 1.2], "kind": "stair"}]
    for bad in ([{"rect": [1, 1, 1, 1], "kind": "pit"}], ["x"], [{"rect": [1, 1, 1, 1]}]):
        with pytest.raises(card.CardDataError):
            card.clean_map({"floors": [{**up, "floor_open": bad}]})


def test_live_view_offers_the_suggestion(tmp_path):
    sys.path.insert(0, str(ROOT / "tests"))
    from demo import build, demo_bluetooth, tr

    svc = build(str(tmp_path / "d.db"))
    demo_bluetooth(svc)  # the demo has a stair from the ground floor to the upper floor
    v = svc.live_view()
    lay = v["layouts"][tr("Upper floor")]
    assert lay["floor_open_auto"] and lay["floor_open_auto"][0]["kind"] == "stair"
    assert v["layouts"][tr("Ground floor")]["floor_open_auto"] == []


# --- app UI ------------------------------------------------------------------------------------------------
def test_app_editor_tool_texts_and_layers():
    assert '["fopen","fopen","hmt"]' in HTML and "ICON.fopen=" in HTML
    assert "+stairs+foSvg(d,fl,m,k,E)+heat+" in HTML  # 2D: after the stairs
    assert "floor_open:Array.isArray(m.floor_open)" in HTML  # saved only when the owner changed it
    assert "function foEnsure()" in HTML and 'data-fo="' in HTML and 'id="peFoReset"' in HTML
    assert "mask=\"url(#'+o.foMask+')\"" in HTML and "foRailEdges(m,f)" in HTML  # 3D: standard and both look styles
    for lang in ("de", "en"):
        blk = HTML.split(f"Object.assign(TX.{lang},{{pe_t_fopen:")[1].split("});")[0]
        for k in ("hm_how_fopen", "fo_stair", "fo_open", "fo_kind", "fo_auto_s", "fo_auto_hint", "fo_reset", "fo_none", "fo_hint_stair", "fo_hint_open"):
            assert k + ":" in blk, (lang, k)
    assert "Bodenöffnung" in HTML and "Treppenloch" in HTML and "Luftraum" in HTML


def test_glossary_words():
    g = (ROOT / "GLOSSARY.md").read_text(encoding="utf-8")
    for w in ("Bodenöffnung", "floor opening", "Treppenloch", "stair hole", "Luftraum", "open space"):
        assert w in g


# --- card: the hole in every style -------------------------------------------------------------------------
def test_card_parses_and_draws_in_every_style():
    assert "const fopen = (Array.isArray(f.floor_open)" in CARD_JS and "fopen: fd.fopen || []" in CARD_JS
    rs = CARD_JS.split("function renderStatic(")[1].split("\nfunction ")[0]
    assert "floorOpenSVG(F, o, pr, c)" in rs and "railSVG(g, pr, c)" in rs  # renderStatic draws every style (standard, clay, diorama; 2D and 3D)


def _between(src, start, end="\n}\n"):
    i = src.index(start)
    return src[i : src.index(end, i) + len(end)]


@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
def test_card_hole_svg_flat_and_3d():
    stubs = (
        "const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));const pts=a=>a.map(p=>p[0].toFixed(1)+','+p[1].toFixed(1)).join(' ');"
        "const quad=(P,q,z)=>[[q[0],q[1]],[q[0]+q[2],q[1]],[q[0]+q[2],q[1]+q[3]],[q[0],q[1]+q[3]]].map(p=>P(p[0],p[1],z));"
        'const line=(a,b,at)=>`<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}" ${at}/>`;'
    )
    js = stubs + _between(CARD_JS, "function floorOpenSVG(") + _between(CARD_JS, "function floorOpenRail(") + _between(CARD_JS, "function railSVG(")
    js += (
        "const F={wh:1.05,inside:[{rects:[[0,0,6,8]]}]},c={calm:'#8b91a1',ground:'#eee',stair:'#ccc'};"
        "const flat={P:(x,y,z)=>[x*40,y*40],s:40,iso:false},iso={P:(x,y,z)=>[(x-y)*30,(x+y)*15-z*40],s:30,iso:true};"
        "const st={rect:[1,3,3.6,1.2],kind:'stair'},op={rect:[2,0,2,2],kind:'open'};"
        "console.log(JSON.stringify({f:floorOpenSVG(F,st,flat,c),i:floorOpenSVG(F,st,iso,c),o:floorOpenSVG(F,op,iso,c),"
        "rs:floorOpenRail(F,st),ro:floorOpenRail(F,op),r:railSVG([1,3,4.6,3],iso,c)}));"
    )
    out = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30, check=True).stdout)  # noqa: S603, S607
    assert "<path" in out["f"] and out["f"].count("<line") >= 5 and "#8b91a1" in out["f"]  # flat: steps and arrow down, calm grey
    assert out["i"].count("<polygon") >= 8 and "<path" not in out["i"]  # 3D: pit, cut edges, steps going down
    assert out["o"].count("<polygon") >= 3  # an open space: a pit without steps
    assert out["rs"] == [[1, 3, 4.6, 3], [1, 4.2, 4.6, 4.2]]  # a stair hole: railing on the long sides only
    assert [2, 0, 4, 0] not in out["ro"] and len(out["ro"]) == 3  # the edge on the outer wall (y = 0) has no railing
    assert "frail" in out["r"]["svg"] and out["r"]["r"][3] == pytest.approx(0.04)
