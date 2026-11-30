"""0.26: numbers relative to their own normal (example names only)."""

from datetime import UTC, datetime, timedelta

from bifrost_app import normal as nm

T0 = datetime(2026, 11, 2, 0, 0, tzinfo=UTC)


def test_kinds_and_binary_sensors_never():
    assert nm.kind_of("sensor", "power", "W", "sensor.oven_power") == ("power", False)
    assert nm.kind_of("sensor", "energy", "kWh", "sensor.oven_energy") == ("power", True)
    assert nm.kind_of("sensor", "data_rate", "Mbit/s", "sensor.tv_rx") == ("data", False)
    assert nm.kind_of("sensor", "carbon_dioxide", "ppm", "sensor.office_co2") == ("co2", False)
    assert nm.kind_of("binary_sensor", "motion", None, "binary_sensor.hall_motion") == (None, False)
    assert nm.kind_of("sensor", "temperature", "°C", "sensor.temp") == (None, False)


def test_roles():
    assert nm.role_of("data", "sensor.tv_living_rx TV Living") == nm.R_MEDIA
    assert nm.role_of("data", "sensor.nas_tx NAS") == nm.R_SERVER
    assert nm.role_of("data", "Phone A traffic") == nm.R_PHONE
    assert nm.role_of("power", "Pool pump power") == nm.R_BIGLOAD
    assert nm.role_of("power", "Oven power") == nm.R_APPLIANCE
    assert nm.role_of("co2", "Office CO2") == nm.R_ROOM


def test_rx_tx_merge_and_units():
    assert nm.merge_key("sensor.tv_living_rx") == nm.merge_key("sensor.tv_living_tx") == "sensor.tv_living"
    assert nm.to_value("power", "1.5", "kW") == 1500.0
    assert abs(nm.to_value("data", "800", "kbit/s") - 0.8) < 1e-9
    assert nm.counter_rate("power", "kWh", (T0, 10.0), (T0 + timedelta(minutes=30), 10.5)) == 1000.0
    assert nm.counter_rate("power", "kWh", (T0, 10.0), (T0 + timedelta(minutes=30), 9.0)) is None  # reset


def _learn(learner, eid, text, values, start, step_s=60):
    t = start
    out = []
    for v in values:
        r = learner.feed(eid, "sensor", str(v), t, "power", "W", text)
        if r:
            out.append((t, r))
        t += timedelta(seconds=step_s)
    return out, t


def test_in_use_after_learning_and_only_well_above_normal():
    learner = nm.NormalLearner()
    eid = "sensor.example_oven_power"
    _, t = _learn(learner, eid, "Example oven", [2.0] * (4 * 24 * 60), T0)  # 4 days of standby
    tr = learner.tracks[eid]
    assert learner.learning_left(tr, t) == 0
    n = learner.normal(tr, t)
    assert n["median"] < 3 and n["threshold"] >= 30
    ev, t2 = _learn(learner, eid, "Example oven", [2000.0] * 5, t)
    assert ev and ev[0][1] == "on" and ev[0][0] >= t + timedelta(minutes=2)
    ev, _ = _learn(learner, eid, "Example oven", [2.0] * 5, t2)
    assert ev and ev[0][1] == "off"


def test_learning_phase_and_silent_roles_create_no_edges():
    learner = nm.NormalLearner()
    ev, _ = _learn(learner, "sensor.example_oven_power", "Example oven", [2.0] * 60 + [2000.0] * 10, T0)
    assert ev == []  # still learning (first 3 days)
    learner2 = nm.NormalLearner()
    ev, t = _learn(learner2, "sensor.example_nas_power", "Example NAS", [20.0] * (4 * 24 * 60), T0)
    ev, _ = _learn(learner2, "sensor.example_nas_power", "Example NAS", [400.0] * 10, t)
    assert ev == []  # a server is never "in use" by a person


def test_persistence_and_row():
    learner = nm.NormalLearner()
    _, t = _learn(learner, "sensor.example_tv_power", "Example TV", [1.0] * 300, T0)
    learner2 = nm.NormalLearner()
    learner2.load(learner.dump())
    row = learner2.row("sensor.example_tv_power", t)
    assert row["kind"] == "power" and row["role"] == nm.R_MEDIA and row["learning_days"] > 0 and row["live"]


def test_sensitivity_validation():
    assert nm.validate_sensitivity({"power": "high"}) == {"power": "high"}
    for bad in ({}, {"power": "x"}, {"temp": "low"}, None):
        try:
            nm.validate_sensitivity(bad)
        except ValueError:
            continue
        raise AssertionError(bad)


def test_service_live_switch_counts_in_use_like_media(tmp_path):
    from test_service import make

    svc, client = make(tmp_path)
    client.states.append(
        {
            "entity_id": "sensor.example_tv_power",
            "state": "120",
            "last_changed": T0.isoformat(),
            "attributes": {"device_class": "power", "unit_of_measurement": "W", "friendly_name": "Example TV power"},
        }
    )
    svc.scan()
    svc.update_entity("sensor.example_tv_power", "included", "energy", "Evidence")
    tr = nm.Track("sensor.example_tv_power", "power", nm.R_MEDIA)
    tr.members, tr.value, tr.in_use, tr.since = {"sensor.example_tv_power": 120.0}, 120.0, True, T0
    tr.first = (T0 - timedelta(days=5)).isoformat()  # learnt already
    svc.normal.tracks[tr.key] = tr
    assert svc._numbers_tick(T0) == []  # switch off by default: numbers never touch the live decision
    assert svc.set_numbers({"live": True})["live"]
    sig = svc._numbers_tick(T0)
    assert len(sig) == 1 and sig[0].category == "media" and sig[0].active
    v = svc.numbers_view()
    assert v["live"] and v["numbers"][0]["entity_id"] == "sensor.example_tv_power"
