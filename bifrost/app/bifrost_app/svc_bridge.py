"""0.27.4: one link to the Bifrost Bridge for Bluetooth, the dashboard card and Bifrost's own entities.

Before 0.27.4 three loops checked the bridge on their own and waited 5 min after one failed check, so after an HA
restart maps and Bluetooth stayed dark for a long time. Now one loop checks at the start of the app, reconnects with
5, 10, 20, 40, 60 s (never longer, never gives up) and, after each connect, sends everything again.
"""

from __future__ import annotations

import logging
import threading
import time
from datetime import UTC, datetime

from . import bridge as _bridge

LOG = logging.getLogger(__name__.rsplit(".", 1)[0] + ".service")
BACKOFF_S = (5, 10, 20, 40, 60)
SILENCE_S = 120  # no message from the bridge for this long while gateways exist → reconnect
HEARTBEAT_S = 60  # without Bluetooth: ask the bridge for its version this often
REMIND_S = 600  # while the bridge stays away: one log line every 10 min


def backoff(attempt: int) -> int:
    return BACKOFF_S[min(max(attempt, 0), len(BACKOFF_S) - 1)]


class LinkMixin:
    """Mixed into BifrostService; uses client, ble, out, options, _stop, _bridge_kick."""

    def _link_init(self) -> None:
        self.link = {"state": "connecting", "since": None, "error": None, "retry_in": None, "reconnects": 0, "version": None, "gen": 0}
        self._link_logged = (None, 0.0)

    def link_view(self) -> dict:
        return {k: v for k, v in self.link.items() if k != "gen"}

    def _link_up(self, st: dict) -> None:
        self.link.update(state="connected", since=datetime.now(UTC).isoformat(timespec="seconds"), error=None, retry_in=None, version=st.get("version"))
        self.link["gen"] += 1
        self._link_logged = (None, 0.0)
        LOG.info("Bifrost Bridge connected (version %s, %s gateways)", st.get("version") or "?", st.get("scanners") if st.get("scanners") is not None else "?")
        ready = bool(st.get("entities"))
        self.bridge_entities_ok = ready
        if self.options.get("publish_entities", True):
            self.out.set_bridge(ready)
            if ready:
                self.out.resync()

    def _link_down(self, reason: str, wait: int) -> None:
        was = self.link["state"]
        self.link.update(state="disconnected", error=reason[:200], retry_in=wait)
        if was == "connected":
            self.link["reconnects"] += 1
        self.out.set_bridge(False)
        last, at = self._link_logged
        mono = time.monotonic()
        if was == "connected" or last != reason:
            LOG.warning("Bifrost Bridge %s: %s – reconnect in %d s", "lost" if was == "connected" else "not connected", reason, wait)
            self._link_logged = (reason, mono)
        elif mono - at >= REMIND_S:
            LOG.info("Bifrost Bridge still not connected: %s – next try in %d s", reason, wait)
            self._link_logged = (reason, mono)

    def _link_wait(self, seconds: float) -> None:
        """Wait, but wake at once for "Check again" or the stop."""
        self._bridge_kick.clear()
        end = time.monotonic() + seconds
        while not self._stop.is_set() and time.monotonic() < end:
            if self._bridge_kick.wait(min(1.0, max(0.0, end - time.monotonic()))):
                return

    def _ble_wanted(self) -> bool:
        return bool(self.options.get("bluetooth", True)) and bool(self.ble.settings.get("on", True)) and hasattr(self.client, "stream_bridge")

    def _link_loop(self) -> None:
        attempt = 0
        while not self._stop.is_set():
            st = self.bridge_check()
            if st["state"] != _bridge.OK:
                wait = backoff(attempt)
                attempt += 1
                self._link_down(st.get("error") or st["state"], wait)
                self._link_wait(wait)
                continue
            self._link_up(st)

            def connected(*a, **kw):  # noqa: ANN002, ANN003, ANN202
                nonlocal attempt
                attempt = 0  # a working connection resets the wait
                return self._ble_connected(*a, **kw)

            try:
                if self._ble_wanted():
                    silence = SILENCE_S if st.get("scanners") else None
                    self.client.stream_bridge(self.ble.tracker.apply_bridge, self._stop, on_connected=connected, silence_s=silence)
                else:
                    attempt = 0
                    self._link_heartbeat()
                continue  # stopped, or Bluetooth was switched on: check and connect again at once
            except Exception as err:  # noqa: BLE001 – reconnect on any problem
                reason = str(err)[:200] or type(err).__name__
                self.ble.status.update(connected=False, error=reason, reconnects=self.ble.status.get("reconnects", 0) + 1)
            wait = backoff(attempt)
            attempt += 1
            self._link_down(reason, wait)
            self._link_wait(wait)
        self.ble.status["connected"] = False

    def _link_heartbeat(self) -> None:
        """Without Bluetooth nothing streams: ask for the version every minute; return when Bluetooth is wanted again."""
        while not self._stop.is_set():
            self._link_wait(HEARTBEAT_S)
            if self._stop.is_set() or self._ble_wanted():
                return
            st = self.bridge_check()
            if st["state"] != _bridge.OK:
                raise ConnectionError(st.get("error") or st["state"])

    def start_link(self) -> None:
        if hasattr(self.client, "bridge_info"):
            threading.Thread(target=self._link_loop, name="bifrost-bridge", daemon=True).start()
