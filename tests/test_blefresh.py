"""0.26: Bluetooth trackers by "last seen", not by their state (example data only)."""

from datetime import UTC, datetime, timedelta

from bifrost_app import blefresh as bf

T0 = datetime(2026, 11, 2, 7, 0, tzinfo=UTC)
CAR = "device_tracker.example_car"
DIST = "sensor.example_car_estimated_distance"
REG = [
    {"entity_id": CAR, "device_id": "dev1", "platform": "ibeacon"},
    {"entity_id": DIST, "device_id": "dev1", "platform": "ibeacon"},
    {"entity_id": "sensor.example_car_signal_strength", "device_id": "dev1", "platform": "ibeacon"},
    {"entity_id": "sensor.other", "device_id": "dev2"},
]


def _st(state, t, unit="m", dc="distance"):
    return {"state": str(state), "last_updated": t.isoformat(), "attributes": {"unit_of_measurement": unit, "device_class": dc, "source": "gateway-a"}}


def _states(dist, t, tracker="home"):
    return {CAR: {"state": tracker, "last_updated": T0.isoformat(), "attributes": {"source_type": "bluetooth_le"}}, DIST: _st(dist, t)}


def test_ble_tracker_and_siblings():
    assert bf.is_ble_tracker(CAR, "ibeacon", {})
    assert bf.is_ble_tracker("device_tracker.x", "other", {"source_type": "bluetooth_le"})
    assert not bf.is_ble_tracker("device_tracker.phone", "mobile_app", {"source_type": "gps"})
    sib = bf.sibling_sensors(CAR, REG, _states(3, T0))
    assert sib["distance"] == [DIST] and sib["rssi"] == ["sensor.example_car_signal_strength"]


def test_tracker_stays_home_but_timeout_says_away():
    f = bf.Freshness()
    sib = bf.sibling_sensors(CAR, REG, _states(3, T0))
    f.observe(CAR, _states(3, T0), sib, None, T0)
    now = T0 + timedelta(seconds=200)
    f.observe(CAR, _states(3, T0), sib, None, now)  # the tracker still says "home", the distance sensor is silent
    v = f.verdict(CAR, now, assigned=True)
    assert v["state"] == bf.AWAY and bf.presence_state(v) == "not_home" and v["ago_s"] == 200
    assert f.verdict(CAR, T0 + timedelta(seconds=100), assigned=True)["state"] == bf.HOME


def test_departure_before_the_timeout():
    f = bf.Freshness()
    sib = bf.sibling_sensors(CAR, REG, _states(3, T0))
    t = T0
    for i, d in enumerate([2, 3, 4, 3, 2, 3]):
        t = T0 + timedelta(minutes=i)
        f.observe(CAR, _states(d, t), sib, None, t)
    t_far = t + timedelta(minutes=1)
    f.observe(CAR, _states(15, t_far), sib, None, t_far)
    now = t_far + timedelta(seconds=70)  # far less than 180 s
    f.observe(CAR, _states(15, t_far), sib, None, now)
    v = f.verdict(CAR, now, assigned=True)
    assert v["state"] == bf.LEFT and bf.presence_state(v) == "not_home"


def test_arrival_distance_falls_and_signal_stays():
    f = bf.Freshness()
    sib = bf.sibling_sensors(CAR, REG, _states(3, T0))
    for i, d in enumerate([25, 18, 12, 6, 3, 3]):
        t = T0 + timedelta(seconds=30 * i)
        f.observe(CAR, _states(d, t), sib, None, t)
    v = f.verdict(CAR, t, assigned=True)
    assert v["state"] == bf.ARRIVED and bf.presence_state(v) == "home"


def test_foreign_device_with_the_same_uuid_never_counts_as_home():
    f = bf.Freshness()
    other = "device_tracker.example_car_2"
    reg = [{"entity_id": other, "device_id": "dev9"}, {"entity_id": "sensor.example_car_2_distance", "device_id": "dev9"}]
    for day in range(5):  # seen once a day, briefly and far away
        t = T0 + timedelta(days=day)
        states = {other: {"state": "home", "attributes": {}}, "sensor.example_car_2_distance": _st(30, t)}
        sib = bf.sibling_sensors(other, reg, states)
        for k in range(2):
            f.observe(other, states, sib, None, t + timedelta(minutes=k))
    v = f.verdict(other, T0 + timedelta(days=4, minutes=1))
    assert v["class"] == bf.FOREIGN_CLASS and v["state"] == bf.FOREIGN and bf.presence_state(v) is None


def test_own_marked_and_assigned_trackers():
    f = bf.Freshness()
    assert f.verdict(CAR, T0, mark="foreign")["state"] == bf.FOREIGN
    assert f.verdict(CAR, T0, assigned=True)["class"] == bf.OWN
    assert f.verdict(CAR, T0, assigned=True, mark="foreign")["class"] == bf.FOREIGN_CLASS  # the owner's mark wins
    assert f.verdict(CAR, T0)["state"] == bf.UNKNOWN  # never seen: Bifrost keeps HA's state


def test_bridge_is_preferred_and_gives_the_gateway():
    f = bf.Freshness()
    f.observe(CAR, _states(3, T0), {"distance": [], "rssi": []}, (T0 + timedelta(seconds=50), "Gateway kitchen"), T0 + timedelta(seconds=60))
    v = f.verdict(CAR, T0 + timedelta(seconds=60), assigned=True)
    assert v["state"] == bf.HOME and v["source"] == "Gateway kitchen" and v["ago_s"] == 10


def test_settings_validation():
    assert bf.validate_setting({"entity_id": CAR, "timeout": 300}) == (CAR, {"timeout": 300})
    assert bf.validate_setting({"entity_id": CAR, "mark": "foreign"}) == (CAR, {"mark": "foreign"})
    for bad in ({"entity_id": CAR, "timeout": 5}, {"entity_id": CAR, "mark": "x"}, {"entity_id": "sensor.x", "mark": "own"}, {"entity_id": CAR}, {"entity_id": CAR, "timeout": True}):
        try:
            bf.validate_setting(bad)
        except ValueError:
            continue
        raise AssertionError(bad)


def test_service_uses_last_seen_instead_of_the_tracker_state(tmp_path):
    from datetime import datetime as _dt

    from bifrost_app.service import BifrostService
    from bifrost_app.store import Store

    now = _dt.now(UTC)
    old = (now - timedelta(minutes=20)).isoformat()

    class Client:
        published: dict = {}

        def get_states(self):
            return [
                {"entity_id": CAR, "state": "home", "last_changed": old, "last_updated": old, "attributes": {"friendly_name": "Example car", "source_type": "bluetooth_le"}},
                {"entity_id": DIST, "state": "3.1", "last_changed": old, "last_updated": old, "attributes": {"unit_of_measurement": "m", "device_class": "distance"}},
            ]

        def registries(self):
            return {"entities": REG[:3], "devices": [], "areas": []}

        def set_state(self, eid, state, attrs):
            self.published[eid] = (state, attrs)

        def get_calendar(self, *a):
            return []

    svc = BifrostService(Client(), Store(str(tmp_path / "s.db")), {"publish_entities": False})
    svc.scan()
    assert CAR in svc._ble_trackers and svc._ble_trackers[CAR]["distance"] == [DIST]
    states = {s["entity_id"]: s for s in svc.client.get_states()}
    svc._states = states
    out, foreign = svc._ble_fresh(states, now)
    assert out[CAR]["state"] == "not_home" and out[CAR]["attributes"]["bifrost_freshness"] == "away" and not foreign
    row = next(r for r in svc.ble_trackers_view()["trackers"] if r["entity_id"] == CAR)
    assert row["state"] == "away" and row["ago_s"] >= 1200 and row["distance"] == 3.1 and row["ha_state"] == "home"
    assert svc.set_ble_tracker({"entity_id": CAR, "mark": "foreign"})["mark"] == "foreign"
    out, foreign = svc._ble_fresh(states, now)
    assert foreign == {CAR}
