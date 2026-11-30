"""0.22.1: any signal can belong to a person as a hint – on = home, off says nothing (never "away")."""

import pytest

from bifrost_app.people import HOME, PeopleStore, ledger
from bifrost_app.store import Store


def _store():
    ps = PeopleStore(Store(":memory:"))
    a = ps.save({"name": "Person A"})
    return ps, a


def test_a_sleep_mode_belongs_to_a_person_as_a_hint():
    ps, a = _store()
    ps.set_owner("input_boolean.sleep_a", a.id, hint=True)
    p = ps.get(a.id)
    assert p.hints == ["input_boolean.sleep_a"] and p.trackers == []
    assert ps.owner_of("input_boolean.sleep_a") == a.id
    # on: home – off: nothing (unclear), never away
    assert ledger([p], {"input_boolean.sleep_a": "on"})["people"][0]["state"] == HOME
    assert ledger([p], {"input_boolean.sleep_a": "off"})["people"][0]["state"] == "no_device"  # 0.26.2: no source
    # moving it to nobody removes it
    ps.set_owner("input_boolean.sleep_a", "", hint=True)
    assert ps.get(a.id).hints == []


def test_a_hint_never_overrules_a_phone_that_is_away_into_away_and_adds_home():
    ps, a = _store()
    ps.set_owner("device_tracker.phone_a", a.id)
    ps.set_owner("input_boolean.sleep_a", a.id, hint=True)
    p = ps.get(a.id)
    assert ledger([p], {"device_tracker.phone_a": "not_home", "input_boolean.sleep_a": "off"})["people"][0]["state"] != HOME
    assert ledger([p], {"device_tracker.phone_a": "not_home", "input_boolean.sleep_a": "on"})["people"][0]["state"] == HOME  # forgotten phone


def test_only_known_domains_can_belong_to_a_person():
    ps, a = _store()
    with pytest.raises(ValueError):
        ps.set_owner("input_boolean.x", a.id)  # not a tracker
    with pytest.raises(ValueError):
        ps.set_owner("automation.x", a.id, hint=True)


def test_service_stores_modes_as_hints_and_phones_as_trackers(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "h.db"))
    pid = svc.brain.people.all()[0].id
    svc.set_owner("input_boolean.night_mode", pid)
    p = svc.brain.people.get(pid)
    assert "input_boolean.night_mode" in p.hints and "input_boolean.night_mode" not in p.trackers


def test_new_counts_only_what_is_worth_a_look(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "n.db"))
    seen = svc.store.get_obj("entities", "seen") or {"ids": {}}
    eid = next(iter(svc.snap.entities))
    seen["ids"].pop(eid, None)
    svc.store.put_obj("entities", "seen", seen)
    ent = svc.snap.entities[eid]
    ent.status = "ignored"
    svc._mark_new({eid: ent})
    assert ent.new is False  # an ignored entity is never "new" in the banner
