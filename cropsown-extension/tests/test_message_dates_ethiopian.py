"""Validation messages quote dates the way the date picker shows them: DD/MM/YYYY on the
Ethiopian calendar. The stored value stays the Gregorian date; only the text changes."""
import ast
from datetime import date
from pathlib import Path

from openg2p_registry_cropsown_extension.register_domain.services.calendar_utils import ethiopian_date_text

SERVICES = Path(__file__).resolve().parents[1] / "src/openg2p_registry_cropsown_extension/register_domain/services"


def test_dates_read_as_the_picker_shows_them():
    assert ethiopian_date_text(date(2026, 12, 10)) == "01/04/2019"  # the reported Harvest date
    assert ethiopian_date_text(date(2027, 1, 12)) == "04/05/2019"   # the reported Sowing date
    assert ethiopian_date_text(date(2026, 9, 11)) == "01/01/2019"   # Meskerem 1
    assert ethiopian_date_text(date(2026, 9, 10)) == "05/13/2018"   # Pagume 5


def test_no_message_formats_a_gregorian_date():
    offenders = []
    for path in SERVICES.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "attr", None) == "strftime":
                offenders.append(f"{path.name}:{node.lineno}")
    assert offenders == []
