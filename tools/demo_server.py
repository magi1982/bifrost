"""Run the demo household locally for screenshots and GUI checks: python tools/demo_server.py [port]."""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "tests"))
os.environ["BIFROST_DEV"] = "1"
os.environ.setdefault("BIFROST_DEMO_LANG", "de")  # 0.50: German room names in the German demo; BIFROST_DEMO_LANG=en for English

import threading  # noqa: E402
import time  # noqa: E402
from datetime import UTC, datetime, timedelta  # noqa: E402

from demo import build, demo_adverts, demo_bluetooth  # noqa: E402

from bifrost_app.web import serve  # noqa: E402

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8780
    svc = build(os.path.join(tempfile.mkdtemp(), "demo.db"))
    demo_bluetooth(svc)
    if os.environ.get("BIFROST_DEMO_BRIDGE") == "missing":
        svc.bridge_check()
    if os.environ.get("BIFROST_DEMO_BRIDGE") == "lost":  # 0.27.4: the status banner of a lost bridge link
        svc.link.update(state="disconnected", error="WebSocket upgrade refused", retry_in=20)
    svc.evaluate()
    svc.learn_job(datetime.now(UTC))
    # 0.39: example days for the "hit rate per day" chart (demo only, made-up values)
    _now = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    _pcts = [88, 91, 86, 93, 95, 90, 94, 96, 92, 97, 95, 98, 96, 97]
    svc.brain.store.put_obj(
        "model",
        "score_days",
        {
            "days": [
                {"from": (_now - timedelta(days=len(_pcts) - i)).isoformat(), "to": (_now - timedelta(days=len(_pcts) - i - 1)).isoformat(), "minutes": {}, "right_pct": p} for i, p in enumerate(_pcts)
            ]
        },
    )

    # 0.50: example week for the gateway strips and the traffic chart (demo only, made-up values)
    _t = time.time()
    for _src, _pct in zip(sorted(svc.ble.tracker.sources), ([100, 99, 100, 97, 100, 100, 99], [100, 92, 64, 100, 99, 100, 100], [98, 100, 100, 100, 81, 100, 100]), strict=False):
        for _i, _p in enumerate(_pct):
            _day = datetime.fromtimestamp(_t - (6 - _i) * 86400, UTC).strftime("%Y-%m-%d")
            svc.ble.health.days.setdefault(_src, {})[_day] = {"up": 86400.0, "seen": 864.0 * _p, "gaps": 0 if _p >= 99 else 3, "long": 0 if _p >= 99 else 2400}
    _h0 = int(_t - _t % 3600) - 168 * 3600
    svc.thist.hours = [[_h0 + _i * 3600, 900 + 600 * ((_i % 24) in range(7, 23)) + (5200 if _i == 160 else 0), 300 + 200 * ((_i % 24) in range(7, 23))] for _i in range(168)]
    _gw = sorted(svc.ble.tracker.sources)
    if len(_gw) >= 2:
        svc.ble.health.pairs[f"{_gw[0]}|{_gw[1]}"] = {"n": 40, "close": 38, "last": round(_t)}
    svc.thist.chatty = [{"entity_id": "sensor.example_power", "per_min": 14.0, "usual": 1.2, "at": round(_t)}]

    # 0.51: an example day for "Last 24 hours" – states, phones and doors (demo only, made-up times in minutes ago)
    _n = datetime.now(UTC)
    for _ago, _state in ((1500, "home"), (930, "asleep"), (475, "home"), (410, "leaving"), (395, "away"), (170, "home")):
        svc.store.add_decision(_n - timedelta(minutes=_ago), _state, 90, [])
    for _ago, _eid, _kind in (
        (1260, "device_tracker.phone_b", "home"),
        (1175, "device_tracker.phone_a", "home"),
        (440, "device_tracker.phone_a", "away"),
        (409, "device_tracker.phone_b", "away"),
        (170, "device_tracker.phone_b", "home"),
        (88, "device_tracker.phone_b", "away"),
        (45, "device_tracker.phone_b", "home"),
    ):
        svc.store.add_event(_n - timedelta(minutes=_ago), _eid, _eid, "presence", "", _kind, _kind)
    for _ago, _mark in (
        (1262, "entry:binary_sensor.front_door"),
        (1225, "entry:binary_sensor.garage_door"),
        (1177, "entry:binary_sensor.front_door"),
        (441, "exit:binary_sensor.front_door"),
        (425, "exit:binary_sensor.front_door"),
        (411, "exit:binary_sensor.garage_door"),
        (171, "entry:binary_sensor.front_door"),
        (130, "entry:binary_sensor.front_door"),
        (89, "exit:binary_sensor.garage_door"),
        (46, "entry:binary_sensor.garage_door"),
    ):
        svc.store.add_event(_n - timedelta(minutes=_ago), "bifrost.block", "block", "block", "", _mark)

    def feed():
        n = 0
        while True:
            time.sleep(4)
            svc.ble.tracker.ingest(demo_adverts())
            n += 1
            if n % 4 == 0:
                svc.evaluate()

    threading.Thread(target=feed, daemon=True).start()
    serve(svc, port=port).serve_forever()
