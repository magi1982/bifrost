"""0.50 P1: design and GUI (proposals 1–8, 12) and bugs B3–B6."""

import re
from pathlib import Path

from bifrost_app import guard
from bifrost_app.people import EST_AWAY, EST_HOME, NO_DEVICE, estimate_no_device, ledger, validate

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
STYLE = HTML.split("<style>", 1)[1].split("</style>", 1)[0]


def _tx(key: str) -> list[str]:
    return re.findall(r"(?<![\w])" + key + r':"([^"]*)"', HTML)


# ---------- bugs ----------
def test_b3_one_number_format():
    assert HTML.count("function fmtNum(") == 1
    assert 'function fmtNum(v){var x=String(Math.round(v*10)/10);return LANG==="de"?x.replace(".",","):x;}' in HTML


def test_b4_gateway_rate_shows_measuring_while_fresh():
    assert 'function rxNoRate(s){return s&&s.ago!=null&&s.ago<180?t("rx_measuring"):"–";}' in HTML
    assert HTML.count("rxNoRate(") >= 4  # definition + three places
    assert _tx("rx_measuring") == ["misst …", "measuring …"]


def test_b5_day_band_ignores_future_points():
    band = HTML.split("function h24Segs(hist,start,now){", 1)[1].split("\nfunction ", 1)[0]  # 0.51: the new chart
    assert "hist=hist.filter(function(p){return Date.parse(p.ts)<=now;});" in band
    assert "Math.min(now," in band and "if(t1<=start||t1<=t0)return;" in band


def test_b6_no_signal_word_in_sensor_texts():
    for key in ("se48_hint", "wk_signals", "oe_safety_warn"):
        vals = _tx(key)
        assert len(vals) == 2, key
        for v in vals:
            assert "Signal" not in v and "signal" not in v, (key, v)
    assert _tx("wk_signals") == ["Genutzte Sensoren", "Sensors used"]


# ---------- 1 · map view menu ----------
def test_1_live_map_has_one_view_menu():
    assert 'id="hmViewBtn" data-hmview="1" aria-expanded="' in HTML
    panel = HTML.split("function hmViewPanel(d,F){", 1)[1].split("\nfunction ", 1)[0]
    for part in ('data-binm="', "hmMapBar(d)", 'data-hmopt="grid"', 'data-hmopt="side"', 'data-hmopt="full"', 't("hmv_look")', 't("hmv_show")', 'class="sect"'):
        assert part in panel, part
    assert 'if(mode==="live"&&!E&&V4.hmView)h+=hmViewPanel(d,F);' in HTML
    assert 'if(mode==="live"&&!E)h+=hmMapBar(d);' not in HTML  # the bar moved into the panel
    assert "function hmOptsRow(" not in HTML  # the old chip row is gone
    assert '"2D</button>' not in HTML or 'data-h3="0"' in HTML  # 2D/3D stays visible
    assert _tx("hmv_look") == ["Licht und Schatten", "Light and shadow"]
    assert ".hmview{" in STYLE


# ---------- 2 · edit start page ----------
def test_2_edit_start_shows_floor_previews():
    assert 'h+=mode==="config"?hmEditGrid(d,FL):' in HTML
    grid = HTML.split("function hmEditGrid(d,FL){", 1)[1].split("\nfunction ", 1)[0]
    assert 'class="hmeg-pv" data-hmedit="' in grid and "hmEditPv(d,fl)" in grid and 'data-hmver="' in grid
    assert _tx("hmeg_meta") == ["{r} Räume · {g} Gateways", "{r} rooms · {g} gateways"]
    assert ".hmeg{" in STYLE and "@media(max-width:699px){.hmeg{" in STYLE


# ---------- 3 · line symbols for categories ----------
def test_3_categories_use_line_symbols_not_emoji():
    assert "var CAT_LINE={motion:" in HTML and "function catLine(cats)" in HTML
    assert 'if(String(u).indexOf("api/entities")===0&&d&&d.categories)catLine(d.categories);' in HTML
    assert "c.icon+' '+t(\"cat_pick\")" not in HTML
    assert ".icon+' '+esc(trText(" not in HTML
    assert "return x?trText(x.name):" in HTML  # catLbl: text only


# ---------- 4 · safety check calm while home ----------
def test_4_safety_check_is_calm_while_home():
    assert 'var calm=bad&&["home","asleep","arriving"].indexOf(dd.state)>=0' in HTML
    assert _tx("me_calm") == ["Nicht nötig, solange jemand daheim ist.", "Not needed while somebody is home."]
    assert len(_tx("me_calm_n")) == 2


# ---------- 5 · day score ----------
def test_5_day_score_shows_judged_time_first():
    assert "jm>=360?" in HTML and 'fmtK("sc_judged",{t:hm(jm)})' in HTML
    assert _tx("sc_judged") == ["Beurteilt: {t} von 24 h", "Judged: {t} of 24 h"]
    assert len(_tx("sc_few")) == 2


# ---------- 6 · design button ----------
def test_6_design_button_is_a_symbol_on_phones():
    assert '<svg class="tbi"' in HTML and 'tb.setAttribute("aria-label",lbl)' in HTML
    assert "@media(max-width:699px){#themeBtn .tbl{display:none}" in STYLE


# ---------- 7 · one control per suggestion ----------
def test_7_suggestion_has_only_the_switch():
    inbox = HTML.split("function inboxCard(", 1)[1].split("\nfunction ", 1)[0]
    assert "data-ibno=" not in inbox


# ---------- 8 · people without a device ----------
def _people():
    return [
        validate({"name": "Person A", "trackers": ["device_tracker.phone_a"]}),
        validate({"name": "Kind A", "may_be_alone": True}),
        validate({"name": "Guest A", "kind": "visitor"}),
    ]


def test_8_estimate_from_motion_and_house():
    states = {"device_tracker.phone_a": "home"}
    led = estimate_no_device(ledger(_people(), states), 0.5, 10)
    kid = next(r for r in led["people"] if r["name"] == "Kind A")
    assert kid["state"] == NO_DEVICE and kid["estimate"] == EST_HOME and kid["estimate_reason"] == "motion"
    led = estimate_no_device(ledger(_people(), states), 0.9, None)
    assert next(r for r in led["people"] if r["name"] == "Kind A")["estimate_reason"] == "house_home"
    led = estimate_no_device(ledger(_people(), states), 0.1, 120)
    kid = next(r for r in led["people"] if r["name"] == "Kind A")
    assert kid["estimate"] == EST_AWAY and kid["state"] == NO_DEVICE
    led = estimate_no_device(ledger(_people(), states), 0.5, 120)
    assert next(r for r in led["people"] if r["name"] == "Kind A")["estimate"] is None  # unclear: no estimate


def test_8_estimate_never_for_visitors_or_tracked_people():
    led = estimate_no_device(ledger(_people(), {"device_tracker.phone_a": "home"}), 0.95, 1)
    assert "estimate" not in next(r for r in led["people"] if r["name"] == "Person A")
    assert "estimate" not in next(r for r in led["people"] if r["name"] == "Guest A")


def test_8_estimate_changes_nothing_for_the_decision():
    states = {"device_tracker.phone_a": "not_home"}
    plain = ledger(_people(), states)
    est = estimate_no_device(ledger(_people(), states), 0.95, 1)
    keys = ("all_away", "no_device", "home", "unclear")
    assert {k: plain[k] for k in keys} == {k: est[k] for k in keys}
    assert [r["state"] for r in plain["people"]] == [r["state"] for r in est["people"]]
    assert "estimate" not in Path(guard.__file__).read_text(encoding="utf-8")


def test_8_ui_shows_estimate_with_grey_mark():
    assert "function pEst(r){" in HTML and "function pStatePill(r,fill){" in HTML
    assert "var end=pStatePill(now,true)+" in HTML
    assert _tx("est_mark") == ["Schätzung", "Estimate"]
    assert _tx("probably_home") == ["Wahrscheinlich daheim", "Probably home"]
    assert ".estm{" in STYLE and "border:1px dashed var(--sec)" in STYLE


# ---------- 12 · clean-up ----------
def test_12_fewer_render_steps_same_behaviour():
    assert "var _render5=render;" not in HTML and "var _render6=render;" not in HTML
    assert len(re.findall(r"var _render\w*=render;", HTML)) <= 5  # was 7 (_render … _render48)
    assert "render=function(){comboClose();_render48();comboAll();try{bind48();}" in HTML
    assert "if(was&&V4.medit&&Math.abs(window.scrollY-y)>2)window.scrollTo(0,y);" in HTML


def test_12_dead_code_removed():
    assert "ms_glass" not in HTML
    assert 'class="hmfloorname glass"' not in HTML
    assert HTML.count("function viewPeople(") == 0 and "viewPeople=function(){" in HTML
    assert "function personForm(p,d){" in HTML  # still used by the 0.48 people page


def test_times_follow_the_ui_language_and_no_emoji_in_shadow_banner():
    from pathlib import Path

    html = (Path(__file__).resolve().parent.parent / "bifrost/app/bifrost_app/static/index.html").read_text(encoding="utf-8")
    assert "toLocaleTimeString()" not in html  # a German UI never shows "1:01:47 PM"
    assert "🕶" not in html


def test_version_050_and_changelog():
    from pathlib import Path

    from bifrost_app import __version__

    root = Path(__file__).resolve().parent.parent
    assert __version__ == "0.50.0"
    log = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [0.50.0] – 2026-12-03" in log
    assert log == (root / "bifrost" / "CHANGELOG.md").read_text(encoding="utf-8")
    docs = (root / "bifrost" / "DOCS.md").read_text(encoding="utf-8")
    assert "### New in 0.50" in docs and "### Neu in 0.50" in docs
