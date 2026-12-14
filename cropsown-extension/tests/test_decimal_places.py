"""Decimal number fields keep their decimals (0.5 ha is not saved as 1).

The staff UI's number input defaults format.decimalPlaces to 0, so a decimal
widget without places rounds every typed value.
"""
import re

from seed_rows import META, sections, widgets

MODELS = META.parent / "register_domain/models"


def numeric_columns():
    columns = set()
    for model in MODELS.glob("*.py"):
        columns |= set(re.findall(r"^\s+([a-z_]+): Mapped\[[^\]]*\] = mapped_column\(\s*Numeric",
                                  model.read_text(encoding="utf-8"), re.MULTILINE))
    assert "area_sown" in columns and "land_area" in columns
    return columns


def test_every_number_widget_on_a_numeric_column_keeps_decimals():
    numeric = numeric_columns()
    checked = set()
    for schema in sections().values():
        for widget in widgets(schema):
            if widget.get("widget") != "number":
                continue
            path = widget.get("widget-data-path") or widget.get("column-key")
            key = path.split(".")[-1]
            if key in numeric:
                fmt = widget.get("widget-data-format") or {}
                assert fmt.get("numericType") == "decimal", key
                assert fmt.get("decimalPlaces", 0) >= 2, key
                checked.add(key)
    assert {"area_sown", "planned_area", "land_area", "area_harvested", "qty_harvested"} <= checked
