"""Register tab labels are lowercase translation keys with display text.

The platform validator rejects any other tab_label when a tab is rebuilt from the
metadata cache, which made the change request search fail with SYS-ERR-001.
"""

import json
import re
from pathlib import Path
from seed_rows import rows, translations

ROOT = Path(__file__).resolve().parents[1]
META = ROOT / "src" / "openg2p_registry_cropsown_extension" / "meta_data"
DOMAIN = ROOT.parent / "translation" / "domain.json"
KEY = re.compile(r"^[a-z][a-z0-9_]*$")  # G2PRegisterUITab.validate_tab_label


def register_tabs():
    return {r["tab_id"]: r["tab_label"] for r in rows("g2p_register_ui_tabs")}


def test_register_tab_labels_are_translated_keys():
    tabs = register_tabs()
    assert "cropsown_farmer_tab" in tabs
    domain = json.loads(DOMAIN.read_text(encoding="utf-8"))
    for tab_id, label in tabs.items():
        assert KEY.match(label), (tab_id, label)
        assert domain.get(label), label


def test_farmer_tab_key_has_its_display_text():
    assert translations()["cropsown_farmer_tab"] == "Farmer"


def test_estimated_damage_is_labelled_as_a_percentage():
    [section] = [r for r in rows("g2p_register_sections") if '"estimated_damage_pct"' in r["section_ui_schema"]
                 and r["section_id"] == "cropsown_infestation_details_section_01"]
    widgets = []
    def walk(node):
        if isinstance(node, dict):
            widgets.append(node)
        for child in node.values() if isinstance(node, dict) else node if isinstance(node, list) else []:
            walk(child)
    walk(json.loads(section["section_ui_schema"]))
    [damage] = [w for w in widgets if w.get("widget-data-path") == "estimated_damage_pct"]
    domain = json.loads(DOMAIN.read_text(encoding="utf-8"))
    shown = {key: translations()[damage[key]] for key in ("widget-label", "widget-data-placeholder")}
    assert shown == {"widget-label": "Estimated Crop Damage (%)", "widget-data-placeholder": "Enter a number from 0 to 100; no % sign is needed."}
    assert all(damage[key] in domain for key in shown)
    assert domain["estimated_damage_pct"] == "Estimated Crop Damage (%)"
    # shown in the Infestation table itself, so a reviewer sees the value without opening the row
    [table] = [w for w in widgets if w.get("widget-type") == "dialog-table"]
    assert "estimated_damage_pct" in table["widget-data-visible-columns"]
