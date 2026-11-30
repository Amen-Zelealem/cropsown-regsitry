"""Translate iFarm values into the codes the Crop Sown forms store.

iFarm sends display words ("Urea", "Tef", "Tsedey 2026") where the registry's
coded fields store codes from its lists (UREA, 6, Meher). Each map in
registry_api.value_maps turns one field's iFarm values into codes; matching
ignores case and surrounding spaces, and a list value is mapped item by item.
A value with no entry is sent unchanged, and the audit reports it.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from .models import DatashareEvent


@dataclass(frozen=True)
class Translation:
    section: str
    row: int
    field: str
    original: Any
    value: Any


def apply_value_maps(
    event: DatashareEvent, value_maps: dict[str, dict[str, Any]]
) -> tuple[DatashareEvent, list[Translation]]:
    """The event with mapped values, and each change made."""
    if not value_maps:
        return event, []
    changes: list[Translation] = []
    record: dict[str, Any] = {}
    for section, rows in event.record.items():
        if not isinstance(rows, list):
            record[section] = rows
            continue
        new_rows = []
        for index, row in enumerate(rows):
            if not isinstance(row, dict):
                new_rows.append(row)
                continue
            out = dict(row)
            for name, mapping in value_maps.items():
                if name not in out or out[name] in (None, "", []):
                    continue
                mapped = _map(out[name], mapping)
                if mapped != out[name]:
                    changes.append(Translation(section, index, name, out[name], mapped))
                    out[name] = mapped
            new_rows.append(out)
        record[section] = new_rows
    return (replace(event, record=record) if changes else event), changes


def _map(value: Any, mapping: dict[str, Any]) -> Any:
    if isinstance(value, list):
        return [_map(item, mapping) for item in value]
    key = str(value).strip().lower()
    return mapping.get(key, value)
