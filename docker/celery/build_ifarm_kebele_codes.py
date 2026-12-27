"""Write the iFarm enricher's kebele table from the ETH-OAN pack, at Celery image build.

One row per iFarm kebele code: the kebele's current place (kebele, woreda, zone, region) and, when it
differs, its place in the pack before openg2p-data #97, whose codes iFarm may still send. The enricher
reads the table at run time (ifarm_codes.KebeleCodes); nothing here runs in the registry.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
from pathlib import Path
from typing import Any, NamedTuple
from urllib import request

PACK_URL = "https://raw.githubusercontent.com/Centre-for-Open-Societal-Systems/openg2p-data/{ref}/packs/ETH-OAN/"
COLUMNS = ("old_code", "kebele", "woreda", "zone", "region", "legacy_woreda", "legacy_zone", "legacy_region")


class Place(NamedTuple):
    kebele: str
    woreda: str
    zone: str
    region: str

    def above(self) -> tuple[str, str, str]:
        return self.woreda, self.zone, self.region


def _units(values_json: str) -> dict[str, dict[str, Any]]:
    return {unit["level_value_id"]: unit for unit in json.loads(values_json)}


def _place(units: dict[str, dict[str, Any]], kebele: str) -> Place | None:
    """The kebele and the woreda, zone and region above it, from the pack's parent links."""
    unit = units.get(kebele)
    if unit is None or unit.get("level_id") != "l4":
        return None
    chain = [kebele]
    for level in ("l3", "l2", "l1"):
        unit = units.get(unit.get("parent_level_value_id") or "")
        if unit is None or unit.get("level_id") != level:
            return None
        chain.append(unit["level_value_id"])
    return Place(*chain)


def build_table(id_map_csv: str, values_json: str, legacy_values_json: str | None = None) -> list[tuple[str, ...]]:
    """One row (COLUMNS) per iFarm kebele code the pack has a place for.

    values_json is the pack docker/db-seed pins. migration/id_map.csv maps each iFarm code to the
    kebele's id in the pack before #97; legacy_values_json is that pack, for the legacy woreda, zone
    and region. With a pin before #97 the id map's ids are the pack's own, and there is no legacy place.
    """
    units = _units(values_json)
    legacy_units = _units(legacy_values_json) if legacy_values_json else {}
    rows: dict[str, tuple[Place, Place | None]] = {}
    for row in csv.DictReader(io.StringIO(id_map_csv)):
        if row["level"] != "kebele":
            continue
        old = row["source_id"].removeprefix("kebele-ET")
        current = _place(units, row["pack_id"])  # a pin before #97
        legacy = None
        if current is None:  # #97 and later: the current code is iFarm's, without the padding zero
            current = _place(units, old[1:] if old.startswith("0") else old)
            legacy = _place(legacy_units, row["pack_id"])
        if current is not None:
            same = legacy is not None and legacy.above() == current.above()
            rows[old] = (current, None if same else legacy)
    for code, unit in units.items():  # kebeles iFarm may send that the id map does not list
        if unit.get("level_id") == "l4" and code.isdigit() and len(code) in (11, 12):
            place = _place(units, code)
            if place is not None:
                rows.setdefault(code.zfill(12), (place, None))
    return [
        (old, *current, *(legacy.above() if legacy else ("", "", "")))
        for old, (current, legacy) in sorted(rows.items())
    ]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Write the iFarm kebele code table from the ETH-OAN pack")
    parser.add_argument("output", type=Path)
    parser.add_argument("--ref", required=True, help="openg2p-data commit, the one docker/db-seed pins")
    parser.add_argument("--legacy-ref", help="openg2p-data commit of the pack before #97, whose codes iFarm may send")
    args = parser.parse_args(argv)

    def fetch(ref: str, name: str) -> str:
        with request.urlopen(PACK_URL.format(ref=ref) + name, timeout=120) as response:
            return response.read().decode("utf-8-sig")

    legacy = fetch(args.legacy_ref, "values.json") if args.legacy_ref else None
    rows = build_table(fetch(args.ref, "migration/id_map.csv"), fetch(args.ref, "values.json"), legacy)
    if not rows:
        raise SystemExit("the pack has no kebele codes")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(rows)
    print(f"{len(rows)} kebele codes written to {args.output}, {sum(1 for row in rows if row[5])} with a legacy place")


if __name__ == "__main__":
    main()
