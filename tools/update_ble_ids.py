"""Refresh bifrost_app/data/ble_ids.json from Nordic Semiconductor's bluetooth-numbers-database (BSD-3 licence).

Run by the maintainer before a release, never by the app (the app does not download anything):

    python3 tools/update_ble_ids.py            # download and write
    python3 tools/update_ble_ids.py DIR        # use company_ids.json, service_uuids.json and LICENSE from DIR
"""

from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path

BASE = "https://raw.githubusercontent.com/NordicSemiconductor/bluetooth-numbers-database/master/"
FILES = {"companies": "v1/company_ids.json", "services": "v1/service_uuids.json", "license": "LICENSE"}
OUT = Path(__file__).resolve().parent.parent / "bifrost" / "app" / "bifrost_app" / "data"
NAME_OK = re.compile(r"^[\w .,&'()+/\-–!:@®™]{1,80}$", re.UNICODE)


def _get(name: str, src: str | None) -> str:
    if src:
        return (Path(src) / Path(FILES[name]).name).read_text(encoding="utf-8")
    with urllib.request.urlopen(BASE + FILES[name], timeout=30) as r:  # noqa: S310 – fixed https URL  # nosec B310
        return r.read().decode("utf-8")


def build(companies: list, services: list) -> dict:
    comp = {}
    for c in companies:
        code, name = c.get("code"), str(c.get("name") or "").strip()
        if isinstance(code, int) and 0 <= code <= 0xFFFF and NAME_OK.match(name):
            comp[str(code)] = name
    serv = {}
    for s in services:
        u, name = str(s.get("uuid") or "").upper(), str(s.get("name") or "").strip()
        if re.fullmatch(r"[0-9A-F]{4}", u) and NAME_OK.match(name):
            serv[u.lower()] = name
    return {"source": "NordicSemiconductor/bluetooth-numbers-database (BSD-3-Clause)", "companies": comp, "services": serv}


def main(argv: list[str]) -> int:
    src = argv[1] if len(argv) > 1 else None
    data = build(json.loads(_get("companies", src)), json.loads(_get("services", src)))
    if len(data["companies"]) < 3000 or len(data["services"]) < 40:
        raise SystemExit(f"suspiciously short list ({len(data['companies'])} companies, {len(data['services'])} services) – not written")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "ble_ids.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
    (OUT / "LICENSE.ble_ids.txt").write_text(_get("license", src), encoding="utf-8")
    print(f"{len(data['companies'])} companies, {len(data['services'])} services → {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
