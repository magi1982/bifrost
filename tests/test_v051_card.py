"""0.51 dashboard card (maintainer 03.12.): German settings, doors and windows at full height over a low wall,
floor maps in a free corner and bigger."""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CARD = (ROOT / "custom_components" / "bifrost_bridge" / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
SVC_CARD = (ROOT / "bifrost" / "app" / "bifrost_app" / "svc_card.py").read_text(encoding="utf-8")


def _keys(lang: str) -> set[str]:
    i = CARD.index(f"\n {lang}: {{")
    j = CARD.index("\n }", i)
    return set(re.findall(r"(?:^|[,{])\s*([A-Za-z_][A-Za-z0-9_]*):\s*[\"'`]", CARD[i + 6 : j], re.M))


# ---------- C: language ----------
def test_every_card_text_exists_in_german_and_english():
    de, en = _keys("de"), _keys("en")
    assert len(de) > 100
    assert de == en, (sorted(de - en), sorted(en - de))
    for k in ("settings", "tabLook", "tabLay"):
        assert k in de


def test_a_language_change_is_sent_to_the_card_at_once():
    assert 'm.get("lang")' in SVC_CARD.split("key = json.dumps", 1)[1].split("\n", 1)[0]


class _Store:
    def __init__(self):
        self.v = {}

    def get_value(self, k):
        return self.v.get(k)

    def set_value(self, k, v):
        self.v[k] = v


class _Client:
    def __init__(self, fail):
        self.fail = fail

    def get_config(self):
        if self.fail:
            raise OSError("HA starts")
        return {"language": "de-CH"}


def test_no_answer_at_the_first_start_does_not_keep_english_forever():
    from bifrost_app.service import BifrostService

    svc = BifrostService.__new__(BifrostService)
    svc.store, svc.client = _Store(), _Client(fail=True)
    assert svc._initial_language() == "en"
    assert svc.store.get_value("language") is None  # not stored – asked again later
    svc.language = "en"
    svc.retry_language()
    assert svc.language == "en"  # still no answer
    svc.client.fail = False
    svc.retry_language()
    assert svc.language == "de" and svc.store.get_value("language") == "de"
    svc.store.set_value("language", "en")  # the owner's choice wins
    svc.retry_language()
    assert svc.store.get_value("language") == "en"


# ---------- D: doors and windows at full height ----------
def test_openings_rise_to_their_real_height_over_a_low_wall():
    mw = CARD[CARD.index("function markWall(") : CARD.index("function markPanel(")]
    assert "FH = Math.max(z, F.wh || z)" in mw and "winZ(m, FH)" in mw
    assert "openFrame(a, b, P, 0, 2 * M" in mw  # the door frame at 2 m
    mp = CARD[CARD.index("function markPanel(") : CARD.index("function paneSVG(")]
    assert "winZ(m, FH)" in mp and "Math.min(2 * 0.42, FH - 0.01)" in mp
    assert "markPanel(it.mf, P, c, it.z, wa, L.openings, F.wh)" in CARD
    assert "Math.max(F.wh || z, 0.35)" in CARD  # the door leaf of the simple looks
    # the app 3D view: the glass and the door frame do not depend on the wall top
    assert "sill=Math.min(0.9,wh),gl=Math.min(2.1,wh)" in HTML and "h3Frame(A,B,z0,Math.min(2,wh),s.open)" in HTML


def test_person_pins_are_drawn_after_every_wall_and_opening():
    i = CARD.index("grp(false); wallsDone = true;")
    tail = CARD[i : i + 200]
    assert tail.index("h += ops") < tail.index("h += pinL")


# ---------- E: floor maps ----------
def test_floor_maps_are_bigger_and_avoid_the_ground():
    assert ".rail button{min-height:0;height:auto;width:138px;" in CARD  # 1.5 × 92 px
    assert "max-height:105px" in CARD
    pl = CARD[CARD.index(" _placeRail(pr, vw) {") : CARD.index("/* ---------- zoom and pan ---------- */")]
    assert "polyHitsBox(q, b)" in pl and "pr.gp" in pl
    assert "gp, vb:" in CARD  # proj keeps the ground of the floor (house and zones)
    # the narrow card keeps its small chips
    assert '.fcard[data-size="xs"] .rail button{width:46px' in CARD


@pytest.mark.skipif(not shutil.which("node"), reason="node missing")
def test_poly_hits_box_in_node():
    i = CARD.index("function polyHitsBox(")
    j = CARD.index("/* ================= drawing helpers", i)
    js = (
        CARD[i:j]
        + """
const sq = [[0,0],[10,0],[10,10],[0,10]];
const r = [polyHitsBox(sq,[2,2,4,4]), polyHitsBox(sq,[-5,-5,20,20]), polyHitsBox(sq,[12,12,20,20]), polyHitsBox(sq,[5,-5,6,20]), polyHitsBox([[0,5],[5,0],[10,5],[5,10]],[0,0,1,1])];
console.log(JSON.stringify(r));
"""
    )
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30, check=True).stdout.strip()  # noqa: S603,S607
    assert out == "[true,true,false,true,false]"
