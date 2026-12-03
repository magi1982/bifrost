"""0.48 C: app shell and pages – push topics, gateway words, people without ways, experts pages, design rules (example data only)."""

import re
from pathlib import Path

import pytest

from bifrost_app import blehub, bleicons, web
from bifrost_app.service import PUSH_TOPICS

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "bifrost" / "app" / "bifrost_app"
HTML = (APP / "static" / "index.html").read_text(encoding="utf-8")


def _svc(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "b.db"))
    svc.store.set_value("notify_target", "mobile_app_example_phone")
    return svc


def test_push_topics_default_on_and_switch(tmp_path):
    svc = _svc(tmp_path)
    assert set(svc.push_topics()) == set(PUSH_TOPICS)
    assert all(svc.push_topics().values())
    out = svc.set_push_topic({"topic": "doorbell", "on": False})
    assert out["topics"]["doorbell"] is False and out["topics"]["security"] is True
    assert svc.notify_view()["topics"]["doorbell"] is False
    # "patterns" keeps the switch of 0.20
    svc.set_push_topic({"topic": "patterns", "on": False})
    assert svc.store.get_value("dev_push") == "off" and svc.push_topics()["patterns"] is False


@pytest.mark.parametrize(
    "body",
    [None, [], {"topic": "nope", "on": True}, {"topic": "doorbell", "on": "yes"}, {"topic": "doorbell"}, {"topic": 1, "on": False}],
)
def test_push_topic_validation(tmp_path, body):
    svc = _svc(tmp_path)
    with pytest.raises(ValueError):
        svc.set_push_topic(body)


def test_push_blocked_when_topic_off_but_test_still_sends(tmp_path):
    svc = _svc(tmp_path)
    client = svc.client
    assert svc.send_notification("ring", topic="doorbell") is True
    svc.set_push_topic({"topic": "doorbell", "on": False})
    client.published.pop("notify.mobile_app_example_phone", None)
    assert svc.send_notification("ring", topic="doorbell") is False
    assert "notify.mobile_app_example_phone" not in client.published
    assert svc.send_notification("other", topic="security") is True
    assert svc.send_notification("test", test=True, topic="doorbell") is True


def test_push_call_sites_carry_a_topic():
    src = "".join((APP / f).read_text(encoding="utf-8") for f in ("service.py", "svc_ble.py"))
    for topic in PUSH_TOPICS:
        if topic == "patterns":
            continue
        assert f'topic="{topic}"' in src, topic
    assert '"/api/notify/topics"' in Path(web.__file__).read_text(encoding="utf-8")


def test_ways_are_gone():
    assert not hasattr(blehub, "MAX_MOVES")
    for f in ("service.py", "svc_house.py", "blehub.py"):
        s = (APP / f).read_text(encoding="utf-8")
        assert "self.ble.moves" not in s and "ble_moves" not in s, f
    assert "self.moves" not in (APP / "blehub.py").read_text(encoding="utf-8")
    assert '["people","--n-teal",[["people","people"]]],' in HTML  # the sub-page "Ways" is gone
    assert '"people/moves":["people","people"]' in HTML  # old links still land on People


def test_ble_rows_carry_library_group():
    assert '"group": group_of(' in (APP / "blehub.py").read_text(encoding="utf-8")
    assert bleicons.group_of("iphone") == "personal"
    assert bleicons.group_of("bt") == "unknown"
    assert bleicons.group_of("car") == "mobility"


def test_gateway_word_everywhere_in_the_app():
    assert "Empfänger" not in HTML
    strings = re.findall(r'[a-z_0-9]+:"([^"]*)"', HTML)
    assert not [s for s in strings if re.search(r"\b[Rr]eceivers?\b", s) and "AV receiver" not in s]
    gl = (ROOT / "GLOSSARY.md").read_text(encoding="utf-8")
    assert "| gateway | Gateway |" in gl


def test_experts_have_everyday_and_calendar_pages():
    assert '["everyday","recog"]' in HTML and '["cal","recog"]' in HTML and '["locfine","house"]' in HTML
    assert "sub_cal:" in HTML and 'SM("cal")' in HTML
    for k in ("xp48_g_departures", "xp48_g_wrong_empty", "xp48_cal_x", "xp48_cal_y", "xp48_cal_read", "xp48_hr_read"):
        assert HTML.count(k + ':"') == 2, k  # German and English


def test_charts_have_axis_words_and_how_to_read():
    for k in ("gw48_chart", "gw48_x", "gw48_read"):
        assert HTML.count(k + ':"') == 2, k
    assert 'class="howread"' in HTML or "u48How(" in HTML


def test_banner_over_full_width():
    assert ".appbar .bar-top{position:fixed;left:0;right:0;top:0;height:56px;max-width:none" in HTML


def test_design_rules_and_pre_push_check():
    design = (ROOT / "DESIGN.md").read_text(encoding="utf-8")
    assert "## 6. Design principles" in design
    claude = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert "DESIGN.md` §6" in claude


def test_version_048_and_changelog():
    from bifrost_app import __version__

    root = APP.parent.parent.parent
    major, minor = (int(x) for x in __version__.split(".")[:2])
    assert (major, minor) >= (0, 48)  # 0.49: the version moves on
    log = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [0.48.0] – 2026-12-03" in log
    assert log == (root / "bifrost" / "CHANGELOG.md").read_text(encoding="utf-8")
    docs = (root / "bifrost" / "DOCS.md").read_text(encoding="utf-8")
    assert "### New in 0.48" in docs and "### Neu in 0.48" in docs
