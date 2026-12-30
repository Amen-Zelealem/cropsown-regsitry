"""Entered dates use OpenG2P's native date widget in the Gregorian calendar.

The calendar is upstream's ("widget-data-format": {"calendar": "gregory"},
registry-widgets 1.1.9-dev.17, platform 1.2 branch); no OAN widget replaces
the date input. OanDateWidget only shows a date taken over from an earlier record
in grey, and hands every entered date to the native widget. The metadata sets it on every editable date.
"""

import json
from pathlib import Path
from seed_rows import sections, widgets

ROOT = Path(__file__).resolve().parents[2]
def test_staff_ui_is_built_on_a_platform_with_the_calendar():
    assert json.loads((ROOT / "ui/staff-ui/deps.json").read_text())["ref"] in {"29d2a2397ef9fa09308561e15ae9aa444a4fcd7c"}


def test_no_overlay_replaces_the_date_widget():
    overrides = ROOT / "ui/staff-ui/overrides/src"
    assert not (overrides / "features/activity").exists()
    for path in overrides.rglob("*.ts*"):
        text = path.read_text(encoding="utf-8")
        if path.name != "register.ts":
            assert "register({ widget: 'date'" not in text, path
        assert "EthiopianDateInput" not in text, path


def test_the_date_wrapper_keeps_the_native_input():
    widgets_dir = ROOT / "ui/staff-ui/overrides/src/oan/widgets"
    register = (widgets_dir / "register.ts").read_text(encoding="utf-8")
    dates = [line for line in register.splitlines() if "register({ widget: 'date'" in line]
    assert dates == ["widgetRegistry.register({ widget: 'date', component: OanDateWidget as never });"]
    wrapper = (widgets_dir / "OanDateWidget.tsx").read_text(encoding="utf-8")
    assert "import { DateInputWidget } from '@openg2p/registry-widgets';" in wrapper
    # grey only for a date of an earlier record; otherwise the native widget with its config unchanged
    assert ("return useRow(config)?.isGrey(config) ? <GreyField config={config} /> "
            ": <DateInputWidget config={config as never} />;") in wrapper
    assert "<input" not in wrapper



def test_seeded_date_widgets_use_the_native_calendar():
    formats = [w["widget-data-format"] for schema in sections().values() for w in widgets(schema)
               if w.get("widget") == "date" and w.get("widget-data-format") and not w.get("widget-readonly")]
    assert len(formats) >= 10
    assert all(f.get("calendar") == "gregory" for f in formats)
