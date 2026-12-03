"""0.30: holiday mode – a visitor looks after the house, then the house is empty again (example data only)."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

from bifrost_app.engine import AWAY, HOME, Decision
from bifrost_app.visit import VisitWatch

T0 = datetime(2026, 12, 20, 13, 0, tzinfo=UTC)
HTML = (Path(__file__).resolve().parent.parent / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")


def m(minutes):
    return T0 + timedelta(minutes=minutes)


def test_visitor_comes_in_goes_out_and_the_house_is_empty_again():
    v = VisitWatch()
    v.holiday(True)
    v.access("Cleaner", m(0))
    v.door(m(0))
    v.activity(m(1))
    v.activity(m(40))
    v.door(m(60))  # going out
    v.activity(m(60.5))  # walking through the door
    assert v.tick(m(65)) == []
    ev = v.tick(m(70))
    assert ev and ev[0]["kind"] == "left" and ev[0]["at"] == m(60) and ev[0]["who"] == "Cleaner"
    assert v.since is None and v.left_at == m(60) and v.tick(m(80)) == []


def test_activity_after_the_door_means_still_inside():
    v = VisitWatch()
    v.holiday(True)
    v.door(m(0))
    v.door(m(30))  # opens the door, but stays (fetches the post)
    v.activity(m(33))
    assert v.tick(m(45)) == [] and v.since == m(0)


def test_still_in_the_house_after_an_hour_asks_once():
    v = VisitWatch()
    v.holiday(True)
    v.door(m(0))
    v.activity(m(61))
    ev = v.tick(m(62))
    assert ev and ev[0]["kind"] == "still" and v.tick(m(63)) == []


def test_motion_without_a_door_after_the_visit_is_suspicious_and_holiday_off_forgets():
    v = VisitWatch()
    v.holiday(True)
    v.door(m(0))
    v.door(m(20))
    v.tick(m(31))
    assert v.activity(m(50)) is True  # nobody came in through a door
    v.holiday(False)
    assert v.view()["left_at"] is None and v.activity(m(60)) is False


def test_no_holiday_no_visit():
    v = VisitWatch()
    v.door(m(0))
    assert v.since is None and v.tick(m(30)) == []


def test_service_holds_home_during_a_visit_and_pushes_when_the_visitor_left(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "v.db"))
    sent = []
    svc.send_notification = lambda msg, test=False, **kw: sent.append(msg) or True
    svc.visit.holiday(True)
    svc.visit.door(m(0))
    d = svc._visit_tick(Decision(AWAY, 85, ["Mode away"], 100), m(5))
    assert d.state == HOME and d.reasons[0].startswith("Visit since") and svc.out.entities["binary_sensor.bifrost_visit"]["state"] == "on"
    svc.visit.door(m(30))
    d = svc._visit_tick(Decision(AWAY, 85, ["Mode away"], 100), m(41))
    assert d.state == AWAY and sent and ("gegangen" in sent[-1] or "left" in sent[-1])
    assert svc.status_view()["visit"]["left_at"] is not None


def test_status_banner_texts():
    assert "function visitBanner" in HTML and "visitBanner(st.visit)" in HTML
    for key in ("vi_holiday", "vi_running", "vi_leaving", "vi_left"):
        assert HTML.count(key + ":") == 2, key
