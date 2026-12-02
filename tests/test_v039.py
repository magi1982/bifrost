"""0.39: design "HA clear" – tokens, 5 font sizes, one component set, charts with aria labels and tooltips."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
STYLE = HTML.split("<style>", 1)[1].split("</style>", 1)[0]
ALLOWED = {12, 14, 16, 20, 28}
# map and editor labels scale with the zoom and keep their own small sizes (DESIGN.md §4)
MAP_SIZES = {8.5, 9, 10, 10.5}


def test_tokens_in_one_place_light_and_dark():
    layer = STYLE.split('/* 0.39 design "HA clear"', 1)[1]
    for tok in ("--r:12px", "--r-s:10px", "--line:", "--sh:", "--fs-xl:28px", "--fs-l:20px", "--fs-m:16px", "--fs-s:14px", "--fs-xs:12px"):
        assert tok in layer, tok
    for light in ("--c-home:#2f8f00", "--c-sleep:#7429d1", "--c-away:#0094b3", "--c-leave:#d86400"):
        assert light in layer
    dark = layer.split("[data-theme=dark]{", 1)[1].split("}", 1)[0]
    for col in ("--c-home:#2fb00a", "--c-sleep:#b44dff", "--c-away:#00a0bb", "--c-leave:#f07510"):
        assert col in dark
    assert "--primary:#03a9f4" in STYLE  # HA blue for main buttons and selected items


def test_only_five_font_sizes_outside_the_map():
    sizes = [float(x) for x in re.findall(r"font-size:([0-9.]+)px", HTML)]
    sizes += [float(x) for x in re.findall(r"font:\d{3} ([0-9.]+)px", HTML)]
    sizes += [float(x) for x in re.findall(r'font-size="([0-9.]+)"', HTML)]
    bad = sorted({s for s in sizes if s not in ALLOWED and s not in MAP_SIZES})
    assert not bad, bad
    # the small map sizes are only used by map / editor / band classes
    for m in re.finditer(r"([^{}]*)\{[^{}]*font-size:(8\.5|9|10|10\.5)px", STYLE):
        sel = m.group(1).strip().split("}")[-1]
        assert re.search(r"\.(hm|mk|mc|pe-|bt|hav|biglyph)", sel), sel


def test_component_set():
    for rule in (
        ".switch{width:44px;height:26px}",
        ".b{border-radius:var(--r-s);font-size:var(--fs-s);min-height:36px}",
        ".b.no{color:var(--err)",
        "input[type=range]{accent-color:var(--pri)",
        ".pill.dot::before",
        ".sbar{",
        ".cic{",
        ".kpi .v{font-size:var(--fs-l)}",
        ".ring{",
    ):
        assert rule in STYLE, rule
    assert "font-variant-numeric:tabular-nums" in STYLE
    assert HTML.count('<h2><span class="cic">') >= 20  # card header with a round icon


def test_charts_have_aria_labels_and_tooltips():
    for fn in ("function rxSummary(", "function calChart(", "function dayLine("):
        body = HTML.split(fn, 1)[1].split("\nfunction ", 1)[0]
        assert 'role="img"' in body and "aria-label=" in body, fn
        assert "data-tip=" in body and 'class="hit"' in body, fn  # hover target bigger than the mark
    assert 'tp.className="tip"' in HTML and 'setAttribute("role","tooltip")' in HTML
    assert "var(--c-home)" in HTML.split("function dayLine(", 1)[1]


def test_pages_rebuilt():
    assert "function heroMini(" in HTML and 'class="kpis three"' in HTML  # Home: hero ring + 3 small cards
    assert "function pSure(" in HTML  # the ring shows the same number as the probability block
    assert "h+=rxSummary(b.scanners);" in HTML  # Locating: summary pills + bar chart per receiver
    assert "h+=inboxCard(E);" in HTML and "function bindInbox()" in HTML  # Sensors: "Bifrost suggests", grouped by room
    assert 'hr_title:"Trefferquote pro Tag"' in HTML and 'hr_title:"Hit rate per day"' in HTML
    assert 'ib_title:"Bifrost schlägt vor ({n})"' in HTML and 'ib_title:"Bifrost suggests ({n})"' in HTML


def test_design_md_has_the_rules():
    d = (ROOT / "DESIGN.md").read_text(encoding="utf-8")
    assert 'design "HA clear"' in d and "28 (hero, big number) · 20" in d and "#2f8f00" in d and "neon glow in dark mode" in d
