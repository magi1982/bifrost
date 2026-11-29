"""0.24 special categories: noise sources (learned robot mask) and proofs (set up by the owner)."""

from datetime import UTC, datetime, timedelta

import pytest

from bifrost_app import special
from bifrost_app.categories import derive_role
from bifrost_app.classifier import EntityInfo, classify
from bifrost_app.engine import AWAY, HOME, UNKNOWN, Settings, Signal, decide

T0 = datetime(2026, 11, 2, 10, tzinfo=UTC)
META = {"vacuum.robot": {"category": "noise"}, "binary_sensor.hall": {"category": "motion"}, "binary_sensor.office": {"category": "motion"}}


def _robot_day(d):
    base = T0 + timedelta(days=d)
    return [
        {"entity_id": "vacuum.robot", "kind": "change", "state": "cleaning", "ts": base.isoformat()},
        {"entity_id": "binary_sensor.hall", "kind": "on", "ts": (base + timedelta(minutes=10)).isoformat()},
        {"entity_id": "vacuum.robot", "kind": "change", "state": "docked", "ts": (base + timedelta(minutes=40)).isoformat()},
        {"entity_id": "binary_sensor.office", "kind": "on", "ts": (base + timedelta(hours=3)).isoformat()},
    ]


def test_scan_puts_robots_into_noise_sources_and_old_setups_stay_noise():
    assert classify(EntityInfo("vacuum.robot", "Roborock S8")).category == "noise"
    assert classify(EntityInfo("lawn_mower.garden", "Automower")).category == "noise"
    assert derive_role("noise", "noise", "Noise") == "Noise"
    assert derive_role("vehicles", "noise", "Noise") == "Noise"  # robots saved under Vehicles & tags before 0.24


def test_the_robot_mask_is_learned_from_cooccurrence():
    events = [e for d in range(4) for e in _robot_day(d)]
    mask = special.learn_mask(events, META)
    assert mask == {"vacuum.robot": ["binary_sensor.hall"]}  # office only fires when the robot is docked
    gone = special.masked_times(events, META, mask)
    assert len(gone) == 4 and all(s == "binary_sensor.hall" for s, _ in gone)


def _sig(eid, cat, state, ago=0.5, role="Evidence"):
    return Signal(eid, eid, cat, role, state, T0 - timedelta(minutes=ago))


def test_motion_while_the_robot_runs_is_unclear_only_at_masked_sensors():
    sigs = [_sig("binary_sensor.hall", "motion", "on"), _sig("device_tracker.p", "devices", "not_home", 120)]
    assert decide(sigs, Settings(), T0).state == HOME
    assert decide(sigs, Settings(noise_active=True, noise_mask=frozenset({"binary_sensor.hall"})), T0).state == UNKNOWN
    assert decide(sigs, Settings(noise_active=True), T0).state == UNKNOWN  # nothing learned yet: all motion
    other = [_sig("binary_sensor.office", "motion", "on"), _sig("device_tracker.p", "devices", "not_home", 120)]
    assert decide(other, Settings(noise_active=True, noise_mask=frozenset({"binary_sensor.hall"})), T0).state == HOME


def test_a_proof_says_away_but_heimdall_still_checks():
    since = T0 - timedelta(minutes=20)
    quiet = [_sig("binary_sensor.hall", "motion", "off", 30), _sig("device_tracker.p", "devices", "not_home", 40)]
    pf = {"name": "House mode", "means": "away", "since": since}
    assert decide(quiet, Settings(proof=pf), T0).state == AWAY
    moved = [_sig("binary_sensor.hall", "motion", "off", 5), _sig("device_tracker.p", "devices", "not_home", 40)]
    assert decide(moved, Settings(proof=pf), T0).state == UNKNOWN  # motion after the proof
    phone = [_sig("binary_sensor.hall", "motion", "off", 30), _sig("device_tracker.p", "devices", "home", 40)]
    assert decide(phone, Settings(proof=pf), T0).state == UNKNOWN
    assert decide(quiet, Settings(proof={**pf, "means": "home"}), T0).state == HOME


def test_proof_settings_and_stretches(tmp_path):
    with pytest.raises(ValueError):
        special.validate_proof({"entity_id": "x", "state": "on", "means": "away"}, set())
    with pytest.raises(ValueError):
        special.validate_proof({"entity_id": "x", "state": "on", "means": "maybe"}, {"x"})
    assert special.validate_proof({"entity_id": "x", "state": None}, {"x"}) == ("x", None, None)
    ev = [
        {"entity_id": "input_select.mode", "state": "Away", "ts": T0.isoformat()},
        {"entity_id": "input_select.mode", "state": "Home", "ts": (T0 + timedelta(hours=5)).isoformat()},
    ]
    st = special.proof_events(ev, {"input_select.mode": {"state": "Away", "means": "away"}})
    assert st == [(T0, T0 + timedelta(hours=5), "input_select.mode", "away")]


def test_service_proof_api(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "s.db"))
    eid = next(iter(svc.snap.entities))
    svc.snap.entities[eid].category = "proof"
    r = svc.set_proof({"entity_id": eid, "state": "on", "means": "away"})
    assert r["means"] == "away" and svc.store.get_obj("proof", eid)["state"] == "on"
    assert svc.set_proof({"entity_id": eid, "state": None})["state"] is None and svc.store.get_obj("proof", eid) is None
    with pytest.raises(ValueError):
        svc.set_proof({"entity_id": "light.nope", "state": "on", "means": "away"})
