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
