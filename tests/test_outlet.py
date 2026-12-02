"""Bifrost's own entities through the outlet (0.12) – 0.37: without MQTT, the bridge or /api/states."""

import pytest

from bifrost_app.outlet import SAFETY, Outlet, kind_of


class Store:
    def __init__(self):
        self.v = {}

    def get_value(self, k):
        return self.v.get(k)

    def set_value(self, k, v):
        self.v[k] = v


class Rest:
    def __init__(self, states=(), registry=()):
        self.written, self.deleted = [], []
        self.states, self.registry = list(states), list(registry)

    def set_state(self, eid, state, attrs):
        self.written.append((eid, state))

    def delete_state(self, eid):
        self.deleted.append(eid)

    def get_states(self):
        return [{"entity_id": e} for e in self.states]

    def registries(self):
        return {"entities": [{"entity_id": e} for e in self.registry]}


def test_kinds():
    assert kind_of("sensor.bifrost_person_alex") == "people" and kind_of("sensor.bifrost_p_home") == "status" and kind_of("binary_sensor.bifrost_zone_sofa") == "zones"


def test_rest_fallback_fails_closed_and_adds_freshness():
    rest = Rest()
    out = Outlet(rest, Store(), interval=30)
    out.fail_safe("Bifrost started")
    assert ("binary_sensor.bifrost_empty_confirmed", "off") in rest.written and ("binary_sensor.bifrost_house_empty", "off") in rest.written
    rest.written.clear()
    out.set_state("binary_sensor.bifrost_empty_confirmed", "on", {})
    assert rest.written == []  # held off until a good evaluation
    out.ok()
    out.set_state("binary_sensor.bifrost_empty_confirmed", "on", {})
    assert rest.written == [("binary_sensor.bifrost_empty_confirmed", "on")]
    attrs = out.entities["binary_sensor.bifrost_empty_confirmed"]["attrs"]
    assert attrs["valid_until"] > attrs["updated_at"]


def test_service_fails_closed_on_start_and_error(tmp_path, monkeypatch):
    from demo import build

    svc = build(str(tmp_path / "h.db"))
    svc.start_outlet()  # demo: no broker → REST
    for eid in SAFETY:
        assert svc.client.published[eid][0] == "off"
    svc.evaluate()
    assert not svc.out.failed_safe
    svc.out.fail_safe("error in the evaluation")
    assert svc.client.published["binary_sensor.bifrost_empty_confirmed"][0] == "off"
    view = svc.own_entities_view()
    assert view["mode"] == "rest" and any(r["entity_id"] == "binary_sensor.bifrost_empty_confirmed" and r["safety"] for r in view["entities"])
    with pytest.raises(ValueError):
        svc.set_own_entity({"entity_id": "sensor.bifrost_reason"})
    svc.set_own_entity({"entity_id": "sensor.bifrost_reason", "on": False})
    assert "sensor.bifrost_reason" in svc.client.deleted


def test_own_entities_are_never_an_input(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "h.db"))
    svc.client.states.append(
        {"entity_id": "binary_sensor.bifrost_sofa", "state": "on", "last_changed": "2026-01-01T00:00:00+00:00", "attributes": {"friendly_name": "Bifrost Sofa", "device_class": "occupancy"}}
    )
    svc.scan()
    assert "binary_sensor.bifrost_sofa" not in svc.snap.entities
