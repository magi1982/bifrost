"""0.38: new menu (7 areas + Experts), plain words, old links still work (example data only)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")


def test_new_areas_and_experts_last():
    nav = HTML.split("var NAV=[", 1)[1].split("];", 1)[0]
    order = [a for a in ("home", "map", "people", "loc", "recog", "safety", "setup", "xp") if f'["{a}",' in nav]
    assert order == ["home", "map", "people", "loc", "recog", "safety", "setup", "xp"]
    assert nav.index('["xp",') > nav.index('["setup",')  # Experts at the end
    for de in ('nav_home:"Zuhause"', 'nav_loc:"Ortung"', 'nav_recog:"Gewohnheiten"', 'nav_xp:"Experten"', 'sub_rx:"Gateways"', 'sub_signal:"Messpunkte"'):
        assert de in HTML


def test_old_links_land_on_the_new_pages():
    for old in ('"house/ble":["loc","rx"]', '"setup/entities":["xp","raw"]', '"status/bifrost":["xp","learn"]', '"setup/signals":["setup","sens"]'):
        assert old in HTML
    assert 'balance:["xp","balance"]' in HTML and 'status:["home","now"]' in HTML and 'house:["map","live"]' in HTML
    assert 'go(h||"home/now")' in HTML and 'href="#loc/rx"' in HTML and 'href="#house/ble"' not in HTML


def test_bluetooth_card_is_split_into_receivers_nearby_and_experts():
    assert 'SM("rx")+rxCard()+SM("near")+bleCard("near")+SM("locfine")+bleCard("fine")' in HTML
    assert "function miniBlock()" in HTML and ".hmtabs{display:none!important}" in HTML  # the menu replaces the inner map tabs
    assert 'SM("now")+h+base+last24+nowAdd+add+guest+SM("learn")' in HTML and 'SM("heimdall")' not in HTML


def test_plain_words_and_glossary():
    for gone in (
        "Bluetooth-Proxys",  # 0.48: the maintainer wants "Gateway" again
        'pe_t_hull:"Hülle"',
        'oe_title:"Bifrost-Entitäten"',
        'tab_dev:"Vorfälle"',
        'ble_title:"Bluetooth in der Nähe"',
    ):
        assert gone not in HTML, gone
    gl = (ROOT / "GLOSSARY.md").read_text(encoding="utf-8")
    assert "| gateway | Gateway |" in gl and "| measuring points | Messpunkte |" in gl and "Experten" in gl
    assert "Menu (0.38)" in (ROOT / "DESIGN.md").read_text(encoding="utf-8")
