"""The navigation table in index.html: every area and sub-tab has a German and an English label.

0.38 (maintainer): 7 areas that each answer one question, plus Experts at the end."""

import re
from pathlib import Path

HTML = (Path(__file__).parent.parent / "bifrost/app/bifrost_app/static/index.html").read_text(encoding="utf-8")


def _nav():
    block = HTML.split("var NAV=[", 1)[1].split("];", 1)[0]
    areas = re.findall(r'\["(\w+)","--[\w-]+",\[((?:\["\w+","\w+"\],?)*)\]\]', block)
    return [(a, re.findall(r'\["(\w+)","(\w+)"\]', subs)) for a, subs in areas]


def _labels(lang):
    keys = set()
    for body in re.findall(r"Object\.assign\(TX\." + lang + r",\{(.*?)\}\);", HTML, re.S):
        keys |= set(re.findall(r"(\w+):", body))
    return keys


def test_areas_with_sub_tabs():
    nav = _nav()
    assert [a for a, _ in nav] == ["home", "map", "people", "loc", "recog", "safety", "setup", "xp"]
    assert all(subs for _, subs in nav)


def test_every_label_in_both_languages():
    for lang in ("de", "en"):
        keys = _labels(lang)
        for area, subs in _nav():
            assert "nav_" + area in keys, (lang, area)
            for sub, _view in subs:
                assert "sub_" + sub in keys, (lang, sub)


def test_sub_tabs_only_use_known_views():
    known = {"status", "house", "people", "recog", "dev", "questions", "balance", "setup"}
    for _, subs in _nav():
        assert {v for _, v in subs} <= known


def test_markers_exist_for_every_sub_tab():
    marked = set()
    for m in re.findall(r'SM\("([\w ]+)"\)', HTML):
        marked |= set(m.split())
    for _area, subs in _nav():
        for sub, view in subs:
            if view in ("dev", "questions", "balance"):  # one view per sub-tab, no markers needed
                continue
            assert sub in marked, sub


def test_menu_area_does_not_overwrite_the_area_filter_of_the_signal_list():
    html = HTML if "HTML" in globals() else open(__import__("pathlib").Path(__file__).resolve().parent.parent / "bifrost/app/bifrost_app/static/index.html", encoding="utf-8").read()
    assert "S.area=T[0]" not in html and "S.nav=T[0]" in html  # 0.15–0.21: the signal list in Setup stayed empty
    assert 'indexOf(S.area)>=0)S.area=""' in html  # a wrongly saved filter is cleaned up


def test_saving_a_map_cuts_away_the_empty_margin():
    html = open(__import__("pathlib").Path(__file__).resolve().parent.parent / "bifrost/app/bifrost_app/static/index.html", encoding="utf-8").read()
    assert "function cropToContent()" in html and "var cropped=cropToContent();" in html
    assert "E.shift.dx=r1(E.shift.dx+dx)" in html  # calibration points move along with the crop
