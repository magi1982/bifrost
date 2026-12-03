"""0.50 review: small fixes found in the full review after 0.49."""

from pathlib import Path

HTML = (Path(__file__).resolve().parent.parent / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")


def test_silent_gateway_shows_no_old_rate():
    from bifrost_app.blehub import BleHub
    from bifrost_app.store import Store

    hub = BleHub(Store(":memory:"))
    hub.tracker.sources = {
        "A": {"name": "Shelly A", "last": 1000.0, "count": 5, "rate": 40.0},
        "B": {"name": "Shelly B", "last": 5000.0, "count": 5, "rate": 12.0},
    }
    v = {x["source"]: x["rate"] for x in hub.view([], {}, now=5001.0)["scanners"]}
    assert v == {"A": 0, "B": 12.0}  # A is silent for more than 2 min: no old bar in the chart


def test_damping_text_no_longer_names_the_house_type():
    assert "nach Bauart" not in HTML and "by build type" not in HTML  # the house type is gone since 0.48
