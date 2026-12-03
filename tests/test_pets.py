"""0.22.1 pets: motion only where pets get is "unclear" (never empty), per sensor "pets reach it", the 🐾 chip."""

from datetime import UTC, datetime, timedelta

import pytest

from bifrost_app.engine import AWAY, HOME, UNKNOWN, Settings, Signal, decide

NOW = datetime(2026, 11, 2, 12, tzinfo=UTC)


def _sig(eid, cat, state, role="Evidence", ago=0.5):
    return Signal(eid, eid, cat, role, state, NOW - timedelta(minutes=ago))


def _signals(motion="binary_sensor.hall"):
    return [
        _sig(motion, "motion", "on"),
        _sig("device_tracker.phone_a", "devices", "not_home", ago=120),
        _sig("binary_sensor.door", "openings", "off", role="Trigger", ago=200),
    ]


def test_motion_where_pets_get_is_unclear_never_empty():
    plain = decide(_signals(), Settings(), NOW)
    assert plain.state == HOME
    # 0.26.2 (maintainer): every device is away – pets cannot open doors, their motion is no person
    pets = decide(_signals(), Settings(pets="cat"), NOW)
    assert pets.state == AWAY and any("pets cannot open doors" in r for r in pets.reasons)
    # without any device Bifrost stays careful: pet or person?
    alone = [_sig("binary_sensor.hall", "motion", "on")]
    assert decide(alone, Settings(pets="cat"), NOW).state == UNKNOWN
    # a sensor pets do not reach (mounted high) is still a person
    assert decide(_signals(), Settings(pets="cat", pet_free=frozenset({"binary_sensor.hall"})), NOW).state == HOME
    # manual use next to the motion is a person sign
    sigs = [*_signals(), _sig("light.kitchen", "manual", "on", ago=0.2)]
    assert decide(sigs, Settings(pets="dog"), NOW).state == HOME


def test_pet_settings_are_validated_and_stored(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "p.db"))
    assert svc.pets_view()["kind"] == "none"
    v = svc.set_pets({"kind": "dog"})  # 0.48: an old kind of pet means "yes"
    assert v["kind"] == "yes" and svc.settings.pets == "yes"
    assert svc.set_pets({"on": False})["kind"] == "none"
    assert svc.set_pets({"on": True})["kind"] == "yes"
    v = svc.set_pets({"entity_id": "binary_sensor.motion_stairs", "reach": False})
    assert "binary_sensor.motion_stairs" in v["pet_free"] and "binary_sensor.motion_stairs" in svc.settings.pet_free
    svc.set_pets({"entity_id": "binary_sensor.motion_stairs", "reach": True})
    assert svc.settings.pet_free == frozenset()
    for bad in ({"kind": "horse"}, {"on": "yes"}, {"entity_id": "light.x", "reach": True}, {"entity_id": "binary_sensor.x", "reach": "yes"}, []):
        with pytest.raises(ValueError):
            svc.set_pets(bad)
    svc._load_pets()
    assert svc.settings.pets == "yes"  # kept in the store
    svc.store.set_value("pets", '{"kind": "cat", "pet_free": []}')  # stored before 0.48
    svc._load_pets()
    assert svc.settings.pets == "yes"


def test_pet_chip_blames_the_motion_sensors_of_the_last_correction(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "c.db"))
    svc.set_pets({"kind": "cat"})
    now = datetime.now(UTC)
    motion = next(eid for eid, m in svc.brain.meta.items() if m.get("category") == "motion")
    svc.store.add_event(now - timedelta(minutes=3), motion, motion, "motion", "Evidence", "on", "on")
    # without a correction nothing is marked
    assert svc.mark_pet()["marked"] is False
    svc.brain.correct("home", "away", now, parts=[], changed=[])
    before = svc.brain.corrections_effective(now + timedelta(minutes=2))["culprits"].get(motion, 0.0)
    res = svc.mark_pet()
    assert res["marked"] and motion in res["sensors"]
    after = svc.brain.corrections_effective(now + timedelta(minutes=3))["culprits"].get(motion, 0.0)
    assert after > before
    assert svc.pets_view()["marks"][motion] == 1
