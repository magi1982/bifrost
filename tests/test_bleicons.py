"""0.21: 100 device symbols for Bluetooth devices, short and full names on the live map."""

import re
from pathlib import Path

from bifrost_app import bleicons as bi
from bifrost_app import bluetooth as bt
from bifrost_app.blehub import BleHub
from bifrost_app.store import Store

HTML = (Path(__file__).resolve().parent.parent / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
ADDR = "C1:22:33:44:55:66"


def test_there_are_100_symbols_and_every_rule_recognises_its_sample():
    assert len(bi.ICONS) == 100 and len(set(bi.ICONS)) == 100
    for icon, _t, _p, _s, _c, sample in bi.RULES:
        assert bi.icon_for(sample, set(), set(), None) == icon, (icon, sample)


def test_every_symbol_has_a_glyph_and_words_in_both_languages():
    bi_block = re.search(r"var BI=\{(.*?)\};\n", HTML, re.S).group(1)
    glyphs = set(re.findall(r"(?:^|,)(\w+):\[", bi_block))
    words = re.search(r"var W=\{(.*?)\};Object", HTML, re.S).group(1)
    names = dict(re.findall(r'(\w+):\["([^"]+)","[^"]+"\]', words))
    assert glyphs == set(bi.ICONS)
    assert set(names) == set(bi.ICONS)
    assert all(len(w) <= 12 for w in names.values())  # the type word fits a short name


def test_describe_uses_apple_type_name_service_company_in_this_order():
    assert bt.describe({"manufacturer_data": {"76": "0719aa"}}, "")[0] == "buds"
    assert bt.describe({"manufacturer_data": {"76": "1005aa"}}, "Anna's Apple Watch")[0] == "watch"  # the name says more
    assert bt.describe({"manufacturer_data": {"1177": "aa"}}, "") == ("thermo", "Ruuvi")
    assert bt.describe({"manufacturer_data": {str(0x022B): "aa"}}, "") == ("car", "Tesla")
    assert bt.describe({"service_uuids": ["0000181d-0000-1000-8000-00805f9b34fb"]}, "")[0] == "scale"
    assert bt.describe({"manufacturer_data": {"89": "00"}}, "") == ("diy", None)  # a chip maker is no brand
    assert bt.describe({"manufacturer_data": {str(0x0922): "aa"}}, "")[0] == "brand"
    assert bt.describe({}, "") == ("bt", None)


def test_model_name_is_short_and_never_a_serial():
    assert bt.model_name("JBL Flip 6", "JBL") == "Flip 6"
    assert bt.model_name("ATC_8F12C4", None) is None
    assert bt.model_name("A3F29C11", None) is None
    assert bt.model_name("Mi Smart Band 8 Pro", None) is None


def test_a_vague_advert_does_not_replace_a_known_symbol_and_the_symbol_is_kept():
    st = Store(":memory:")
    hub = BleHub(st)
    hub.tracker.ingest([{"address": ADDR, "source": "AA:00:00:00:00:01", "rssi": -60, "name": "JBL Flip 6"}], now=10)
    hub.tracker.ingest([{"address": ADDR, "source": "AA:00:00:00:00:01", "rssi": -60}], now=11)
    assert hub.tracker.devices[ADDR].icon == "speaker"
    hub.persist(now=1000)
    again = BleHub(st)
    assert again.tracker.devices[ADDR].icon == "speaker"  # a fixed address keeps its symbol after a restart


def test_rows_carry_symbol_and_names():
    hub = BleHub(Store(":memory:"))
    hub.tracker.ingest([{"address": ADDR, "source": "AA:00:00:00:00:01", "rssi": -60, "name": "JBL Flip 6", "manufacturer_data": {"87": "00"}}], now=10)
    rows = hub.positions({}, [], {}, {}, now=11)
    r = rows[0]
    assert (r["icon"], r["brand"], r["model"], r["full"]) == ("speaker", "JBL", "Flip 6", "JBL Flip 6")
    irk = "41:22:33:44:55:66"
    hub.tracker.ingest([{"address": irk, "source": "AA:00:00:00:00:01", "rssi": -55}], now=12)
    states = {"device_tracker.phone_x": {"attributes": {"current_address": irk, "friendly_name": "Phone X"}}}
    row = next(x for x in hub.positions({}, [], states, {"device_tracker.phone_x": "Person X"}, now=13) if x["irk"])
    assert row["icon"] == "iphone" and row["person"] == "Person X" and row["full"] == "Phone X"


def test_map_has_the_name_switch_and_family_keeps_teal():
    assert 'data-binm="' in HTML and "bf_names" in HTML
    assert 'c=fam?"--people":' in HTML  # 0.42: a family device has the people disc, with the symbol of its device
