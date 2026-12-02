"""Constants shared by the service and its parts (0.26)."""

POS_S = 2.0  # Bluetooth positions for the map are refreshed this often
REGISTRY_WAIT_S = 10  # 0.25.2: scan again this long after the last rename in HA
POS_FAST_S = 1.0  # 0.25: in "fast" the map follows within about 1–2 s
STATE_LABEL = {"home": "Home", "asleep": "Asleep", "leaving": "Leaving", "away": "Away", "arriving": "Arriving", "unknown": "Unknown", "unclear": "Unclear", "probably_away": "Probably away"}
