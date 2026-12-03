"""0.37: no MQTT, echo → proof, visitors on the map and push, gateway status, learned damping, signal map, light (example data only)."""

import importlib
import math
import random
import sys
import types
from datetime import UTC, datetime
from pathlib import Path

from bifrost_app import cardfeed
from bifrost_app import gridloc as gl
from bifrost_app import people as _people
from bifrost_app.svc_house import _gw_state

ROOT = Path(__file__).resolve().parent.parent
CC = ROOT / "custom_components" / "bifrost_bridge"
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
CARD = (CC / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")
_pkg = types.ModuleType("bbridge")
_pkg.__path__ = [str(CC)]
sys.modules.setdefault("bbridge", _pkg)
card = importlib.import_module("bbridge.card")

GROUND = {
    "w": 12,
    "h": 10,
    "rooms": [{"area": "Living", "rects": [[0, 0, 6, 5]]}, {"area": "Kitchen", "rects": [[6, 0, 6, 5]]}, {"area": "Hall", "rects": [[0, 5, 12, 5]]}],
    "stairs": [[10, 5, 2, 2]],
    "marks": [{"kind": "door", "x": 6, "y": 10}],
    "align": {"turn": 0, "dx": 0, "dy": 0},
}
UPPER = {"w": 12, "h": 10, "rooms": [{"area": "Bed", "rects": [[0, 0, 12, 10]]}], "stairs": [[10, 5, 2, 2]], "marks": [], "align": {"turn": 0, "dx": 0, "dy": 0}}
MAPS = {"Ground": GROUND, "Upper": UPPER}
LEVELS = {"Ground": 0, "Upper": 1}
GW = {"gw_a": {"floor": "Ground", "x": 2, "y": 2}, "gw_b": {"floor": "Ground", "x": 10, "y": 8}, "gw_c": {"floor": "Upper", "x": 6, "y": 5}}
NOW = datetime(2026, 12, 2, 18, 0, tzinfo=UTC)


def _points(true_ceiling, true_wall, n=24, seed=3):
    """Calibration points made with a known damping (and a little noise)."""
    g = gl.Grid(MAPS, LEVELS, GW, garden=6, loss={"ceiling": true_ceiling, "wall": true_wall})
    rnd = random.Random(seed)
    idx = [k for k in range(len(g.cf))]
    rnd.shuffle(idx)
    out = []
    for k in idx[:n]:
        vec = {s: round(g.exp[s][k] + rnd.uniform(-1.5, 1.5), 1) for s in GW}
        out.append({"floor": g.cf[k], "x": g.cx[k], "y": g.cy[k], "vec": vec})
    return out


def test_damping_is_learned_from_calibration_points():
    pts = _points(true_ceiling=5, true_wall=9)
    base = gl.Grid(MAPS, LEVELS, GW, garden=6, loss={"ceiling": 12.0, "wall": 12.0})  # starts with wrong (solid) values
    res = gl.fit_loss(base, pts)
    assert res and abs(res["ceiling"] - 5) <= 1 and abs(res["wall"] - 9) <= 1.5
    assert res["error_after"] < res["error_before"]
    # the learned values go into the grid, limited to 0–20 dB
    g = gl.Grid(MAPS, LEVELS, GW, garden=6, loss={"ceiling": 99, "wall": -3})
    assert g.loss == {"ceiling": gl.LOSS_MAX, "wall": 0.0, "inner": gl.LOSS_START["inner"]}  # 0.50: inner walls


def test_too_few_points_keep_the_fixed_damping():
    assert gl.fit_loss(gl.Grid(MAPS, LEVELS, GW, garden=6), _points(5, 9, n=gl.FIT_POINTS - 1)) is None


def test_gateway_status():
    src = {"aa": {"last": 1000.0, "rate": 30.0}, "bb": {"last": 100.0}}
    assert _gw_state(["aa"], src, {"aa"}, 1010)["state"] == "used"
    assert _gw_state(["aa"], src, set(), 1010)["state"] == "unplaced"
    assert _gw_state(["bb"], src, {"bb"}, 1010)["state"] == "silent"
    assert _gw_state([], src, set(), 1010) == {"state": "none"}
    assert 'gw_st_unplaced:"Liefert Daten · nicht platziert – wird nicht genutzt"' in HTML and 'class="hmgwst"' in HTML


def test_visitors_go_to_the_card_and_through_the_bridge():
    live = cardfeed.live_payload([], [], {}, NOW, [{"name": "Guest", "door": "binary_sensor.front_door"}, {"name": "", "door": ""}])
    assert live["visitors"] == [{"name": "Guest", "door": "binary_sensor.front_door"}, {"name": "", "door": ""}]
    assert not cardfeed.same_live(live, {**live, "visitors": []})
    clean = card.clean_live({**live, "visitors": [{"name": "Guest", "door": "not an id!"}]})
    assert clean["visitors"] == [{"name": "Guest", "door": ""}]
    assert "const vlist = (V.live && V.live.visitors) || [];" in CARD and "live: this._k.live" in CARD


def test_visitor_push_once_per_visit_and_only_when_on(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "b.db"))
    sent = []
    svc.send_notification = lambda msg, **kw: sent.append(msg)
    guest = _people.validate({"name": "Guest", "kind": "visitor", "push_arrive": True}, None)
    assert guest.push_arrive
    assert not _people.validate({"name": "Kid", "kind": "household", "push_arrive": True}, None).push_arrive  # only visitors
    svc.brain.people.all = lambda: [guest]
    svc.extra = {"ledger": {"people": [{"id": guest.id, "kind": "visitor", "state": "away"}]}}
    svc._visitor_push()  # first look after a start: no push
    svc.extra = {"ledger": {"people": [{"id": guest.id, "kind": "visitor", "state": "home"}]}}
    svc._visitor_push()
    svc._visitor_push()  # still the same visit
    assert len(sent) == 1 and "Guest" in sent[0]
    assert 'push_arrive:"Push, wenn er oder sie kommt"' in HTML


def test_echo_signal_can_stay_as_a_proof(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "b.db"))
    eid = next(iter(svc.snap.entities))
    svc.brain.inbox.ask("echo", eid, {"entity_id": eid, "count": 5, "share": 1.0}, NOW, priority=3, safety=True)
    q = next(x for x in svc.brain.inbox.open_items() if x["type"] == "echo")
    calls = []
    svc.brain.answer(q["id"], "yes", "proof", NOW, lambda *a: calls.append(a))
    assert calls == [(eid, "included", "proof", None)]
    assert 'data-qlab="proof"' in HTML and 'q_echo_proof:"Ja – als Beweis führen"' in HTML


def test_signal_map_beamer_and_light():
    assert 'class="hmcov"' in HTML and "loc_loss_learned:" in HTML and '"anchors": [' in (ROOT / "bifrost" / "app" / "bifrost_app" / "blehub.py").read_text()
    assert 'data-pethrow="0.25"' in HTML and 'pe_throw_near:"näher"' in HTML
    assert 'stop-color="#ffffff" stop-opacity' in CARD  # 0.48: no blur filter bl2 any more
    assert "cn.forEach(q => { h += line(o, q," in CARD  # the beam has edges
    assert math.isfinite(gl.LOSS_MAX)


def test_kitchen_with_or_without_hob_and_sink():
    from bifrost_app import housemap

    body = {"floor": "Ground", "w": 20, "h": 12, "rooms": [{"area": "Living", "rects": [[0, 0, 10, 8]]}]}
    _, m = housemap.validate_map({**body, "furniture": [{"kind": "island", "r": [1, 1, 2, 0.9], "hob": True, "sink": False}]}, {"Ground": ["Living"]})
    assert m["furniture"][0]["hob"] is True and m["furniture"][0]["sink"] is False
    item = {"kind": "kitchen"}
    card._furn_extra({"hob": False, "sink": "yes"}, item)
    assert item == {"kind": "kitchen", "hob": False}
    rule = 'var hob = ex && typeof ex.hob === "boolean" ? ex.hob : kind === "kitchen"'
    assert rule in HTML and rule in CARD and 'data-pekit="hob"' in HTML and 'pe_sink:"Spülbecken (Lavabo)"' in HTML
    # the card keeps the turn, hob and sink (before, the turn of 0.36.8 was dropped) and draws the hob on top
    assert "back: [0, 1, 2, 3].includes(u.back) ? u.back : null" in CARD and "hob: typeof u.hob" in CARD
    assert "const thin = p0 =>" in CARD


def test_low_led_strips_go_behind_furniture():
    assert '<mask id="${id}fm"' in CARD and 'if (low) h = h.slice(0, h00) + `<g mask="url(#${id}fm)">`' in CARD


def test_locating_prefers_inside_and_names_the_garden_only_when_sure():
    g = gl.Grid(MAPS, LEVELS, GW, garden=10)
    garden = [k for k in range(len(g.cf)) if str(g.room[k]).startswith("garden_")]
    assert garden and all(g.out_ll[k] == gl.OUT_LL["garden"] for k in garden)
    # one weak gateway only (the near one is not on the map): the old map said "garden", now the house wins
    res = g.oneshot({"gw_b": -88.0}, live={"gw_b"})
    assert not res["outside"]
    assert gl.MISS_FLOOR > 0.02 and gl.GARDEN_SURE >= 0.6
    assert "near_unplaced" in (ROOT / "bifrost" / "app" / "bifrost_app" / "blehub.py").read_text() and "ll_near_unplaced:" in HTML
