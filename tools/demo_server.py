"""Run the demo household locally for screenshots and GUI checks: python tools/demo_server.py [port]."""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "tests"))
os.environ["BIFROST_DEV"] = "1"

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
