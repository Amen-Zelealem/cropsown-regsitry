"""Every hand-entered Gregorian date has its read-only Ethiopian twin in the staff seed."""

from pathlib import Path

from seed_rows import sections, translations, widgets


FIELDS = {
    "start_gc": "start_gc_ec",
    "end_gc": "end_gc_ec",
    "planned_date": "planned_date_ec",
    "actual_cultivation_date": "actual_cultivation_date_ec",
    "sowing_date": "sowing_date_ec",
    "harvest_date": "harvest_date_ec",
    "cluster_harvest_date": "cluster_harvest_date_ec",
    "observation_date": "observation_date_ec",
    "establishing_date": "establishing_date_ec",
    "registration_date": "registration_date_ec",
    "date_of_birth": "Date of birth (Ethiopian calendar)",
}


def field_name(widget):
    return widget.get("column-key") or widget.get("widget-id")


def test_every_hand_entered_gregorian_date_has_a_read_only_twin():
    for section_id, schema in sections().items():
        all_widgets = list(widgets(schema))
        for source, target in FIELDS.items():
            dates = [w for w in all_widgets if field_name(w) == source and w.get("widget") == "date"
                     and not w.get("widget-readonly")]
            for date_widget in dates:
                twin = [w for w in all_widgets if w.get("widget") == "oan-ethiopian-twin"
                        and (w.get("widget-gregorian-field") == source
                             or str(w.get("widget-gregorian-field", "")).endswith("." + source))
                        and (field_name(w) == target or w.get("widget-label") == target)]
                assert len(twin) == 1, (section_id, source, len(twin))
                assert twin[0].get("widget-readonly") is True, (section_id, source)


def test_every_twin_label_is_seeded_in_each_registry_language():
    expected = {value for key, value in FIELDS.items() if key != "date_of_birth"}
    expected.add("Date of birth (Ethiopian calendar)")
    for code in ("en", "am", "om", "ti"):
        local = translations(code)
        missing = sorted(key for key in expected if not local.get(key))
        assert not missing, (code, missing)


def test_the_twin_widget_is_registered_in_the_staff_portal():
    root = Path(__file__).resolve().parents[2]
    register = (root / "ui/staff-ui/overrides/src/oan/widgets/register.ts").read_text(encoding="utf-8")
    assert "widget: 'oan-ethiopian-twin', component: EthiopianTwinWidget" in register

