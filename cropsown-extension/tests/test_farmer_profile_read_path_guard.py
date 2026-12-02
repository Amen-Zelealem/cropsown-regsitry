"""Guard: the Farmer profile on a Crop record is read only from the record's own
mirror columns, so the Crop register's record permission is the only gate on it.

A read-through to the Farmer register would need that register's permission and consent
checks, which this repo cannot enforce on its own. Until the platform confirms that contract
exists these tests keep the mirrors, their read-only section and the columns in place."""
import importlib
import json
import os
import re
import unittest
from pathlib import Path

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_cropsown_extension")
projection = importlib.import_module(PACKAGE + ".farmer_reference.projection")
SOURCE = Path(__file__).resolve().parents[1] / "src/openg2p_registry_cropsown_extension"
OVERLAY = SOURCE / "meta_data/zz-oan/97m_record_farmer_profile.sql"
CROP_REGISTER = "6b06a95a-9a6c-5a33-a33d-c1625716c59c"


def widgets(node):
    if isinstance(node, dict):
        if "widget" in node:
            yield node
        for value in node.values():
            yield from widgets(value)
    elif isinstance(node, list):
        for value in node:
            yield from widgets(value)


class ProfileSectionReadPath(unittest.TestCase):
    def setUp(self):
        text = OVERLAY.read_text(encoding="utf-8")
        schema = re.search(r"\n'(\{\"section-id\".*?\})'::jsonb", text, re.S).group(1)
        self.schema = json.loads(schema)
        self.widgets = list(widgets(self.schema))

    def test_the_section_is_read_only(self):
        self.assertIs(self.schema["section-editable"], False)
        self.assertTrue(self.widgets)
        for w in self.widgets:
            self.assertIs(w["widget-readonly"], True, w["widget-id"])

    def test_every_widget_reads_a_mirror_column_of_the_crop_register_itself(self):
        mirrors = set(projection.MIRRORED_PROFILE_FIELDS.values())
        paths = {w["widget-data-path"] for w in self.widgets}
        self.assertEqual(paths, {f"{CROP_REGISTER}.{m}" for m in mirrors})

    def test_no_widget_reads_through_to_another_register(self):
        for w in self.widgets:
            self.assertNotIn(w["widget"], {"register-lookup", "parent-lookup"})


class NoColumnRemoval(unittest.TestCase):
    def test_the_sources_drop_no_mirror_column(self):
        mirrors = set(projection.MIRRORED_PROFILE_FIELDS.values())
        for path in SOURCE.rglob("*"):
            if path.suffix not in (".py", ".sql"):
                continue
            text = path.read_text(encoding="utf-8")
            for m in re.finditer(r"drop\s+column\s+(?:if\s+exists\s+)?\"?(\w+)", text, re.I):
                self.assertNotIn(m.group(1), mirrors | {"farmer_uuid", "farmer_name"}, path.name)


if __name__ == "__main__":
    unittest.main()
