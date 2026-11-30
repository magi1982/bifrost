"""0.27.4: one link to the Bifrost Bridge – start, HA restart, silent stream, card resend, entity ids, no MQTT."""

import importlib
import sys
import threading
import time
import types
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from bifrost_app import __version__, cardfeed, svc_bridge
from bifrost_app.ha_client import HAClient, HAError
from bifrost_app.outlet import Outlet

ROOT = Path(__file__).resolve().parent.parent
CC = ROOT / "custom_components" / "bifrost_bridge"
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
OK = {"version": __version__, "protocol": 1, "ha_version": "2026.11.3", "scanners": 3, "entities": True}


class LinkClient:
    """bridge_info answers from a list (an exception or a dict); stream_bridge from another list."""

    def __init__(self, infos, streams, stop):
        self.infos, self.streams, self.stop = list(infos), list(streams), stop
        self.sent, self.silence, self.subscribed = [], [], 0

    def bridge_info(self):
        r = self.infos.pop(0) if len(self.infos) > 1 else self.infos[0]
        if isinstance(r, Exception):
            raise r
        return r

    def stream_bridge(self, on_message, stop, on_connected=None, silence_s=None):
        self.silence.append(silence_s)
        what = self.streams.pop(0)
        if isinstance(what, Exception):
            raise what
        self.subscribed += 1
        on_connected()
        on_message({"scanners": [{"source": "GW1", "name": "GW1"}]})
        self.stop.set()

    def bridge_entities(self, payload):
        self.sent.append(payload)
        return {}


def _svc(tmp_path, migrated=True):
    from demo import build

    svc = build(str(tmp_path / "l.db"))
    if migrated:
        svc.store.set_value("bridge_migrated", "2026-11-30T00:00:00+00:00")
        svc.out.owned = True
    waits = []
    svc._link_wait = waits.append  # no real waiting in tests
    return svc, waits


def test_app_start_with_bridge_connects_at_once_and_sends_all_entities(tmp_path):
    svc, waits = _svc(tmp_path)
    svc.out.set_state("sensor.bifrost_home_status", "home", {"friendly_name": "Bifrost home status"})
    svc.client = svc.out.client = LinkClient([OK], [None], svc._stop)
    svc._link_loop()
    assert waits == [] and svc.client.subscribed == 1  # checked at the start, no 5 min wait
    assert svc.link["state"] == "connected" and svc.link["gen"] == 1 and svc.link["version"] == __version__
    assert svc.client.silence == [svc_bridge.SILENCE_S]  # gateways exist → a silent stream is noticed
    rows = [r for p in svc.client.sent for r in p.get("entities", [])]
    assert any(r["entity_id"] == "sensor.bifrost_home_status" for r in rows)  # full sync after the connect
    assert svc.out.mode == "bridge" and svc.out.mqtt is None
    assert svc.status_view()["bridge_link"]["state"] == "connected"


def test_app_start_without_bridge_shows_the_banner_and_keeps_trying(tmp_path):
    svc, waits = _svc(tmp_path, migrated=False)
    svc.out.owned = False
    stop = svc._stop

    def wait(s):
        waits.append(s)
        if len(waits) >= 7:
            stop.set()

    svc._link_wait = wait
    svc.client = LinkClient([HAError("unknown_command")], [], stop)
    svc._link_loop()
    assert waits == [5, 10, 20, 40, 60, 60, 60]  # never longer than 60 s, never gives up
    v = svc.status_view()["bridge_link"]
    assert v["state"] == "disconnected" and v["retry_in"] == 60 and v["error"] == "missing"
    assert svc.out.mode != "bridge"  # never had the bridge: the old way stays until it comes


def test_ha_restart_reconnects_by_itself(tmp_path):
    svc, waits = _svc(tmp_path)
    infos = [OK, HAError("WebSocket upgrade refused"), HAError("WebSocket upgrade refused"), HAError("not_loaded"), OK]
    streams = [HAError("WebSocket closed by server"), None]
    svc.client = LinkClient(infos, streams, svc._stop)
    svc._link_loop()
    assert waits == [5, 10, 20, 40]  # HA starts: 5 … 40 s, then connected again
    assert svc.link["state"] == "connected" and svc.link["gen"] == 2 and svc.link["reconnects"] == 1
    assert svc.client.subscribed == 1


def test_a_working_connection_resets_the_wait(tmp_path):
    svc, waits = _svc(tmp_path)

    class Client(LinkClient):
        def stream_bridge(self, on_message, stop, on_connected=None, silence_s=None):
            on_connected()
            if len(waits) >= 2:
                stop.set()
                return
            raise HAError("WebSocket closed by server")

    svc.client = Client([OK], [], svc._stop)
    svc._link_loop()
    assert waits == [5, 5]


def test_a_silent_stream_raises_so_the_link_reconnects(monkeypatch):
    stop = threading.Event()
    clock = iter(range(0, 10000, 40))
    monkeypatch.setattr("bifrost_app.ha_client.time.monotonic", lambda: next(clock))
    msgs = [{"id": 1, "type": "result", "success": True}]
    sent = []

    class WS:
        sock = types.SimpleNamespace(settimeout=lambda s: None)

        def send_json(self, o):
            sent.append(o)

        def recv_json(self):
            if msgs:
                return msgs.pop(0)
            raise TimeoutError

        def close(self):
            pass

    c = HAClient("http://localhost:8123", "x")
    c._ws_open = lambda: WS()
    with pytest.raises(HAError, match="no data from the bridge"):
        c.stream_bridge(lambda m: None, stop, on_connected=lambda: None, silence_s=120)
    assert any(o.get("type") == "ping" for o in sent)  # pings first, then it gives up on the silent stream


def test_card_sends_map_and_live_again_after_a_reconnect(tmp_path, monkeypatch):
    svc, _ = _svc(tmp_path)
    monkeypatch.setattr(cardfeed, "LIVE_EVERY_S", 0.02)
    got = []

    class C:
        def card_publish(self, payload):
            got.append(set(payload))

        def card_close(self):
            pass

    svc.client = C()
    svc.link.update(state="connected", version=__version__, gen=1)
    t = threading.Thread(target=svc._card_loop, daemon=True)
    t.start()
    for _ in range(200):
        if got:
            break
        time.sleep(0.01)
    first = len([g for g in got if "map" in g])
    svc.link.update(state="disconnected")
    time.sleep(0.05)
    svc.link.update(state="connected", gen=2)
    for _ in range(200):
        if len([g for g in got if "map" in g]) > first:
            break
        time.sleep(0.01)
    svc._stop.set()
    t.join(2)
    assert first == 1 and len([g for g in got if "map" in g]) == 2
    assert {"map", "live"} <= got[-1] or "map" in got[-1]


# --- entities: bridge ↔ MQTT keeps the entity ids, no MQTT after the switch ------------------------------
class _Client:
    def __init__(self):
        self.sent, self.rest, self.fail = [], [], False

    def bridge_entities(self, payload):
        if self.fail:
            raise OSError("gone")
        self.sent.append(payload)
        return {}

    def set_state(self, eid, state, attrs):
        self.rest.append((eid, state))

    def delete_state(self, eid):
        pass


class _Store:
    def __init__(self):
        self.v = {}

    def get_value(self, k):
        return self.v.get(k)

    def set_value(self, k, v):
        self.v[k] = v


class _Mqtt:
    def __init__(self):
        self.connected, self.pub, self.stopped = True, [], False
        self.on_connect = self.on_message = None

    def publish(self, topic, payload, retain=False, qos=0):
        self.pub.append((topic, payload))
        return True

    def subscribe(self, topic):
        pass

    def stop(self, final=None):
        self.stopped, self.connected = True, False


def test_switch_to_the_bridge_keeps_entity_ids_and_never_goes_back_to_mqtt():
    c, store, m = _Client(), _Store(), _Mqtt()
    out = Outlet(c, store)
    out.attach_mqtt(m, "core-mosquitto:1883")
    out.set_state("binary_sensor.bifrost_house_empty", "on", {"friendly_name": "Bifrost house empty"})
    out.set_state("sensor.bifrost_home_status", "away", {"friendly_name": "Bifrost home status"})
    assert out.mode == "mqtt" and m.pub
    out.set_bridge(True)  # first time: the MQTT entities are removed, MQTT is stopped
    assert m.stopped and out.mqtt is None and out.owned and store.get_value("bridge_migrated")
    assert any(t.startswith("homeassistant/") and p == b"" for t, p in m.pub)
    out._bridge_since = datetime.now(UTC) - timedelta(seconds=10)
    assert out.resync()
    rows = {r["entity_id"]: r for p in c.sent for r in p["entities"]}
    assert set(rows) == {"binary_sensor.bifrost_house_empty", "sensor.bifrost_home_status"}
    assert rows["binary_sensor.bifrost_house_empty"]["uid"] == "bifrost_house_empty"
    assert rows["binary_sensor.bifrost_house_empty"]["state"] == "off"  # a cached "on" is never replayed
    # the bridge goes away: no MQTT, no REST – the value waits
    c.fail, n = True, len(m.pub)
    out.set_state("sensor.bifrost_home_status", "home", {"friendly_name": "Bifrost home status"})
    assert out.bridge_ready is False and out._dirty and not c.rest and len(m.pub) == n and out.mode == "bridge"
    out.fail_safe("test")
    assert not c.rest
    # back: same entity ids, the missed value arrives
    c.fail, c.sent = False, []
    out.set_bridge(True)
    out.tick()
    rows = {r["entity_id"]: r for p in c.sent for r in p["entities"]}
    assert rows["sensor.bifrost_home_status"]["state"] == "home" and rows["sensor.bifrost_home_status"]["uid"] == "bifrost_home_status"
    assert not out._dirty


def test_owned_entities_never_start_mqtt(tmp_path):
    svc, _ = _svc(tmp_path)

    class C:
        def mqtt_service(self):
            raise AssertionError("MQTT must not be asked for")

    svc.client = C()
    svc.start_outlet()
    assert svc.out.mqtt is None and svc.out.mode == "bridge"


# --- the bridge itself --------------------------------------------------------------------------------
def test_bridge_ends_subscriptions_on_unload_and_owns_the_connected_entity():
    init = (CC / "__init__.py").read_text(encoding="utf-8")
    assert 'error_message(msg["id"], "unloaded"' in init and "for end in list(bridge.unsubs)" in init
    assert "_app_link(hass, 1)" in init and "_app_link(hass, -1)" in init
    _pkg = types.ModuleType("bbridge")
    _pkg.__path__ = [str(CC)]
    sys.modules.setdefault("bbridge", _pkg)
    ents = importlib.import_module("bbridge.ents")
    row = ents.row({"uid": "bridge_connected", "entity_id": "binary_sensor.bifrost_bridge_connected", "state": "on", "device_class": "connectivity", "name": "Bifrost Bridge connected"})
    assert row["domain"] == "binary_sensor" and row["device_class"] == "connectivity" and row["expire"] is None


def test_status_banner_texts_in_both_languages():
    assert "function linkBanner" in HTML and "linkBanner(st.bridge_link)||bridgeBanner(st.bridge)" in HTML
    for k in ("br_link_down", "br_link_retry"):
        assert HTML.count(k + ":") == 2
