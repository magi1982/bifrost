"""The only place that reads Home Assistant's Bluetooth internals (duck typing, no HA import).

`bluetooth.async_current_scanners(hass)` is public; each scanner offers `discovered_devices_and_advertisement_data`
(address -> (BLEDevice, AdvertisementData)) and the per-device monotonic times, as Bermuda uses them.
If HA changes these names, read() raises ApiChanged and the bridge reports it instead of crashing.
"""

from __future__ import annotations

import re

from .diff import Reading, Scanner

MAX_NAME = 64
DEVICE_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")


class ApiChangedError(Exception):
    """Home Assistant's Bluetooth scanner objects no longer look as expected."""


def _device_id(scanner) -> str | None:  # noqa: ANN001
    """The HA device ID of a receiver, if this HA version keeps it on the scanner object."""
    for obj in (scanner, getattr(scanner, "details", None)):
        for attr in ("device_id", "source_device_id"):
            v = getattr(obj, attr, None) if obj is not None else None
            if isinstance(v, str) and DEVICE_ID.fullmatch(v):
                return v
    return None


def _timestamps(scanner) -> dict:  # noqa: ANN001
    for attr in ("discovered_device_timestamps", "_discovered_device_timestamps"):
        ts = getattr(scanner, attr, None)
        if isinstance(ts, dict):
            return ts
    return {}


def _hex(v) -> str:  # noqa: ANN001
    return bytes(v).hex() if isinstance(v, bytes | bytearray | memoryview) else ""


def reading(adv, mono: float) -> Reading | None:  # noqa: ANN001
    try:
        rssi = int(adv.rssi)
    except (TypeError, ValueError, AttributeError):
        return None
    mfr = tuple(sorted((str(int(k)), _hex(v)) for k, v in (getattr(adv, "manufacturer_data", None) or {}).items()))
    svc = tuple(sorted((str(k), _hex(v)) for k, v in (getattr(adv, "service_data", None) or {}).items()))
    uuids = tuple(sorted(str(u) for u in (getattr(adv, "service_uuids", None) or [])))
    tx = getattr(adv, "tx_power", None)
    name = str(getattr(adv, "local_name", None) or "")[:MAX_NAME]
    return Reading(rssi=rssi, mono=float(mono), name=name, mfr=mfr, svc=svc, uuids=uuids, tx=int(tx) if isinstance(tx, int) else None)


def read(scanners, mono_now: float) -> list[Scanner]:  # noqa: ANN001
    """Turn HA scanner objects into plain Scanner rows. A device without its own time gets mono_now."""
    out = []
    try:
        for sc in scanners:
            source = str(sc.source).upper()
            seen = sc.discovered_devices_and_advertisement_data
            ts = _timestamps(sc)
            rows: dict[str, Reading] = {}
            for addr, pair in seen.items():
                adv = pair[1]
                r = reading(adv, ts.get(addr, mono_now))
                if r is not None:
                    rows[str(addr).upper()] = r
            out.append(Scanner(source=source, name=str(getattr(sc, "name", "") or source)[:MAX_NAME], readings=rows, device_id=_device_id(sc)))
    except (AttributeError, TypeError, IndexError, KeyError) as err:
        raise ApiChangedError(str(err)) from err
    return out
