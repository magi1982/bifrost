"""0.24: Home Assistant restart banner, gateway diagnostics, push for strange moments, editor zoom/nudge."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

from bifrost_app.bluetooth import Tracker

HTML = (Path(__file__).resolve().parent.parent / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")


def test_status_tells_since_when_home_assistant_does_not_answer(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "a.db"))
    since = datetime.now(UTC) - timedelta(minutes=2)
    svc.snap.error, svc.snap.error_since = "GET states failed: HTTPError", since
    v = svc.status_view()
    assert v["error"] and v["error_since"] == since.isoformat()
    assert "ha_waiting" in HTML and 'card hero\'+(st.error?" stale"' in HTML


def test_gateway_rate_and_silent_gateways(tmp_path):
    t = Tracker()
    for i in range(30):
        t.ingest([{"address": "C1:00:00:00:00:01", "source": "AA:00:00:00:00:01", "rssi": -60}], now=1000 + i * 3)
    t.ingest([{"address": "C1:00:00:00:00:01", "source": "AA:00:00:00:00:01", "rssi": -60}], now=1100)
    assert t.sources["AA:00:00:00:00:01"]["rate"] > 0
    from bifrost_app.blehub import SILENT_S, BleHub
    from bifrost_app.store import Store

    hub = BleHub(Store(":memory:"))
    hub.tracker.sources = {"A": {"name": "Shelly A", "last": 0.0 + 1, "count": 5}, "B": {"name": "Shelly B", "last": 5000.0, "count": 5}}
    v = hub.view([], {}, now=5000.0 + 1)
    assert [x["name"] for x in v["silent"]] == ["Shelly A"] and SILENT_S == 600
    assert {x["source"]: x["ago"] for x in v["scanners"]}["B"] == 1


def test_push_for_strange_moments_is_on_by_default_and_limited(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "p.db"))
    sent = []
    svc.send_notification = lambda msg, test=False, **kw: sent.append(msg) or True
    assert svc.notify_view()["deviations"] is True
    for i in range(8):
        svc.brain.inbox.deviation("unexplained", f"door{i}", {"door": f"binary_sensor.d{i}"}, datetime.now(UTC) - timedelta(seconds=i))
    assert len(sent) == 5  # at most DEV_PUSH_MAX a day
    svc.set_dev_push(False)
    svc.brain.inbox.deviation("unexplained", "doorX", {"door": "binary_sensor.x"}, datetime.now(UTC))
    assert len(sent) == 5


def test_editor_has_zoom_full_screen_and_nudge():
    for needle in ('id="peZoomIn"', 'id="peFull"', "data-penudge", "touchmove", "pe_nudge_wall"):
        assert needle in HTML
