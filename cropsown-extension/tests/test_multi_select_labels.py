"""The multi-select list says how many items are chosen, not "SelectedCount".

The widget (@openg2p/registry-widgets) reads common.selectedCount with the
number as {count}, and common.selectAll / deselectAll / clearAll for its
buttons. The English seed held the raw keys.
"""
import json
import re
from pathlib import Path
from seed_rows import rows

ROOT = Path(__file__).resolve().parents[2]
META = ROOT / "cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data"
KEYS = {"selectedCount", "selectAll", "deselectAll", "clearAll"}



def test_every_raw_key_has_readable_english_text():
    (english,) = [r for r in rows("registry_languages") if r["language_code"] == "en"]
    common = json.loads(english["core_translation"])["common"]
    assert common["selectedCount"] == "{count} selected"
    for key in KEYS:
        assert not re.fullmatch(r"[A-Z][a-z]+(?:[A-Z][a-z]*)+", common[key]), key
