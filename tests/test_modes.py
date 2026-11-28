"""0.22: three operating modes – someone home (blocks "empty"), away (hint) and "Bifrost learns" (no rule, learned)."""

from datetime import UTC, datetime, timedelta

from bifrost_app import evidence
from bifrost_app.categories import CATEGORIES, derive_role
from bifrost_app.classifier import EntityInfo, classify
from bifrost_app.hindsight import EMPTY, HOME
from bifrost_app.i18n import tr

T0 = datetime(2026, 11, 2, tzinfo=UTC)
META = {"input_boolean.party": {"category": "mode_learn"}, "input_select.house_mode": {"category": "mode_learn"}}


def test_three_operating_modes_with_names_in_both_languages():
    for k in ("mode_home", "mode_away", "mode_learn"):
        assert CATEGORIES[k]["name"].startswith("Operating mode")
        assert tr(CATEGORIES[k]["name"], "de").startswith("Betriebsmodus")
    assert derive_role("mode_learn", None, None) == "Context"  # no rule: never blocks, never confirms "empty"


def test_classifier_suggests_learning_modes_but_keeps_guest_sleep_away():
    party = classify(EntityInfo("input_boolean.party", "Partymodus"))
    assert party.category == "mode_learn" and party.confidence < 0.85  # suggested, never included on its own
    assert classify(EntityInfo("input_select.hausmodus", "Hausmodus")).category == "mode_learn"
    assert classify(EntityInfo("input_select.colour", "Lichtfarbe")).category is None
    assert classify(EntityInfo("input_boolean.guest", "Gästemodus")).category == "mode_home"
    assert classify(EntityInfo("input_boolean.holiday", "Ferienmodus")).category == "mode_away"


def _segments(label_of):
    """One hour per segment over three weeks; label_of(hour index) → HOME / EMPTY."""
    segs = []
    for i in range(21 * 24):
        segs.append({"start": T0 + timedelta(hours=i), "end": T0 + timedelta(hours=i, minutes=59), "label": label_of(i)})
    return {"segments": segs}


def test_evidence_learns_what_a_mode_and_each_select_option_mean():
    events = []
    for day in range(21):
        base = T0 + timedelta(days=day)
        # party mode on 18–22 h: people are home then
        events += [{"entity_id": "input_boolean.party", "kind": "on", "ts": base + timedelta(hours=18)}, {"entity_id": "input_boolean.party", "kind": "off", "ts": base + timedelta(hours=22)}]
        # house mode: "Away" 8–12 h (empty), "Normal" otherwise
        events += [
            {"entity_id": "input_select.house_mode", "kind": "change", "state": "Away", "ts": base + timedelta(hours=8)},
            {"entity_id": "input_select.house_mode", "kind": "change", "state": "Normal", "ts": base + timedelta(hours=12)},
        ]
    hind = _segments(lambda i: EMPTY if 8 <= i % 24 < 12 else HOME)
    m = evidence.learn(events, hind, META)
    w = m["weights"]
    assert w["input_boolean.party"]["on"] > 0  # on → home
    assert w["input_select.house_mode=Away"]["on"] < 0  # this option → away
    assert w["input_select.house_mode=Normal"]["on"] > 0
    states = {"input_boolean.party": {"state": "on"}, "input_select.house_mode": {"state": "Away"}}
    ms = evidence.mode_states(m, states)
    assert ms == {"input_boolean.party": True, "input_select.house_mode=Away": True, "input_select.house_mode=Normal": False}
    pr = evidence.predict(m, {}, {}, T0, modes=ms)
    assert {p.get("option") for p in pr["parts"] if p["entity_id"] == "input_select.house_mode"} >= {"Away"}
    assert evidence.mode_states(m, {"input_boolean.party": {"state": "unavailable"}})["input_boolean.party"] is None


def test_a_learning_mode_never_counts_as_activity_or_blocker():
    from bifrost_app.engine import ACTIVITY_CATEGORIES

    assert "mode_learn" not in ACTIVITY_CATEGORIES
    assert evidence.unreliable({"weights": {"input_boolean.party": {"on": -2.0, "off": 0.1, "seen_home": 0, "seen_empty": 9}}}) == set()
