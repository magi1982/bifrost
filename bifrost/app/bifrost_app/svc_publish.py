"""Entities Bifrost writes to Home Assistant (split out of service.py, 0.26)."""

from __future__ import annotations

import logging
import re
import statistics
from datetime import datetime, timedelta

from . import alarm as _alarm
from .balance import signal as _signal
from .engine import ARRIVING, AWAY, HOME, UNKNOWN, Decision, Signal, parse_time
from .ha_client import HAError
from .svc_const import STATE_LABEL

LOG = logging.getLogger(__name__.rsplit(".", 1)[0] + ".service")


class PublishMixin:
    """Mixed into BifrostService; uses its attributes."""

    def publish(self, d: Decision) -> None:
        """Expose Bifrost's result as Home Assistant entities."""
        common = {"attribution": "Bifrost (shadow mode)" if self.options.get("shadow_mode", True) else "Bifrost"}
        try:
            self.out.set_state(
                "sensor.bifrost_home_status",
                "unclear" if d.state == UNKNOWN else d.state,  # 0.32.1: HA reads "unknown" as "no value"
                {
                    **common,
                    "friendly_name": "Bifrost home status",
                    "icon": "mdi:home-account",
                    "label": STATE_LABEL.get(d.state, d.state),
                    "confidence": d.confidence,
                    "reasons": [self.tr(r) for r in d.reasons],
                    "people_home": sorted({r["name"] for r in ((self.extra or {}).get("ledger") or {}).get("people", []) if r.get("state") == HOME}) or d.people_home,
                    "data_health": d.data_health,
                    # 0.27.1: who usually comes home in the next minutes (information only, never "empty")
                    "arriving_soon": [f"{a['name']} ~{a['typical']}" for a in ((self.extra or {}).get("arriving_soon") or [])],
                },
            )
            self.out.set_state(
                "binary_sensor.bifrost_house_empty",
                "on" if d.house_empty else "off",
                {
                    **common,
                    "friendly_name": "Bifrost house empty",
                    "device_class": "occupancy",
                    "icon": "mdi:home-export-outline",
                },
            )
            self.out.set_state(
                "sensor.bifrost_confidence",
                str(d.confidence),
                {
                    **common,
                    "friendly_name": "Bifrost confidence",
                    "unit_of_measurement": "%",
                    "state_class": "measurement",
                    "icon": "mdi:gauge",
                },
            )
            self.out.set_state(
                "sensor.bifrost_reason",
                self.tr(d.reasons[0] if d.reasons else "")[:250],
                {
                    **common,
                    "friendly_name": "Bifrost reason",
                    "all_reasons": [self.tr(r) for r in d.reasons],  # 0.26.2: one language, as the state
                    "icon": "mdi:comment-text-outline",
                },
            )
            self.out.set_state(
                "sensor.bifrost_data_health",
                str(d.data_health),
                {
                    **common,
                    "friendly_name": "Bifrost data health",
                    "unit_of_measurement": "%",
                    "state_class": "measurement",
                    "icon": "mdi:heart-pulse",
                },
            )
        except HAError as err:
            LOG.warning("Publishing entities failed: %s", err)

    def expected_return(self, now: datetime) -> datetime | None:
        """Typical return time on this weekday, learned from the last 8 weeks of decisions."""
        hist = self.store.decisions_since(now - timedelta(days=56))
        times: list[int] = []
        prev = None
        for h in hist:
            if prev == AWAY and h["state"] in (HOME, ARRIVING):
                t = parse_time(h["ts"], now)
                if t.weekday() == now.weekday():
                    times.append(t.hour * 60 + t.minute)
            prev = h["state"]
        later = [m for m in times if m > now.hour * 60 + now.minute]
        if len(times) < 2 or not later:
            return None
        m = int(statistics.median(later))
        return now.replace(hour=m // 60, minute=m % 60, second=0, microsecond=0)

    def publish_extra(self, d: Decision, signals: list[Signal], now: datetime) -> None:
        """v0.2 entities: expected return, anomaly, guest mode, one sensor per person."""
        common = {"attribution": "Bifrost"}
        try:
            ret = self.expected_return(now) if d.state == AWAY else None
            self.out.set_state(
                "sensor.bifrost_expected_return",
                ret.isoformat() if ret else "None",  # 0.26.2: HA reads "None" as no value; "unknown" is an invalid timestamp
                {
                    **common,
                    "friendly_name": "Bifrost expected return",
                    "device_class": "timestamp",
                    "icon": "mdi:home-clock",
                },
            )
            self.out.set_state(
                "binary_sensor.bifrost_anomaly",
                "on" if d.anomaly else "off",
                {
                    **common,
                    "friendly_name": "Bifrost anomaly",
                    "icon": "mdi:alert-decagram",
                    "description": "Activity while every tracked phone is away – a guest, a person without phone, or something unusual",
                },
            )
            self.out.set_state(
                "binary_sensor.bifrost_guest_mode",
                "on" if self.settings.guest_mode else "off",
                {
                    **common,
                    "friendly_name": "Bifrost guest mode",
                    "icon": "mdi:account-multiple",
                },
            )
            ex = self.extra or {}
            sus = ex.get("suspicion")
            self.out.set_state(
                "binary_sensor.bifrost_suspicious_entry",
                "on" if int(self.options.get("suspicious_entry_level", 2)) >= 2 and (sus or self.moves.suspicion) else "off",
                {
                    **common,
                    "friendly_name": "Bifrost suspicious entry",
                    "device_class": "safety",
                    "icon": "mdi:shield-alert",
                    "door": (sus or {}).get("door"),
                    **({"source": "bluetooth", "device": self.moves.suspicion.get("name"), "room": self.moves.suspicion.get("room")} if self.moves.suspicion and not sus else {}),
                },
            )
            q = ex.get("questions") or {}
            self.out.set_state(
                "sensor.bifrost_open_questions",
                str(q.get("question", 0) + q.get("suggestion", 0)),
                {**common, "friendly_name": "Bifrost open questions", "icon": "mdi:help-circle-outline", "questions": q.get("question", 0), "suggestions": q.get("suggestion", 0)},
            )
            sc = (self.brain.hind or {}).get("score") or {}
            if sc.get("right_pct") is not None:
                m = sc.get("minutes") or {}
                self.out.set_state(
                    "sensor.bifrost_score_24h",
                    str(sc["right_pct"]),
                    {
                        **common,
                        "friendly_name": "Bifrost right in the last 24 h",
                        "unit_of_measurement": "%",
                        "icon": "mdi:check-decagram",
                        "wrong_empty_min": m.get("wrong_empty", 0),
                        "wrong_home_min": m.get("wrong_home", 0),
                        "unclear_min": m.get("unclear", 0),
                        "no_truth_min": m.get("no_truth", 0),
                        "period_end": sc.get("to"),
                    },
                )
            self.out.set_state(
                "sensor.bifrost_unknown_people",
                str(ex.get("unknown_min", 0)),
                {**common, "friendly_name": "Bifrost unknown people (at least)", "icon": "mdi:account-question"},
            )
            for row in (ex.get("ledger") or {}).get("people", []):
                if self.options.get("person_entities", True):
                    self.out.set_state(
                        f"sensor.bifrost_person_{row['id']}",
                        row["state"],
                        {**common, "friendly_name": f"Bifrost {row['name']}", "icon": "mdi:account", "reason": row["reason"], "strength": row.get("strength")},
                    )
            bal = self.brain.balance_view(now, d.data_health, self._departures(now))
            self.brain.gate_passed = bool(bal["gate"]["passed"])  # 0.26.2: "probably away" becomes "away" after the gate
            pr = ex.get("probabilities") or {}
            for k in ("home", "asleep", "away"):
                if k in pr:
                    self.out.set_state(
                        f"sensor.bifrost_p_{k}",
                        str(pr[k]),
                        {**common, "friendly_name": f"Bifrost probability {k}", "unit_of_measurement": "%", "state_class": "measurement", "icon": "mdi:percent", "source": pr.get("source")},
                    )
            checks = ex.get("checks") or []
            guard_ok = bool(checks) and all(c["ok"] for c in checks)  # no checks = the guard did not run = not ok
            empty_on = _signal(bal["signal_option"], bal["gate"]["passed"], d.state, d.confidence, guard_ok)
            if getattr(self, "outages", None) is not None and self.outages.any_open(now):
                empty_on = False  # 0.28.1: never "empty confirmed" while a source is out (fail closed)
            # 0.26 alarm system, direction Bifrost → alarm: off / shell (everybody asleep) / armed (= empty confirmed)
            asleep_since = self.machine.since if self.machine.state == "asleep" else None
            awake_since = self.machine.since if self.machine.state != "asleep" else None
            sw = (self.brain.hind or {}).get("sleep") or {"from": 22 * 60 + 30, "to": 6 * 60 + 30}
            local = now.astimezone()
            m = local.hour * 60 + local.minute
            morning = sw["to"] <= m < 12 * 60  # 0.27.1: the end of the learned night ends a held shell
            rec = _alarm.recommend(d.state, empty_on, asleep_since, self.brain.motion_last, now, getattr(self, "alarm_rec", None), awake_since, morning)
            self.alarm_rec = rec
            self.out.set_state(
                "sensor.bifrost_alarm_recommendation",
                rec,
                {
                    **common,
                    "friendly_name": "Bifrost recommends for the alarm system",
                    "icon": "mdi:shield-lock-outline",
                    "options": ["off", "shell", "armed"],
                    "shell_minutes": _alarm.SHELL_SLEEP_MINUTES,
                },
            )
            self.out.set_state(
                "binary_sensor.bifrost_empty_confirmed",
                "on" if empty_on else "off",
                {**common, "friendly_name": "Bifrost house empty confirmed", "icon": "mdi:shield-home", "gate_passed": bal["gate"]["passed"], "option": bal["signal_option"]},
            )
            led_ids = {r["id"] for r in (ex.get("ledger") or {}).get("people", [])}
            for s in signals:
                if s.entity_id.startswith("person.") and s.available and self.options.get("person_entities", True):
                    obj = re.sub(r"[^a-z0-9_]", "_", s.entity_id.split(".", 1)[1])[:60]
                    if obj in led_ids:
                        continue  # 0.31: the people ledger already writes this person's sensor – one state per run
                    self.out.set_state(
                        f"sensor.bifrost_person_{obj}",
                        "home" if s.active else "away",
                        {
                            **common,
                            "friendly_name": f"Bifrost {s.name}",
                            "icon": "mdi:account",
                            "since": s.last_changed.isoformat(),
                        },
                    )
        except HAError as err:
            LOG.warning("Publishing extra entities failed: %s", err)
