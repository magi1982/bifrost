"""0.51 part B: outside areas are called "Zone" and are clearly visible on the map and on the card."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
CARD = (ROOT / "custom_components" / "bifrost_bridge" / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")
HOUSEMAP = (ROOT / "bifrost" / "app" / "bifrost_app" / "housemap.py").read_text(encoding="utf-8")


def _vals(src: str, key: str) -> list[str]:
    return re.findall(r"(?<=[,{ \n])" + key + r':"((?:[^"\\]|\\.)*)"', src)


def _lum(h: str) -> float:
    h = h.lstrip("#")
    c = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _contrast(a: str, b: str) -> float:
    la, lb = sorted([_lum(a), _lum(b)])
    return (lb + 0.05) / (la + 0.05)


def test_zone_name_in_german_and_english():
    assert _vals(HTML, "hm_t_outside") == ["Zone", "Zone"]
    assert _vals(HTML, "pe_ov_outside") == ["Zonen", "Zones"]
    assert _vals(HTML, "hm_as_out") == ["Auf der Karte als Zone", "Show as zone on the map"]
    assert 'l_outdoor: "Zonen"' in CARD and 'l_outdoor: "Zones"' in CARD


def test_no_old_word_left_in_ui_strings():
    ui = re.findall(r'(?<=[,{ \n])[a-z_0-9]+:"((?:[^"\\]|\\.)*)"', HTML) + re.findall(r'[a-zA-Z_0-9]+: "((?:[^"\\]|\\.)*)"', CARD)
    bad = [s for s in ui if re.search(r"aussenbereich|outside area|outdoor area", s, re.I)]
    assert not bad, bad


def test_spots_keep_their_own_word():
    # a spot (sofa, bed) is "Platz" / "spot" – never "Zone", so one word means one thing
    assert _vals(HTML, "pe_g_zones") == ["Plätze", "Spots"]
    assert _vals(HTML, "hm_zone_ph") == ["Neuer Platz, z. B. Sofa", "New spot, e.g. sofa"]
    for k in ("hm_how_zone", "oe_k_zones", "oen_zone", "pe_zone", "sum_zones_changed"):
        assert not any("zone" in v.lower() for v in _vals(HTML, k)), k


def test_zone_fill_stands_out_from_the_page():
    light = re.search(r":root\{--hm-ground:(#[0-9a-f]{6});--hm-idle:#[0-9a-f]{6};--hm-out:(#[0-9a-f]{6});--hm-zline:(#[0-9a-f]{6})", HTML)
    dark = re.search(r"\[data-theme=dark\]\{--hm-ground:(#[0-9a-f]{6});--hm-idle:#[0-9a-f]{6};--hm-out:(#[0-9a-f]{6});--hm-zline:(#[0-9a-f]{6})", HTML)
    assert light and dark
    for ground, fill, line in (light.groups(), dark.groups()):
        assert _contrast(fill, ground) >= 1.3
        assert _contrast(fill, "#ffffff" if ground == light.group(1) else "#1c1f26") >= 1.3  # the card background around the map
        assert _contrast(line, fill) >= 1.5  # the dashed edge and the hatch are readable on the fill
    # the card uses the same zone colours and stands out from the ground of every style
    m = re.search(r'c\.out = mode === "dark" \? "(#[0-9a-f]{6})" : "(#[0-9a-f]{6})"; c\.zline = mode === "dark" \? "(#[0-9a-f]{6})" : "(#[0-9a-f]{6})"', CARD)
    assert m and m.group(2) == light.group(2) and m.group(1) == dark.group(2)
    for g in re.findall(r'ground: "(#[0-9a-f]{6})"', CARD):
        fill = m.group(1) if _lum(g) < 0.2 else m.group(2)
        assert _contrast(fill, g) >= 1.3, g
    # presets in housemap (Light, Grey) are visible too
    for fill in re.findall(r'"outside": "(#[0-9a-f]{6})"', HOUSEMAP):
        ground = "#0e1015" if _lum(fill) < 0.2 else "#e9ebee"
        assert _contrast(fill, ground) >= 1.3, fill


def test_zone_is_hatched_with_a_dashed_edge_and_a_chip():
    assert 'class="hmzh"' in HTML and "fill:url(#'+zh+')" in HTML
    assert ".hmroom.out .rf{fill:var(--hm-out);stroke:var(--hm-zline);stroke-width:calc(2 * var(--u));stroke-dasharray" in HTML
    assert "labels+='<g class=\"hmlab out" in HTML  # live: the zone name as a chip
    assert 'id="${id}zh"' in CARD and 'fill="url(#${id}zh)"' in CARD
    assert 'stroke="${c.zline}" stroke-opacity=".9" stroke-width="2" stroke-dasharray="8 6"' in CARD
