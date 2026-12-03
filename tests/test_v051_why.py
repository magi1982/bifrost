"""0.51 Part H: "Why here?" for a located person – data, "What helps" tip, texts, no address outside "Details"."""

from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "bifrost" / "app"))

from bifrost_app import whyhere  # noqa: E402

HTML = (Path(__file__).parents[1] / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
MAC = re.compile(r"[0-9A-Fa-f]{2}(:[0-9A-Fa-f]{2}){5}")
CODES = ("gateway", "calib", "calib_room", "anchor", "ok")


def _row(floor_p, *, anchor="Motion hallway", unsure=False, pair=None, floor_room=None):
    return {
        "person": "Person A",
        "room": "Office",
        "ago": 12,
        "pos": {
            "floor": "Upper floor",
            "zone": "Office",
            "err": 2.5,
            "floor_p": floor_p,
            "floor_room": floor_room or {"Upper floor": "Office", "Ground floor": "Hallway"},
            "cands": [["Upper floor", "Office", 0.5], ["Ground floor", "Hallway", 0.4], ["Ground floor", "Living", 0.05]],
            "unsure": unsure,
            "pair": pair,
            "why": {
                "heard": [
                    {"id": "AA:BB:CC:00:00:01", "name": "Gateway office", "rssi": -61, "exp": -63},
                    {"id": "AA:BB:CC:00:00:02", "name": "AA:BB:CC:00:00:02", "rssi": -80, "exp": -72},
                ],
                "missed": ["Gateway cellar", "AA:BB:CC:00:00:09"],
                "missed_ids": ["AA:BB:CC:00:00:08", "AA:BB:CC:00:00:09"],
                "anchor": anchor,
                "txoff": -2.0,
                "vote": {"Upper floor": 0.5, "Ground floor": 0.5},
            },
        },
    }


FLOORS = ["Ground floor", "Upper floor"]
BOTH = {"Ground floor", "Upper floor"}


def test_near_tie_between_floors_gives_the_calibration_tip_with_rooms():
    w = whyhere.explain(_row({"Upper floor": 0.52, "Ground floor": 0.46}), FLOORS, BOTH)
    assert w["helps"] == {"code": "calib", "floor": "Upper floor", "floor2": "Ground floor", "room": "Office", "room2": "Hallway"}


def test_clear_floor_gives_no_calibration_tip():
    w = whyhere.explain(_row({"Upper floor": 0.9, "Ground floor": 0.1}), FLOORS, BOTH)
    assert w["helps"] == {"code": "ok"}


def test_room_tie_on_the_floor_names_both_rooms():
    w = whyhere.explain(_row({"Upper floor": 0.95}, unsure=True, pair=["Office", "Bedroom"]), FLOORS, BOTH)
    assert w["helps"]["code"] == "calib_room"
    assert (w["helps"]["room"], w["helps"]["room2"]) == ("Office", "Bedroom")


def test_floor_without_gateway_asks_for_a_gateway():
    w = whyhere.explain(_row({"Upper floor": 0.55, "Ground floor": 0.45}), FLOORS + ["Cellar"], {"Upper floor", "Cellar"})
    assert w["helps"] == {"code": "gateway", "floor": "Ground floor"}  # the bare floor is one of the two close ones
    w = whyhere.explain(_row({"Upper floor": 0.95}), FLOORS + ["Cellar"], BOTH)
    assert w["helps"] == {"code": "gateway", "floor": "Cellar"}  # sure place, but one floor has no gateway at all


def test_no_anchor_asks_to_walk_past_a_motion_sensor():
    w = whyhere.explain(_row({"Upper floor": 0.95}, anchor=None), FLOORS, BOTH)
    assert w["helps"] == {"code": "anchor"}


def test_result_rows_bars_and_candidates():
    w = whyhere.explain(_row({"Upper floor": 0.52, "Ground floor": 0.46}), FLOORS, BOTH)
    assert (w["floor"], w["room"], w["age"], w["txoff"]) == ("Upper floor", "Office", 12, -2.0)
    assert [c["p"] for c in w["cands"]] == [50, 40, 5]
    g = w["heard"][0]
    assert g["bar"] == whyhere.bar(-61) and g["bar_exp"] == whyhere.bar(-63) and g["diff"] == 2
    assert whyhere.bar(-100) == 0 and whyhere.bar(-40) == 100 and whyhere.bar(-20) == 100 and whyhere.bar(None) == 0
    assert w["vote"] == [{"floor": "Upper floor", "p": 50}, {"floor": "Ground floor", "p": 50}]


def test_no_raw_address_outside_details():
    w = whyhere.explain(_row({"Upper floor": 0.52, "Ground floor": 0.46}), FLOORS, BOTH)
    assert w["heard"][1]["name"] is None  # only the address was known → "Gateway without a name"
    assert w["missed"] == [{"name": "Gateway cellar", "id": "AA:BB:CC:00:00:08"}, {"name": None, "id": "AA:BB:CC:00:00:09"}]

    def strip(x):
        if isinstance(x, dict):
            return {k: strip(v) for k, v in x.items() if k != "id"}  # "id" is shown only under "Details"
        if isinstance(x, list):
            return [strip(v) for v in x]
        return x

    assert not MAC.search(json.dumps(strip(w)))
    # UI: the popup uses the address (g.id / m.id) only after the "Details" list starts
    body = HTML[HTML.index("function whyHtml(") : HTML.index("function showWhy(")]
    head, details = body.split("var D=[]", 1)
    assert ".id" not in head and "g.id" in details and "m.id" in details


def test_display_only_and_no_grid_no_popup():
    row = _row({"Upper floor": 0.52, "Ground floor": 0.46})
    before = copy.deepcopy(row)
    whyhere.explain(row, FLOORS, BOTH)
    assert row == before
    assert whyhere.explain({"person": "Person A", "pos": {"floor": "Upper floor", "method": "classic"}}, FLOORS, BOTH) is None
    assert whyhere.explain({"person": "Person A", "pos": None}, FLOORS, BOTH) is None


def _block(lang: str) -> str:
    i = HTML.index("Object.assign(TX." + lang + ",{wh51_btn")
    return HTML[i : HTML.index("});", i)]


def test_texts_in_german_and_english():
    de, en = _block("de"), _block("en")
    keys = re.findall(r"(wh51_[a-z_0-9]+):", en)
    assert len(keys) > 20 and keys == re.findall(r"(wh51_[a-z_0-9]+):", de)
    for code in CODES:
        assert f"wh51_h_{code}:" in de and f"wh51_h_{code}:" in en
    assert "Messpunkte" in de and "measuring points" in en  # GLOSSARY words
    assert "Empfänger" not in de and "Einmessen" not in de and "receiver" not in en.lower()
    assert "Warum hier?" in de and "Why here?" in en
    # every place gets the button: Locating list, live map list, People page
    assert HTML.count("whyBtn(r.person)") == 2 and "whyBtn(p.name)" in HTML


def test_service_route_and_demo_person(tmp_path):
    from demo import build, demo_bluetooth

    svc = build(str(tmp_path / "demo.db"))
    demo_bluetooth(svc)
    svc.evaluate()
    located = svc.people_view()["located"]
    assert located
    w = svc.why_view(located[0])
    assert w["helps"]["code"] in CODES and w["cands"] and w["heard"]
    row = next(r for r in svc._ble_rows if r.get("person") == located[0])
    assert "vote" in row["pos"]["why"] and "cands" in row["pos"] and "floor_room" in row["pos"]
    with pytest.raises(KeyError):
        svc.why_view("Nobody")
    for bad in ("", "x" * 81, None):
        with pytest.raises(ValueError):
            svc.why_view(bad)


def test_web_route_is_read_only_and_validated():
    web = (Path(__file__).parents[1] / "bifrost" / "app" / "bifrost_app" / "web.py").read_text(encoding="utf-8")
    i = web.index('route == "/api/why"')
    assert i < web.index("def do_POST")  # GET only
    assert "HTTPStatus.BAD_REQUEST" in web[i : i + 600] and "HTTPStatus.NOT_FOUND" in web[i : i + 600]
