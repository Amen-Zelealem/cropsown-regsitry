"""Translate iFarm's 12-digit kebele codes into the codes of the ETH-OAN data pack."""
from __future__ import annotations

import argparse
import csv
import io
import json
import logging
from dataclasses import replace
from pathlib import Path
from typing import Any
from urllib import request

from .models import DatashareEvent
from .values import Translation

logger = logging.getLogger(__name__)

PACK_URL = "https://raw.githubusercontent.com/Centre-for-Open-Societal-Systems/openg2p-data/{ref}/packs/ETH-OAN/"
FIELDS = (("kebele", "woreda"), ("cluster_kebele", "cluster_woreda"))


class KebeleCodes:
    def __init__(self, table: dict[str, tuple[str, str]]) -> None:
        self.table = table  # old code -> (pack code, its woreda)

    @classmethod
    def load(cls, path: str | Path) -> "KebeleCodes":
        with Path(path).open(encoding="utf-8", newline="") as handle:
            table = {row["old_code"]: (row["code"], row["woreda"]) for row in csv.DictReader(handle)}
        if not table:
            raise ValueError(f"no kebele codes in {path}")
        return cls(table)

    def translate(self, event: DatashareEvent) -> tuple[DatashareEvent, list[Translation]]:
        """Other values, and any code that does not fit its woreda, stay as received."""
        changes: list[Translation] = []
        record: dict[str, Any] = {}
        for section, rows in event.record.items():
            if not isinstance(rows, list):
                record[section] = rows
                continue
            new_rows = []
            for index, row in enumerate(rows):
                if isinstance(row, dict):
                    row = dict(row)
                    for field, woreda_field in FIELDS:
                        code = self._code_for(event, field, row.get(field), row.get(woreda_field))
                        if code:
                            changes.append(Translation(section, index, field, row[field], code))
                            row[field] = code
                new_rows.append(row)
            record[section] = new_rows
        return (replace(event, record=record) if changes else event), changes

    def _code_for(self, event: DatashareEvent, field: str, value: Any, woreda: Any) -> str | None:
        old = str(value or "").strip()
        # 11 digits: iFarm drops the leading zero of regions 01-09.
        if not (old.isdigit() and len(old) in (11, 12)):
            return None
        code, expected = self.table.get(old.zfill(12), (None, None))
        sent = str(woreda or "").strip()
        if code is None:
            reason = "unknown_code"
        elif sent and sent != expected:
            reason = f"belongs_to_woreda_{expected}_not_{sent}"
        else:
            return code
        logger.warning(
            "kebele not translated event_id=%s field=%s value=%s reason=%s",
            event.event_id, field, old, reason,
        )
        return None


def build_table(id_map_csv: str, values_json: str) -> list[tuple[str, str, str]]:
    """(old code, pack code, woreda) for every kebele the pack knows an old code of."""
    woredas = {
        unit["level_value_id"]: unit["parent_level_value_id"]
        for unit in json.loads(values_json) if unit.get("level_id") == "l4"
    }
    return [
        (row["source_id"].removeprefix("kebele-ET"), row["pack_id"], woredas[row["pack_id"]])
        for row in csv.DictReader(io.StringIO(id_map_csv))
        if row["level"] == "kebele" and row["pack_id"] in woredas
    ]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Write the kebele code table from the ETH-OAN pack")
    parser.add_argument("output", type=Path)
    parser.add_argument("--ref", required=True, help="openg2p-data commit, the one docker/db-seed pins")
    args = parser.parse_args(argv)

    def fetch(name: str) -> str:
        with request.urlopen(PACK_URL.format(ref=args.ref) + name, timeout=120) as response:
            return response.read().decode("utf-8-sig")

    rows = build_table(fetch("migration/id_map.csv"), fetch("values.json"))
    if not rows:
        raise SystemExit("the pack has no kebele codes")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(("old_code", "code", "woreda"))
        writer.writerows(rows)
    print(f"{len(rows)} kebele codes written to {args.output}")


if __name__ == "__main__":
    main()
