"""0.42: map colours "colour = state, shape = device" and one line symbol set (app, card, lists)."""

import re
from pathlib import Path

from bifrost_app import housemap

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
CARD = (ROOT / "custom_components" / "bifrost_bridge" / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")
STATES = ("people", "motion", "open", "lightc", "radio", "alert")


def _block(src: str, start: str) -> str:
    a = src.index(start)
    return src[a : src.index("};", a)]


def _hex_pairs(text: str) -> dict:
    return dict(re.findall(r"(\w+): ?\"(#[0-9a-f]{6})\"", text))


def test_card_state_table_has_six_states_and_calm():
    st = _block(CARD, "const STATE = {")
    light = _hex_pairs(st[st.index("light:") : st.index("dark:")])
    dark = _hex_pairs(st[st.index("dark:") :])
    assert set(light) == set(dark) == set(STATES) | {"calm"}
    assert len(set(light[k] for k in STATES)) == 6  # one colour per state
    use = dict(re.findall(r"(\w+):\"(\w+)\"", _block(CARD, "const STATE_USE = {")))
    assert use and set(use.values()) <= set(STATES)  # every thing on the map uses one of the 6
    assert use["door"] == use["window"] == use["blind"] == "open" and use["lamp"] == "lightc" and use["receiver"] == "radio"


def test_app_css_and_table_match_the_card():
    st = _block(CARD, "const STATE = {")
    light = _hex_pairs(st[st.index("light:") : st.index("dark:")])
    dark = _hex_pairs(st[st.index("dark:") :])
    for mode, vals in (("light", light), ("dark", dark)):
        sel = ":root{--people:" if mode == "light" else "[data-theme=dark]{--people:"
        css = HTML[HTML.index(sel) : HTML.index("}", HTML.index(sel))]
        for k, v in vals.items():
            assert f"--{k}:{v}" in css, (mode, k)
    table = _block(HTML, "var STATE_COLORS={")
    assert set(re.findall(r"(\w+):\"var\(--\1\)\"", table)) == set(STATES) | {"calm"}


def test_calm_is_grey_and_orange_only_open():
    neon = _block(HTML, "var MAPCOL_DEF={")
    for k in ("furniture", "stairs", "pergola", "doors"):
        assert re.search(k + r':"#8b91a1"', neon) and re.search(k + r':"#5d6478"', neon), k
    assert "#f57200" not in neon and "#8a2be2" not in neon
    mk = _block(HTML, "var MK_COL={")
    assert "n-orange" not in mk and "n-violet" not in mk
    assert ".hmmark.open{--mc:var(--open)!important}" in HTML  # an open door or window is always orange
    assert 'var GW_COL={used:"var(--radio)",unplaced:"var(--calm)",silent:"var(--alert)",none:"var(--calm)",pending:"var(--calm)"}' in HTML
    assert 'HSC={motion:"--motion",open:"--open",light:"--lightc",media:"--motion",alarm:"--alert",' in HTML
    # Light and Grey presets use the state colours for people and motion
    for p in ("white", "grey"):
        assert housemap.PRESETS[p]["light"]["people"] == "#00a88a" and housemap.PRESETS[p]["dark"]["motion"] == "#a6ff3b"


def test_no_bluetooth_group_colour_on_the_map():
    bi_col = HTML[HTML.index("function biCol(r)") : HTML.index("\n", HTML.index("function biCol(r)"))]
    assert "var(--radio)" in bi_col and "var(--people)" in bi_col and '[0]+")"' not in bi_col
    assert 'c=fam?"--people":!b[0]?"":list?b[0]:"--radio"' in HTML  # the group colour only in lists
    assert "biDisc(r.icon,r.irk&&r.person,1)" in HTML


def test_one_line_symbol_set_in_app_and_card():
    gl = dict(re.findall(r"^ (\w+): '([^']*)',$", _block(CARD, "const GL = {"), re.M))
    ls = dict(re.findall(r"(\w+):'([^']*)'", _block(HTML, "var LINE_SET={")))
    assert len(gl) >= 40 and gl == ls  # the same set, the same paths
    for name, path in gl.items():
        assert "stroke-width" not in path, name  # the stroke comes from the wrapper (1.8, 2 in a disc)
        nums = [float(x) for x in re.findall(r"-?\d*\.?\d+", re.sub(r"#fff|[a-zA-Z-]+=", " ", path))]
        assert all(-0.01 <= abs(n) <= 24 for n in nums), name  # drawn on the 24 grid
    assert 'stroke-width="1.8"' in CARD and 'stroke-linecap="round" stroke-linejoin="round"' in CARD
    assert "function lineIcon(n,col,sw)" in HTML and "(sw||1.8)" in HTML
    for k in ("phone", "gw", "motion", "door", "key"):
        assert f'{k}:lineGlyph("' in HTML
    assert 'HM_GLYPH.lamp=lineGlyph("bulb")' in HTML
    assert ".biglyph{fill:none;stroke:#fff;stroke-width:2;" in HTML  # the 100 Bluetooth symbols in the same stroke


def test_design_file_is_in_the_repo():
    f = ROOT / "docs" / "design" / "kartendesign-final.html"
    assert f.exists() and "Bifrost" in f.read_text(encoding="utf-8")
