"""Move an iFarm activity's places to the kebele codes Crop Sown stores.

iFarm's values (crops, seasons, fertilizers) and the empty production season are handled by the
template, ifarm_to_crop_intake.j2. This stays code because the places need a table of every kebele,
built from the ETH-OAN pack. Translating twice changes nothing: a translated kebele translates to itself.

iFarm sends a kebele as its 12-digit code (or 11, without the leading zero of regions
  01-09), and the woreda, zone and region above it as codes of the current ETH-OAN pack or of the
  one before openg2p-data #97. The kebele decides the whole place: a row whose woreda, zone and
  region fit the kebele's current or previous place moves to the current one; any other row is
  kept as received and logged. The table is written at image build by
  docker/celery/build_ifarm_kebele_codes.py, from the pack docker/db-seed pins.
"""
from __future__ import annotations

import copy
import csv
import functools
import logging
import os
from pathlib import Path
from typing import Any, NamedTuple

_logger = logging.getLogger("g2p-payload-enricher-service")

KEBELE_CODES_ENV = "REGISTRY_IFARM_KEBELE_CODES"
KEBELE_CODES_PATH = "/usr/share/cropsown/ifarm_kebele_codes.csv"
LEVELS = ("woreda", "zone", "region")  # above the kebele, nearest first
PREFIXES = ("", "cluster_")  # the plot's place, and the cluster's


class Place(NamedTuple):
    kebele: str
    woreda: str
    zone: str
    region: str

    def above(self) -> tuple[str, str, str]:
        return self.woreda, self.zone, self.region


class Entry(NamedTuple):
    current: Place
    legacy: Place | None  # the kebele's place in the pack before #97, when it differs


def _rows(record: dict):
    for rows in record.values():
        if isinstance(rows, list):
            yield from (row for row in rows if isinstance(row, dict))


def _fits(sent: tuple[str, ...], place: tuple[str, ...]) -> bool:
    """Every level the row names is that place's (a level the table does not know is not checked)."""
    return all(not value or not code or value == code for value, code in zip(sent, place))


class KebeleCodes:
    def __init__(self, table: dict[str, Entry]) -> None:
        self.table = table  # iFarm code (12 digits) -> its places

    @classmethod
    def load(cls, path: str | Path) -> "KebeleCodes":
        with Path(path).open(encoding="utf-8", newline="") as handle:
            table = {}
            for row in csv.DictReader(handle):
                legacy = tuple(row.get(f"legacy_{level}") or "" for level in LEVELS)
                table[row["old_code"]] = Entry(
                    Place(row["kebele"], row["woreda"], row["zone"], row["region"]),
                    Place(row["kebele"], *legacy) if any(legacy) else None,
                )
        if not table:
            raise ValueError(f"no kebele codes in {path}")
        return cls(table)

    def translate(self, record: dict, event_id: Any = None) -> None:
        for row in _rows(record):
            for prefix in PREFIXES:
                row.update(self._place_for(row, prefix, event_id))

    def _place_for(self, row: dict, prefix: str, event_id: Any) -> dict[str, str]:
        """The current code of the kebele and of each level the row sent; {} to leave the row."""
        old = str(row.get(prefix + "kebele") or "").strip()
        if not (old.isdigit() and len(old) in (11, 12)):
            return {}
        entry = self.table.get(old.zfill(12))
        sent = tuple(str(row.get(prefix + level) or "").strip() for level in LEVELS)
        if entry is not None:
            for place in (entry.current, entry.legacy):
                if place is not None and _fits(sent, place.above()):
                    found = {prefix + "kebele": entry.current.kebele}
                    for level, value, code in zip(LEVELS, sent, entry.current.above()):
                        if value and code:
                            found[prefix + level] = code
                    return found
        _logger.warning("iFarm kebele not translated event_id=%s field=%s value=%s sent=%s",
                        event_id, prefix + "kebele", old, "/".join(value or "-" for value in sent))
        return {}


@functools.lru_cache(maxsize=1)
def kebele_codes() -> KebeleCodes:
    return KebeleCodes.load(os.environ.get(KEBELE_CODES_ENV) or KEBELE_CODES_PATH)


def translate(activity: dict, codes: KebeleCodes | None = None) -> dict:
    """The activity with its places in current kebele codes; the input is left unchanged."""
    activity = copy.deepcopy(activity)
    record = activity.get("record")
    if isinstance(record, dict):
        (codes or kebele_codes()).translate(record, activity.get("event_id"))
    return activity
