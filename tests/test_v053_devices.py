"""0.53: glowing devices – TV, projector, monitor, wall display, fireplace, aquarium, jacuzzi (design round "glowing devices")."""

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
NEW = ("monitor", "wall_display", "fireplace", "aquarium")


def body(furn):
    return {"floor": "EG", "w": 8, "h": 6, "rooms": [{"area": "Wohnen", "rects": [[0, 0, 8, 6]]}], "furniture": furn}


def test_new_furniture_kinds_with_an_on_entity():
    furn = [
        {"kind": "monitor", "r": [1, 0.1, 0.6, 0.2], "link": "switch.pc_monitor"},
        {"kind": "wall_display", "r": [3, 0, 0.5, 0.1], "link": "media_player.display"},
        {"kind": "fireplace", "r": [5, 0.1, 1.2, 0.45], "link": "climate.kamin"},
        {"kind": "aquarium", "r": [0.1, 3, 0.45, 1.2], "link": "light.aquarium"},
    ]
    _, m = housemap.validate_map(body(furn), {"EG": ["Wohnen"]})
    assert [f["kind"] for f in m["furniture"]] == list(NEW) and m["furniture"][2]["link"] == "climate.kamin"
    with pytest.raises(ValueError):
        housemap.validate_map(body([{"kind": "fireplace", "r": [5, 0.1, 1.2, 0.45], "link": "lock.door"}]), {"EG": ["Wohnen"]})
    out = card.accept({"map": {"floors": [{"name": "G", "w": 8, "h": 6, "rooms": [], "furniture": furn}]}})["map"]["floors"][0]["furniture"]
    assert [f["kind"] for f in out] == list(NEW) and out[2]["link"] == "climate.kamin"


def test_card_and_editor_know_the_new_kinds():
    fk = CARD.split("const FK = [")[1].split("]")[0]
    assert all(f'"{k}"' in fk for k in NEW)
    pe = HTML.split("var PE_FURN={")[1].split("};")[0]
    assert all(f"{k}:[" in pe for k in NEW)
    for k in NEW:
        assert f'kind === "{k}"' in CARD.split("function furnShapes")[1] and f'kind === "{k}"' in HTML.split("function furnShapes")[1]
        assert f"fu_{k}:" in HTML and f"fu_{k}:" in CARD
    # the shapes are the same text in the app and in the card
    blk = lambda s: s.split('} else if (kind === "monitor")')[1].split('} else if (kind === "mirror")')[0]  # noqa: E731
    assert blk(CARD) == blk(HTML)


def test_glow_follows_the_design_round():
    assert "const devGlow = (u, col, rid) =>" in CARD
    assert "tv: c.cyan, monitor: c.blue, wall_display: c.blue, fireplace: c.orange, aquarium: c.teal" in CARD  # TB, MB, HB
    assert "PIC = [c.mag, c.violet, c.cyan, c.orange]" in CARD  # BD: a picture in colours, the beam takes them
    assert 'u.kind === "jacuzzi" && L0 && L0.on) h += softSVG' in CARD  # HB: a cool glow around the water
    assert 'filter="url(#${id}bl)"/>`; h += disc(p[0], p[1], 11, c.motion, "tv")' not in CARD  # no blurred green blob at the TV
