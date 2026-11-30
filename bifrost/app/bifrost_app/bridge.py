"""0.25: status of the Bifrost Bridge integration (custom_components/bifrost_bridge), pure logic.

Bluetooth needs the bridge: HA's own advertisement stream forwards only changes from the best gateway.
"""

from __future__ import annotations

PROTOCOL = 1  # must match custom_components/bifrost_bridge/diff.py
MIN_VERSION = "0.25.0"
CHECK_S = 300  # check the bridge again every 5 min while it is not connected

MISSING, NOT_SET_UP, OLD, ERROR, OK = "missing", "not_set_up", "old", "error", "ok"


def _ver(v: object) -> tuple[int, ...]:
    out = []
    for part in str(v or "").split(".")[:3]:
        digits = "".join(ch for ch in part if ch.isdigit())
        out.append(int(digits) if digits else 0)
    return tuple(out + [0] * (3 - len(out)))


def from_info(info: dict) -> dict:
    """Status from a successful bifrost_bridge/info answer."""
    version = str(info.get("version") or "")[:20]
    base = {"version": version, "ha_version": str(info.get("ha_version") or "")[:20], "scanners": info.get("scanners"), "need": MIN_VERSION, "entities": bool(info.get("entities"))}
    if info.get("protocol") != PROTOCOL or _ver(version) < _ver(MIN_VERSION):
        return {**base, "state": OLD}
    if info.get("error"):
        return {**base, "state": ERROR, "error": str(info["error"])[:60]}
    return {**base, "state": OK}


def from_error(code: str) -> dict:
    """Status from a failed call. HA answers "unknown_command" when the integration is not installed."""
    code = str(code or "")[:60]
    if code == "unknown_command":
        return {"state": MISSING, "need": MIN_VERSION}
    if code == "not_loaded":
        return {"state": NOT_SET_UP, "need": MIN_VERSION}
    return {"state": ERROR, "error": code, "need": MIN_VERSION}
