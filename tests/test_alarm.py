"""0.26: alarm system in both directions – Bifrost recommends, the alarm system reports back."""

from datetime import UTC, datetime, timedelta

from bifrost_app import alarm as al

T0 = datetime(2026, 11, 2, 23, 0, tzinfo=UTC)
CFG = {"state_entity": "input_select.example_alarm_state", "by_entity": "input_select.example_alarm_by"}


def _ev(m, eid, state):
    return {"ts": (T0 + timedelta(minutes=m)).isoformat(), "entity_id": eid, "state": state}


def test_words_of_the_alarm_system():
    assert al.normalize_state("Scharf") == al.ARMED and al.normalize_state("armed_away") == al.ARMED
    assert al.normalize_state("Nur Hülle") == al.SHELL and al.normalize_state("armed_night") == al.SHELL
    assert al.normalize_state("Aus") == al.OFF and al.normalize_state("disarmed") == al.OFF
    assert al.normalize_state("unknown") is None
    assert al.normalize_by("Person mit NFC") == al.BY_PERSON and al.normalize_by("code") == al.BY_PERSON
    assert al.normalize_by("Automatik") == al.BY_AUTOMATION and al.normalize_by("") == al.BY_UNKNOWN


def test_recommendation():
    assert al.recommend("away", True, None, None, T0) == al.ARMED
    asleep = T0 - timedelta(minutes=20)
    assert al.recommend("asleep", False, asleep, T0 - timedelta(minutes=40), T0) == al.SHELL
    assert al.recommend("asleep", False, T0 - timedelta(minutes=5), None, T0) == al.OFF  # not asleep long enough
    assert al.recommend("asleep", False, asleep, T0 - timedelta(minutes=3), T0) == al.OFF  # motion just now
    assert al.recommend("home", False, None, None, T0) == al.OFF


def test_only_a_person_proves_something():
    ev = [_ev(0, CFG["by_entity"], "Person mit NFC"), _ev(0, CFG["state_entity"], "Scharf"), _ev(60, CFG["by_entity"], "Person mit NFC"), _ev(60, CFG["state_entity"], "Aus")]
    spans = al.proof_spans(ev, CFG)
    assert spans[0][3] == "away" and spans[0][1] == T0 + timedelta(minutes=60)
    assert spans[1][3] == "home" and spans[1][1] - spans[1][0] == al.HOME_PROOF
    auto = [_ev(0, CFG["by_entity"], "Automatik"), _ev(0, CFG["state_entity"], "Scharf")]
    assert al.proof_spans(auto, CFG) == []  # armed by an automation (maybe on Bifrost's own signal): no proof
    assert al.proof_spans([_ev(0, CFG["state_entity"], "Scharf")], CFG) == []  # nobody says who: no proof


def test_config_validation():
    assert al.validate_cfg(CFG) == CFG
    assert al.validate_cfg({"state_entity": None}) == {"state_entity": None, "by_entity": None}
    for bad in ({"state_entity": "light.kitchen"}, {"state_entity": "sensor.bifrost_home_status"}, {"state_entity": "select.a", "by_entity": "select.a"}, "x"):
        try:
            al.validate_cfg(bad)
        except ValueError:
            continue
        raise AssertionError(bad)


def test_service_publishes_the_recommendation_and_reads_the_alarm(tmp_path):
    from test_service import make_warm

    svc, client = make_warm(tmp_path)
    client.states += [
        {"entity_id": CFG["state_entity"], "state": "Scharf", "last_changed": T0.isoformat(), "attributes": {"options": ["Aus", "Nur Hülle", "Scharf"]}},
        {"entity_id": CFG["by_entity"], "state": "Person mit NFC", "last_changed": T0.isoformat(), "attributes": {}},
    ]
    svc.scan()
    svc.evaluate()
    assert client.published["sensor.bifrost_alarm_recommendation"][0] in ("off", "shell", "armed")
    v = svc.set_alarm(CFG)
    assert v["config"] == CFG and svc.snap.entities[CFG["state_entity"]].status == "included"
    act = svc.alarm_view()["actual"]
    assert act["state"] == al.ARMED and act["by"] == al.BY_PERSON
    svc.evaluate()
    assert svc.settings.proof and svc.settings.proof["means"] == "away"
