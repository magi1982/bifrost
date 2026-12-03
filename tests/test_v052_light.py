"""0.52: light like design round 5 – wide spot cones, a big ceiling bell, soft LED glow, room tint, globe floor lamp."""

import importlib
import sys
import types
from pathlib import Path

from bifrost_app import housemap

ROOT = Path(__file__).resolve().parent.parent
CC = ROOT / "custom_components" / "bifrost_bridge"
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
CARD = (CC / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")
_pkg = types.ModuleType("bbridge")
_pkg.__path__ = [str(CC)]
sys.modules.setdefault("bbridge", _pkg)
card = importlib.import_module("bbridge.card")


def test_globe_lamp_is_a_lamp_kind_in_app_and_bridge():
    body = {"floor": "EG", "w": 6, "h": 5, "rooms": [{"area": "Wohnen", "rects": [[0, 0, 6, 5]]}], "devices": [{"id": "light.kugel", "kind": "sensor", "x": 2, "y": 2, "lamp": "globe"}]}
    _, m = housemap.validate_map(body, {"EG": ["Wohnen"]})
    assert m["devices"][0]["lamp"] == "globe"
    out = card.accept({"map": {"floors": [{"name": "G", "w": 6, "h": 5, "rooms": [], "devices": body["devices"]}]}})
    assert out["map"]["floors"][0]["devices"][0]["lamp"] == "globe"


def test_globe_lamp_in_editor_and_card_texts():
    assert '"globe"' in HTML.split("var PE_LAMPS=")[1].split(";")[0]
    assert 'lamp_globe:"Kugel-Stehlampe"' in HTML and 'lamp_globe:"Globe floor lamp"' in HTML
    assert 'lamp_globe: "Kugel-Stehleuchte"' in CARD and 'lamp_globe: "Globe floor lamp"' in CARD
    assert CARD.count('"bedside", "globe"].includes') == 2


def test_card_light_follows_round_5():
    # SK: no bright white dot under a spot, a wide spill; CF: the bell stays in the room box; LI: no straight band
    spot = CARD.split("const spotSVG = ")[1].split("\n };")[0]
    assert "#ffffff" not in spot and "2.8 * k" in spot and "boxClip" in spot
    assert "const boxClip = rid =>" in CARD and 'clipPath id="${ck}"' in CARD
    assert "no straight band" in CARD and "softSVG(mx + n[0] * 0.25" in CARD
    assert 'tq.level === "ceiling" ? .7 : .4' in CARD  # strips tint their room, a ceiling strip more
    assert "Math.random" not in CARD
