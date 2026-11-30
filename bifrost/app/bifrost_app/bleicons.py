"""Device symbols for Bluetooth devices (0.21): 100 types in 8 groups, recognised from public identifiers only.

Order of the checks: Apple message type → words in the advertised (or HA) name → Bluetooth service → company id.
Within one pass the first matching rule wins, so specific rules stand before general ones ("dishwasher" before
"washer", "Fire TV" before "TV"). ``brand`` = a company is known but not the type; ``bt`` = nothing known.
The glyphs and the words shown on the map live in the UI (static/index.html, table BI), keyed by the same ids.
"""

from __future__ import annotations

import re

# (icon, apple message types, name pattern, 16-bit services, company ids, sample name for the tests)
RULES: list[tuple[str, set[int], str, set[str], set[int], str]] = [
    # --- personal & computer ---
    ("iphone", {0x10, 0x0C, 0x0F, 0x05, 0x16}, r"\biphone\b", set(), set(), "iPhone"),
    ("tablet", set(), r"\bipad\b|galaxy tab|\btab s\d|tablet", set(), set(), "iPad"),
    ("laptop", set(), r"macbook|laptop|thinkpad|surface", set(), set(), "MacBook Pro"),
    ("pencil", set(), r"pencil|\bpen\b|stylus", set(), set(), "Pencil"),
    ("child", set(), r"\bkids?\b|junior|kinder", set(), set(), "Kids Tracker"),
    ("watch", set(), r"watch|fenix|forerunner|\bvenu\b|amazfit", set(), {0x0087}, "Galaxy Watch6"),
    ("band", set(), r"\bband\b|fitbit|inspire|\bpolar\b", {"180d"}, {0x0157, 0x006B}, "Mi Smart Band 8"),
    ("ring", set(), r"\boura\b|smart ?ring|galaxy ring", set(), {0x02B2, 0x0304}, "Oura"),
    ("phones", set(), r"\bwh-|\bqc ?\d|headphone|kopfh|momentum|airpods max|bose (nc|qc)", set(), {0x009E}, "WH-1000XM5"),
    ("buds", {0x07}, r"buds|airpods|pods\b|earbud|\bwf-", {"fe2c"}, set(), "Galaxy Buds2"),
    ("hearing", set(), r"hearing|phonak|oticon|signia|widex", {"fdf0"}, {0x0067, 0x0089, 0x0282, 0x0BA3, 0x0107}, "Phonak Audeo"),
    ("keyboard", set(), r"keyboard|\bkeys\b|tastatur", set(), set(), "MX Keys"),
    ("mouse", set(), r"\bmouse\b|mx master|\bmaus\b", set(), {0x01DA}, "MX Master 3"),
    ("glasses", set(), r"ray-?ban|glasses|brille", set(), set(), "Ray-Ban Meta"),
    ("vr", set(), r"\bquest\b|\bvr\b|vision pro", set(), set(), "Quest 3"),
    ("ereader", set(), r"kindle|tolino|kobo|e-?reader", set(), set(), "Kindle"),
    ("actioncam", set(), r"gopro|insta360|action ?cam", set(), set(), "GoPro 12"),
    ("camera", set(), r"camera|kamera|\beos\b|nikon|fujifilm", set(), set(), "EOS R6"),
    ("powerbank", set(), r"power ?bank|\banker\b", set(), set(), "Anker Powerbank"),
    ("handheld", set(), r"switch|joy-?con|steam ?deck", set(), set(), "Joy-Con (L)"),
    ("printer", set(), r"printer|drucker|officejet|deskjet|brother|epson|pixma", set(), set(), "HP OfficeJet"),
    ("presenter", set(), r"presenter|spotlight", set(), set(), "Logi Spotlight"),
    ("pc", set(), r"desktop-|\bpc\b|windows", set(), {0x0006}, "DESKTOP-4F2K"),
    ("android", set(), r"galaxy [saz]\d|pixel \d|android|oneplus|xperia", set(), {0x00E0}, "Pixel 8"),
    # --- entertainment ---
    ("display", set(), r"echo show|nest hub|smart display", set(), set(), "Echo Show 8"),
    ("stream", {0x09}, r"chromecast|fire ?tv|apple ?tv|roku|shield|google tv", set(), set(), "Fire TV Stick"),
    ("tv", set(), r"\btv\b|\[tv\]|bravia|oled\d|qled|webos", set(), {0x00C4}, "[TV] Samsung Q80"),
    ("soundbar", set(), r"soundbar|\bbeam\b|\barc\b|sonos", set(), {0x05A7}, "Sonos Arc"),
    ("assist", set(), r"\becho\b|nest (mini|audio)|homepod|google home|alexa", set(), set(), "Echo Dot"),
    ("pad", set(), r"controller|dualsense|dualshock|gamepad|8bitdo", set(), set(), "DualSense Wireless Controller"),
    ("console", set(), r"playstation|\bps[345]\b|xbox|nintendo", set(), set(), "PS5"),
    ("garageremote", set(), r"garage|\bgate\b|tor(ö|oe)ffner|h(ö|oe)rmann", set(), set(), "Garage Remote"),
    ("remote", set(), r"remote|fernbedienung|harmony", set(), set(), "Smart Remote"),
    ("projector", set(), r"projector|beamer|xgimi", set(), set(), "XGIMI Halo"),
    ("receiver", set(), r"\bavr\b|receiver|denon|\bamp\b", set(), set(), "Denon AVR"),
    ("radio", set(), r"radio|\bdab\b", set(), set(), "DAB Radio"),
    ("piano", set(), r"piano|\bmidi\b|roland", set(), set(), "Roland FP-30"),
    ("toy", set(), r"lego|\btoy\b|sphero|tonie", set(), set(), "LEGO Hub"),
    ("vinyl", set(), r"turntable|plattenspieler|vinyl", set(), set(), "Turntable"),
    ("speaker", set(), r"\bflip\b|\bcharge\b|boom|speaker|lautsprecher|soundlink|\bjbl\b|marshall", set(), {0x0057, 0x012D}, "JBL Flip 6"),
    # --- tags & keys ---
    ("findmy", {0x12}, r"find my", set(), set(), "Find My"),
    ("beacon", {0x02}, r"beacon", {"feaa"}, set(), "iBeacon-1"),
    ("carkey", set(), r"car ?key|key ?card|autoschl", set(), set(), "Key Card"),
    ("fob", set(), r"\bfob\b|keyfob|key ?ring|anh(ä|ae)nger", set(), set(), "Keyfob"),
    ("lock", set(), r"nuki|smart ?lock|\block\b|schloss", set(), set(), "Nuki_1A2B"),
    ("pet", set(), r"tractive|sureflap|surefeed|\bpet\b|katze|\bdog\b|collar", set(), set(), "Tractive GPS"),
    ("wallet", set(), r"wallet|portemonnaie|geldb", set(), set(), "Wallet"),
    ("suitcase", set(), r"luggage|suitcase|koffer", set(), set(), "Luggage Tag"),
    ("tag", set(), r"\btile\b|smarttag|chipolo|\btag\b", {"feed", "fd5a"}, {0x067C}, "Tile Mate"),
    # --- health (before the sensors: "fever thermometer" is not a room thermometer) ---
    ("fever", set(), r"fever|fieber", {"1809"}, set(), "Fever Thermometer"),
    ("glucose", set(), r"libre|dexcom|glucose|zucker", {"1808"}, set(), "Dexcom G7"),
    ("oxi", set(), r"oxi|spo2", {"1822"}, set(), "Pulse Oximeter"),
    ("heart", set(), r"blood ?pressure|blutdruck|heart|\bpuls\b", {"1810"}, set(), "Blood Pressure"),
    ("scale", set(), r"scale|waage|body\+|body comp", {"181d"}, {0x03FF}, "Body Scale"),
    ("pills", set(), r"\bpills?\b|medic|tablette", set(), set(), "Pill Box"),
    ("sleep", set(), r"sleep|schlaf", set(), set(), "Sleep Analyzer"),
    # --- household (before the sensors: "thermostat", "grill thermometer") ---
    ("trv", set(), r"cc-rt|\btrv\b|thermostat|radiator|heizk", set(), set(), "CC-RT-BLE"),
    ("grill", set(), r"meater|igrill|bbq|grill|\bmeat\b", set(), set(), "MEATER"),
    ("doorbell", set(), r"doorbell|klingel|ring video", set(), set(), "Doorbell"),
    ("dishwasher", set(), r"dishwasher|geschirr", set(), set(), "Dishwasher"),
    ("washer", set(), r"washer|washing|wasch|dryer|trockner", set(), set(), "Washer"),
    ("fridge", set(), r"fridge|freezer|k(ü|ue)hl", set(), set(), "Fridge"),
    ("kettle", set(), r"kettle|wasserkocher", set(), set(), "Smart Kettle"),
    ("coffee", set(), r"jura|nespresso|coffee|kaffee|de'?longhi", set(), set(), "Jura E8"),
    ("brush", set(), r"oral-?b|sonicare|toothbrush|zahnb", set(), {0x00DC}, "Oral-B iO"),
    ("vacuum", set(), r"roborock|roomba|vacuum|deebot|saug", set(), {0x0600}, "Roborock S8"),
    ("mower", set(), r"mower|m(ä|ae)her|automower|landroid", set(), set(), "Automower"),
    ("water", set(), r"gardena|irrigation|valve|bew(ä|ae)sser|sprinkler", set(), set(), "Gardena Valve"),
    ("pump", set(), r"\bspa\b|jacuzzi|whirlpool|\bpumpe?\b", set(), set(), "Spa Pump"),
    ("baby", set(), r"baby|nanit|owlet", set(), set(), "Baby Monitor"),
    ("humid", set(), r"humidifier|befeuchter", set(), set(), "Humidifier"),
    ("fan", set(), r"purifier|\bfan\b|ventilator|luftreiniger|dyson", set(), {0x0A12}, "Dyson Purifier"),
    ("cover", set(), r"blind|curtain|shade|rollo|storen|jalousie", set(), set(), "Curtain 3"),
    ("plug", set(), r"\bplug\b|steckdose|outlet", set(), set(), "Smart Plug"),
    ("bulb", set(), r"\bhue\b|bulb|\blamp|light(?! ?sensor)|led strip", set(), {0x060F}, "Hue Lamp"),
    ("kitchen", set(), r"\boven\b|backofen|cooktop|steamer", set(), {0x0BC1}, "Oven"),
    # --- sensors ---
    ("pool", set(), r"\bpool\b|ondilo|blue connect", set(), set(), "Pool Sensor"),
    ("plant", set(), r"flower ?care|miflora|plant|pflanze", set(), set(), "Flower care"),
    ("contact", set(), r"\bsbdw|window|fenster|door sensor|contact", set(), set(), "SBDW-002C"),
    ("motion", set(), r"\bsbmo|motion|bewegung|\bpir\b", set(), set(), "SBMO-003Z"),
    ("button", set(), r"\bsbbt|\bflic\b|button|taster", set(), set(), "SBBT-002C"),
    ("leak", set(), r"leak|water sensor|wasser", set(), set(), "Water Leak"),
    ("air", set(), r"aranet|airthings|co2|air ?quality|wave plus", set(), {0x0334}, "Aranet4"),
    ("smoke", set(), r"smoke|rauch", set(), set(), "Smoke Alarm"),
    ("presence", set(), r"presence|mmwave|\bfp2\b|pr(ä|ae)senz", set(), set(), "FP2 Presence"),
    ("lux", set(), r"\blux\b|light ?sensor|lichtsensor|illumin", set(), set(), "Lux Sensor"),
    ("vibration", set(), r"vibration", set(), set(), "Vibration"),
    ("mailbox", set(), r"mail ?box|letter ?box|briefkasten", set(), set(), "Mailbox"),
    ("weather", set(), r"weather|wetter", set(), set(), "Weather Station"),
    ("energy", set(), r"energy|power ?meter|\bstrom", set(), set(), "Energy Meter"),
    ("thermo", set(), r"atc_|lywsd|thermo|\btemp|hygro|govee|ruuvi|switchbot meter", {"181a", "fcd2", "fe95"}, {0x0499}, "ATC_8F12C4"),
    ("diy", set(), r"esphome|esp32|arduino", set(), {0x02E5, 0x0059}, "ESP32-test"),
    # --- mobility ---
    ("bikecomp", set(), r"\bedge \d|wahoo|elemnt|bike computer", set(), set(), "Edge 540"),
    ("ebike", set(), r"e-?bike|cobi|vanmoof|kiox", set(), set(), "Bosch eBike"),
    ("scooter", set(), r"scooter|ninebot|segway", set(), set(), "Ninebot Max"),
    ("moto", set(), r"motorrad|motorcycle|\bmoto\b|ducati|harley", set(), set(), "Motorcycle"),
    ("wallbox", set(), r"wallbox|easee|\bgo-?e\b|charger|zaptec", set(), set(), "Easee Home"),
    ("car", set(), r"tesla|\bbmw\b|\bvw\b|volkswagen|audi|mercedes|volvo|polestar|skoda|\bcar\b", set(), {0x022B}, "Tesla Model Y"),
]
ICONS = [r[0] for r in RULES] + ["brand", "bt"]
# 0.27: the colour group of each symbol (the sections of RULES above), for the dashboard card
_GROUP_START = {"iphone": "personal", "display": "entertainment", "findmy": "tags", "fever": "health", "trv": "household", "pool": "sensors", "bikecomp": "mobility"}
GROUPS: dict[str, str] = {}
_g = "personal"
for _r in RULES:
    _g = _GROUP_START.get(_r[0], _g)
    GROUPS[_r[0]] = _g


def group_of(icon: str) -> str:
    """Colour group of a symbol; "brand" and "bt" (nothing known) → "unknown"."""
    return GROUPS.get(icon, "unknown")


_RX = [(r[0], re.compile(r[2], re.I)) for r in RULES]


def icon_for(name: str, companies: set[int], services: set[str], apple_type: int | None, known_brand: bool = False) -> str:
    """The symbol for a device from its public identifiers (see the module doc for the order)."""
    if apple_type is not None:
        for icon, types, *_ in RULES:
            if apple_type in types:
                # an Apple device with a telling name (Watch, iPad, MacBook) – the name wins over "iPhone"
                return next((i for i, rx in _RX if name and rx.search(name)), icon) if icon == "iphone" else icon
    if name:
        for icon, rx in _RX:
            if rx.search(name):
                return icon
    for icon, _t, _p, svcs, *_ in RULES:
        if svcs & services:
            return icon
    for icon, _t, _p, _s, comps, _x in RULES:
        if comps & companies:
            return icon
    return "brand" if known_brand else "bt"
