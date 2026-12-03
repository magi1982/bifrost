"""Demo household: a fully wired BifrostService with 4 weeks of synthetic data (example names only).

Used by integration tests and by tools/demo_server.py for screenshots and GUI checks.
"""

from __future__ import annotations

import os
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[1] / "bifrost" / "app"))

from sim import META, household  # noqa: E402

from bifrost_app.service import BifrostService  # noqa: E402
from bifrost_app.store import Store  # noqa: E402

PLATFORM = {"device_tracker.phone_a": "mobile_app", "device_tracker.phone_b": "unifi"}
FLOOR_OF = {
    "Outside": "outside",
    "Driveway": "outside",
    "Entrance": "ground",
    "Garage": "ground",
    "Hallway": "ground",
    "Cloakroom": "ground",
    "Living": "ground",
    "Kitchen": "ground",
    "Upstairs": "upper",
    "Bathroom": "upper",
    "Attic": "upper",
}
EXTRA = [
    ("light.kitchen", "Kitchen light", "off", {}),
    ("light.garden", "Garden light", "off", {}),
    # 0.28: lamps and an LED strip for the map (one on with a colour, one group that never counts as a lamp)
    ("light.living_ceiling", "Living ceiling", "on", {"brightness": 204, "rgb_color": [255, 191, 102]}),
    ("light.sofa_strip", "Sofa LED strip", "on", {"brightness": 150, "rgb_color": [255, 61, 184]}),
    ("light.living_all", "Living all lights", "on", {"entity_id": ["light.living_ceiling", "light.sofa_strip"]}),
    ("sensor.bath_humidity", "Bathroom humidity", "55", {"device_class": "humidity", "unit_of_measurement": "%"}),
    ("vacuum.robot", "Robot vacuum", "docked", {}),
    ("sensor.front_door_last_user", "Front door last user", "", {}),
    ("binary_sensor.living_window_garden", "Living window garden", "off", {"device_class": "window"}),
    ("sensor.hot_water_out", "Hot water outlet", "42", {"device_class": "temperature", "unit_of_measurement": "°C"}),  # 0.32
    ("sensor.hot_water_return", "Hot water return", "35", {"device_class": "temperature", "unit_of_measurement": "°C"}),
    # 0.35: media, a thermostat, a plug and a lamp without an HA area – placeable on the map
    ("media_player.living_tv", "Living TV", "playing", {"device_class": "tv"}),
    ("media_player.kitchen_echo", "Kitchen Echo", "idle", {}),
    ("climate.living_thermostat", "Living thermostat", "heat", {}),
    ("switch.garden_plug", "Garden plug", "off", {"device_class": "outlet"}),
    ("light.reading_lamp", "Reading lamp", "off", {}),
]
# 0.50: room and floor names in the language of the demo. BIFROST_DEMO_LANG=de|en (tools/demo_server.py sets "de");
# unset (tests): English names and a German UI, as before. The area ids stay English.
DEMO_LANG = os.environ.get("BIFROST_DEMO_LANG", "")
NAMES_DE = {
    "Outside": "Aussen",
    "Driveway": "Einfahrt",
    "Entrance": "Eingang",
    "Garage": "Garage",
    "Hallway": "Flur",
    "Cloakroom": "Garderobe",
    "Living": "Wohnzimmer",
    "Kitchen": "Küche",
    "Upstairs": "Galerie",
    "Bathroom": "Bad",
    "Attic": "Estrich",
    "Office": "Büro",
    "Outside area": "Garten",
    "Ground floor": "Erdgeschoss",
    "Upper floor": "Obergeschoss",
}


DISPLAY_CONN = [["mac", "aa:bb:cc:00:00:50"], ["bluetooth", "aa:bb:cc:00:00:51"]]  # 0.51: a display with Bluetooth, no scanner


def tr(name: str | None) -> str | None:
    """A room or floor name in the demo language."""
    return NAMES_DE.get(name, name) if DEMO_LANG == "de" and name else name


EXTRA_AREA = {
    "binary_sensor.living_window_garden": "Living",
    "sensor.front_door_last_user": "Entrance",
    "light.kitchen": "Kitchen",
    "light.garden": "Driveway",
    "light.living_ceiling": "Living",
    "light.sofa_strip": "Living",
    "light.living_all": "Living",
    "sensor.bath_humidity": "Bathroom",
    "vacuum.robot": "Living",
    "sensor.hot_water_out": "Kitchen",
    "sensor.hot_water_return": "Kitchen",
    "media_player.living_tv": "Living",
    "media_player.kitchen_echo": "Kitchen",
    "climate.living_thermostat": "Living",
    "switch.garden_plug": "Driveway",
}


class DemoClient:
    def __init__(self, now: datetime) -> None:
        self.now = now
        self.published: dict = {}
        self.states = [
            {"entity_id": eid, "state": "home" if eid.startswith("device_tracker.") else "off", "last_changed": (now - timedelta(hours=1)).isoformat(),
             "attributes": {"friendly_name": m["name"], "device_class": m.get("device_class")}}
            for eid, m in META.items()
        ]  # fmt: skip
        self.states.append({"entity_id": "calendar.family", "state": "off", "last_changed": now.isoformat(), "attributes": {"friendly_name": "Family calendar"}})
        self.states.append({"entity_id": "input_boolean.night_mode", "state": "off", "last_changed": now.isoformat(), "attributes": {"friendly_name": "Night mode"}})
        for eid, name, st, attrs in EXTRA:
            self.states.append({"entity_id": eid, "state": st, "last_changed": (now - timedelta(hours=2)).isoformat(), "attributes": {"friendly_name": name, **attrs}})
        # 0.26: two iBeacon cars – ours left 20 min ago (HA still says "home"), a neighbour's car seen only far away
        for eid, name, dist, ago in (("example_car", "Example car", 15.2, 20), ("other_car", "Other car", 31.0, 1)):
            t = (now - timedelta(minutes=ago)).isoformat()
            self.states.append(
                {
                    "entity_id": f"device_tracker.{eid}",
                    "state": "home",
                    "last_changed": t,
                    "last_updated": t,
                    "attributes": {"friendly_name": name, "source_type": "bluetooth_le", "source": "Shelly Plus 1 Hall"},
                }
            )
            self.states.append(
                {
                    "entity_id": f"sensor.{eid}_estimated_distance",
                    "state": str(dist),
                    "last_changed": t,
                    "last_updated": t,
                    "attributes": {"friendly_name": f"{name} distance", "device_class": "distance", "unit_of_measurement": "m", "source": "Shelly Plus 1 Hall"},
                }
            )

    def bridge_info(self):
        """0.25: the demo has a connected Bifrost Bridge; BIFROST_DEMO_BRIDGE=missing shows the card without it."""
        if os.environ.get("BIFROST_DEMO_BRIDGE") == "missing":
            from bifrost_app.ha_client import HAError

            raise HAError("unknown_command")
        from bifrost_app import __version__

        return {"version": __version__, "protocol": 1, "ha_version": "2026.11.3", "scanners": 3, "interval": 0.5, "error": None}

    def get_config(self):
        return {"language": DEMO_LANG or "de"}

    def get_states(self):
        return self.states

    def registries(self):
        areas = sorted({m["area"] for m in META.values() if m.get("area")} | set(EXTRA_AREA.values()) | {"Bathroom"})
        ents = [{"entity_id": eid, "platform": PLATFORM.get(eid, "zha"), "area_id": (m.get("area") or "").lower() or None} for eid, m in META.items()]
        ents += [{"entity_id": eid, "platform": "zha", "area_id": (EXTRA_AREA.get(eid) or "").lower() or None} for eid, *_ in EXTRA]
        for eid in ("example_car", "other_car"):
            ents += [
                {"entity_id": f"device_tracker.{eid}", "platform": "ibeacon", "device_id": f"beacon_{eid}"},
                {"entity_id": f"sensor.{eid}_estimated_distance", "platform": "ibeacon", "device_id": f"beacon_{eid}"},
            ]
        return {
            "entities": ents,
            "devices": [
                {"id": "shellyhall01", "name": "Shelly Plus 1 Hall", "manufacturer": "Shelly", "model": "Shelly Plus 1", "area_id": "hall", "connections": [["mac", "aa:bb:cc:00:00:01"]]},
                {"id": "shellyliving02", "name": "Shelly Plus 2PM Living", "manufacturer": "Shelly", "model": "Shelly Plus 2PM", "area_id": "living", "connections": [["mac", "aa:bb:cc:00:00:02"]]},
                {"id": "espproxy03", "name": "BT proxy office", "manufacturer": "Espressif", "model": "ESP32", "area_id": None, "connections": [["mac", "aa:bb:cc:00:00:10"]]},
                {"id": "hueBridge", "name": "Hue Bridge", "manufacturer": "Signify", "model": "BSB002", "area_id": None},
                {"id": "shelly1bath", "name": "Shelly 1 Bath", "manufacturer": "Shelly", "model": "SHSW-1", "area_id": "bathroom", "connections": [["mac", "aa:bb:cc:00:00:30"]]},
                {"id": "plugs01", "name": "Plug S Kitchen", "manufacturer": "Shelly", "model": "Shelly Plus Plug S", "area_id": "kitchen", "connections": [["mac", "aa:bb:cc:00:00:40"]]},
                # 0.51: a display with Bluetooth that HA does not list as a scanner – a Bluetooth device, not a gateway
                {"id": "displaykitchen", "name": "Display Küche", "manufacturer": "Ulanzi", "model": "TC001", "area_id": "kitchen", "connections": DISPLAY_CONN},
            ],
            "areas": [{"area_id": a.lower(), "name": tr(a), "floor_id": FLOOR_OF.get(a)} for a in areas],
            "floors": [
                {"floor_id": "outside", "name": tr("Outside area") if DEMO_LANG == "de" else "Outside", "level": -1},
                {"floor_id": "ground", "name": tr("Ground floor"), "level": 0},
                {"floor_id": "upper", "name": tr("Upper floor"), "level": 1},
            ],
        }

    def get_calendar(self, eid, start, end):
        out = []
        d = self.now - timedelta(days=27)
        while d < self.now:
            if d.weekday() in (0, 2, 4):
                out.append({"summary": "Arbeiten Person B", "start": {"dateTime": d.replace(hour=8).isoformat()}, "end": {"dateTime": d.replace(hour=12).isoformat()}})
            if d.weekday() == 1:
                out.append({"summary": "Tennis Kind A", "start": {"dateTime": d.replace(hour=17).isoformat()}, "end": {"dateTime": d.replace(hour=18).isoformat()}})
            d += timedelta(days=1)
        return out

    def set_state(self, eid, state, attrs):
        self.published[eid] = (state, attrs)

    def delete_state(self, eid):
        self.published.pop(eid, None)
        self.deleted = getattr(self, "deleted", []) + [eid]

    def notify_services(self):
        return ["mobile_app_example_phone", "persistent_notification"]

    def notify(self, service, title, message):
        self.published[f"notify.{service}"] = (title, message)

    def get_history(self, eid, start, end):
        """A plausible day of example history: numbers drift, switches go on and off."""
        import math

        cur = next((x for x in self.states if x["entity_id"] == eid), {})
        out = []
        for i in range(0, 24 * 60, 20):
            t = self.now - timedelta(minutes=24 * 60 - i)
            try:
                v = float(cur.get("state"))
                st = f"{v + 6 * math.sin(i / 90):.1f}"
            except (TypeError, ValueError):
                st = "on" if (i // 20) % 9 in (2, 3) else "home" if eid.startswith("device_tracker.") else "off"
            out.append({"state": st, "last_changed": t.isoformat()})
        return out


def build(path: str) -> BifrostService:
    now = datetime.now(UTC)
    # 0.50: 15 simulated days cover about 4 weeks and end before "now" – no history in the future
    sim = household(15, start=(now - timedelta(days=30)).replace(hour=6, minute=0, second=0, microsecond=0))
    cut = (now - timedelta(seconds=60)).isoformat()
    sim.events = [e for e in sim.events if e["ts"] <= cut]
    sim.decisions = [d for d in sim.decisions if d["ts"] <= cut]
    client = DemoClient(now)
    store = Store(path)
    svc = BifrostService(client, store, {"shadow_mode": True, "publish_entities": True, "suspicious_entry_level": 2})
    svc.scan()
    for eid, e in svc.snap.entities.items():
        if eid in META or eid == "calendar.family" or eid in EXTRA_AREA:
            e.status = "included"
        if eid == "sensor.bath_humidity":
            e.category, e.role = "climate", "Evidence"
        if eid == "vacuum.robot":
            e.category, e.role = "vehicles", "Noise"
    svc.scan_meta = None
    svc.brain.set_meta({eid: {**META[eid], "area": tr(META[eid].get("area")), "integration": PLATFORM.get(eid, "zha")} for eid in META})
    for ev in sim.events:
        store.add_event(datetime.fromisoformat(ev["ts"]), ev["entity_id"], META[ev["entity_id"]]["name"], ev["category"], "Evidence", ev["state"], kind=ev["kind"])
    for d in sim.decisions:
        store.add_decision(datetime.fromisoformat(d["ts"]), d["state"], d["confidence"], ["demo"])
    store.set_value("first_edge", sim.events[0]["ts"])
    store.set_value("first_decision", sim.decisions[0]["ts"])
    svc.brain.people.save({"name": "Person A", "trackers": ["device_tracker.phone_a"], "calendars": ["calendar.family"], "irk": "0123456789abcdef0123456789abcdef"})
    svc.brain.people.save({"name": "Person B", "trackers": ["device_tracker.phone_b"], "calendars": ["calendar.family"], "nfc_user": "Person B"})
    svc.brain.people.save({"name": "Kind A", "may_be_alone": False})
    svc.brain.people.save({"name": "Cleaner", "kind": "visitor", "nfc_user": "Cleaner"})
    pa = next(p for p in svc.brain.people.all() if p.name == "Person A")
    svc.brain.people.set_owner("input_boolean.night_mode", pa.id, hint=True)  # 0.26: a signal that only shows "home"
    svc.learn_job(now)
    svc.evaluate()
    # one suspicious entry at night for the inbox and deviations
    t = now - timedelta(minutes=5)
    svc.brain.detector.model = svc.brain.detector.model or {}
    for eid, sec in (("binary_sensor.motion_outside_front", 0), ("binary_sensor.front_door", 9), ("binary_sensor.motion_hallway", 12)):
        svc.brain.on_edge({"ts": t + timedelta(seconds=sec), "entity_id": eid, "kind": "on", "state": "on"})
    svc.brain.last_extra["state_before"] = "away"
    svc.evaluate()
    svc.brain.inbox.add_exception("binary_sensor.motion_dead", "Animals")
    svc.brain.inbox.deviation("expected_missing", "school_morning", {"goal": "departure", "window": {"from": "07:00", "to": "07:50"}}, now - timedelta(days=1))
    svc.brain.correct("away", "home", now - timedelta(days=3))
    # a few live changes: someone came home through the garage, a timer switched the garden light, a shower
    svc._seed_edges()
    live = [
        ("light.garden", "on", 600, "automation"),
        ("sensor.bath_humidity", "56", 300, "device"),
        ("sensor.bath_humidity", "67", 240, "device"),
        ("vacuum.robot", "cleaning", 200, "device"),
        ("binary_sensor.motion_outside_garage", "on", 40, "device"),
        ("binary_sensor.garage_door", "on", 25, "device"),
        ("binary_sensor.motion_cloakroom", "on", 20, "device"),
        ("light.kitchen", "on", 14, "device"),
        ("binary_sensor.motion_hallway", "on", 9, "device"),
    ]
    svc.update_entity("sensor.front_door_last_user", "included", "access", None)
    live += [
        ("sensor.front_door_last_user", "Person B", 3000, "device"),
        ("sensor.front_door_last_user", "", 2990, "device"),
        ("sensor.front_door_last_user", "Family code", 1500, "device"),
        ("sensor.front_door_last_user", "", 1490, "device"),
        ("sensor.front_door_last_user", "Code 7", 700, "device"),
    ]
    live.sort(key=lambda x: -x[2])
    for eid, st, ago, origin in live:
        svc.on_state_changed(eid, st, now - timedelta(seconds=ago), origin=origin)
    return svc


# --- Bluetooth demo (0.11c): gateways, a family phone with IRK, house devices and a passer-by ---------------
BLE_SOURCES = {"hall": "AA:BB:CC:00:00:03", "living": "AA:BB:CC:00:00:04", "office": "AA:BB:CC:00:00:10"}
IRK_ADDR = "5A:11:22:33:44:55"


def demo_adverts():
    s = BLE_SOURCES
    rows = [
        (IRK_ADDR, "", {"76": "1005031c"}, [], {"hall": -58, "living": -74, "office": -81}),
        ("C4:7D:CC:10:20:30", "[TV] Samsung 7 Series", {"117": "4204"}, [], {"living": -55, "hall": -80, "office": -86}),
        ("E2:5C:00:11:22:33", "ATC_Keller", {}, ["0000fcd2-0000-1000-8000-00805f9b34fb"], {"office": -66, "hall": -84}),
        ("6B:01:02:03:04:05", "", {"76": "07190220"}, [], {"hall": -70, "living": -72}),
        ("71:9E:00:00:00:01", "", {"76": "1006"}, [], {"hall": -90}),
        ("72:9E:00:00:00:02", "", {"76": "1006"}, [], {"living": -77, "hall": -85}),
        ("73:9E:00:00:00:03", "", {"76": "1006"}, [], {"office": -69}),
    ]
    out = []
    for addr, name, md, su, rssi in rows:
        for src, r in rssi.items():
            out.append({"address": addr, "name": name, "manufacturer_data": md, "service_uuids": su, "source": s[src], "rssi": r})
    return out


def demo_bluetooth(svc):
    """Place three gateways and a zone on the ground floor, give phone A an IRK address, feed adverts."""
    for st in svc.client.states:
        if st["entity_id"] == "device_tracker.phone_a":
            st.setdefault("attributes", {})["current_address"] = IRK_ADDR
    v = svc.live_view()
    floor = next(f for f in v["floors"] if f["name"] == tr("Ground floor"))
    m = v["layouts"][floor["name"]]["map"]
    scs = {c["name"]: c["id"] for c in v["placeable"]["scanners"]}
    m["devices"] = [
        {"id": scs["Shelly Plus 1 Hall"], "kind": "scanner", "x": 2.0, "y": 2.0},
        {"id": scs["Shelly Plus 2PM Living"], "kind": "scanner", "x": 10.0, "y": 2.5},
        {"id": scs["BT proxy office"], "kind": "scanner", "x": 15.0, "y": 9.0},
        {"id": scs["Display Küche"], "kind": "scanner", "x": 6.0, "y": 8.0},  # 0.51: placed before as a gateway – shows as a Bluetooth device
    ]
    m["zones"] = [{"name": "Sofa", "rects": [[1.0, 1.0, 4.0, 3.0]]}]
    hall = next((r for r in m["rooms"] if r["area"] == tr("Hallway")), None)  # 0.32: a motion sensor with its coverage
    if hall:
        q = hall["rects"][0]
        m["devices"].append({"id": "binary_sensor.motion_hallway", "kind": "sensor", "x": round(q[0] + q[2] / 2, 2), "y": round(q[1] + q[3] / 2, 2), "mount": "ceiling", "range": 4.0})
    # 0.51: a stair from the ground floor to the upper floor – Bifrost cuts the stair hole into the upper floor
    up = next((f["name"] for f in v["floors"] if f["name"] == tr("Upper floor")), None)
    if up:
        m["stairs"] = [[1.0, 3.4, 3.6, 1.2]]
        m["stair_info"] = [{"dir": "up", "to": up}]
    svc.set_map({"floor": floor["name"], **m})
    svc.ble.tracker.ingest(demo_adverts())
    svc.ble.tracker.set_source_names({BLE_SOURCES["hall"]: "Shelly Plus 1 Hall", BLE_SOURCES["living"]: "Shelly Plus 2PM Living", BLE_SOURCES["office"]: "BT proxy office"})
    svc.ble.status.update(connected=True, bridge={"state": "ok", "version": "0.25.0", "ha_version": "2026.11.3", "scanners": 3, "need": "0.25.0"})
