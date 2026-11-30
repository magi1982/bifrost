"""Builds the example golden days (example data only). Run: python3 tests/golden/make_examples.py"""

import json
import random
from pathlib import Path

HERE = Path(__file__).parent
ENT = {
    "device_tracker.phone_a": {"name": "Phone A", "platform": "mobile_app", "attrs": {"source_type": "gps"}},
    "device_tracker.phone_b": {"name": "Phone B", "platform": "mobile_app", "attrs": {"source_type": "gps"}},
    "binary_sensor.front_door": {"name": "Front door", "area": "Entrance", "attrs": {"device_class": "door"}},
    "binary_sensor.motion_hall": {"name": "Motion hall", "area": "Hall", "attrs": {"device_class": "motion"}},
    "binary_sensor.motion_living": {"name": "Motion living", "area": "Living", "attrs": {"device_class": "motion"}},
    "binary_sensor.motion_upstairs": {"name": "Motion upstairs", "area": "Upstairs", "attrs": {"device_class": "motion"}},
}
INIT = {
    "device_tracker.phone_a": "home",
    "device_tracker.phone_b": "home",
    "binary_sensor.front_door": "off",
    "binary_sensor.motion_hall": "off",
    "binary_sensor.motion_living": "off",
    "binary_sensor.motion_upstairs": "off",
}


def motion(ch, a, b, every, rnd):
    m = a
    while m < b:
        s = rnd.choice(["binary_sensor.motion_hall", "binary_sensor.motion_living", "binary_sensor.motion_upstairs"])
        ch += [[m, s, "on"], [m + 1, s, "off"]]
        m += every + rnd.randint(0, 3)


def workday():
    rnd = random.Random(1)
    ch = []
    motion(ch, 90, 178, 6, rnd)  # 06:30–07:58 morning
    ch += [[180, "binary_sensor.front_door", "on"], [181, "binary_sensor.front_door", "off"], [183, "device_tracker.phone_a", "not_home"], [184, "device_tracker.phone_b", "not_home"]]
    ch += [[720, "device_tracker.phone_a", "home"], [721, "binary_sensor.front_door", "on"], [722, "binary_sensor.front_door", "off"], [735, "device_tracker.phone_b", "home"]]
    motion(ch, 723, 1048, 9, rnd)  # 17:03–22:28 evening
    ch.sort(key=lambda x: x[0])
    return {
        "name": "Workday: night, morning, everybody out 08:00–17:00, evening, night",
        "start": "2026-11-02T05:00:00+00:00",
        "minutes": 1440,
        "entities": ENT,
        "initial": INIT,
        "changes": ch,
        "truth": [[0, 90, "asleep"], [92, 178, "home"], [200, 718, "away"], [740, 1048, "home"], [1085, 1440, "asleep"]],
        "expect": {"max_wrong_empty_min": 0},
    }


def night():
    rnd = random.Random(2)
    ch = []
    motion(ch, 0, 75, 8, rnd)  # 21:00–22:15
    motion(ch, 600, 660, 7, rnd)  # 07:00–08:00
    ch.sort(key=lambda x: x[0])
    return {
        "name": "Night without a sleep switch: quiet from 22:15 to 07:00, phones home",
        "start": "2026-11-03T21:00:00+00:00",
        "minutes": 660,
        "entities": ENT,
        "initial": INIT,
        "changes": ch,
        "truth": [[0, 75, "home"], [130, 570, "asleep"], [602, 660, "home"]],
        "expect": {"max_wrong_empty_min": 0},
    }


for name, day in (("workday.json", workday()), ("night.json", night())):
    (HERE / name).write_text(json.dumps(day, indent=1) + "\n")
print("ok")
