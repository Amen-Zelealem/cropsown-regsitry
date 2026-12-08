"""A field's validation message shows its sentence in the staff UI, not its key.

Section schemas name client-side messages by key (patternMessage / minDateMessage /
maxDateMessage: "validation_farmer_id"), and the registry language holds each key's
text. The pinned widget package shows the value as it is, so the staff UI override
translates "validation_*" keys in every widget error before it reaches the store
(ui/staff-ui/overrides/src/oan/validationMessages.ts). The platform's own code and
the widget package are unchanged.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OVERRIDES = ROOT / "ui/staff-ui/overrides/src"
PROVIDER = OVERRIDES / "shared/widgets/RegistryWidgetProvider.tsx"
MESSAGES = OVERRIDES / "oan/validationMessages.ts"
META = ROOT / "cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data"
MESSAGE_KEY = re.compile(r'\\?"(?:patternMessage|minDateMessage|maxDateMessage)\\?": ?\\?"(validation_[a-z0-9_]+)\\?"')


def test_every_widget_under_the_registry_provider_gets_translated_errors():
    provider = PROVIDER.read_text(encoding="utf-8")
    assert "import { nextIntlLookup, translatingStore } from '@/oan/validationMessages';" in provider
    # the given store, or the one WidgetProvider would otherwise make, is the translating one
    assert "translatingStore(store ?? createWidgetStore()" in provider
    assert "store={widgetStore}" in provider
    messages = MESSAGES.read_text(encoding="utf-8")
    assert "'widget/setError'" in messages
    assert r"/\bvalidation_[a-z0-9_]+\b/g" in messages
    # raw text: "{label}" and apostrophes in a message are never parsed as ICU
    assert "t.raw(key)" in messages


def named_message_keys(sql: str) -> set[str]:
    """Keys written into schemas as JSON, and those register-metadata/zzzzzz_field_rules.sql sets."""
    named = set(MESSAGE_KEY.findall(sql))
    named |= set(re.findall(r"message_key:='(validation_[a-z0-9_]+)'", sql))
    dates = re.search(r"node->>'widget'='date' AND field IN \(([^)]*)\)", sql)
    assert dates and "'validation_'||field||'_min'" in sql
    named |= {f"validation_{field}_min" for field in re.findall(r"'([a-z_]+)'", dates.group(1))}
    return named


def test_every_message_key_a_section_names_has_an_english_sentence():
    sql = "\n".join(p.read_text(encoding="utf-8") for p in sorted(META.rglob("*.sql")))
    named = named_message_keys(sql)
    assert {"validation_farmer_id", "validation_fayda_id", "validation_sowing_date_min"} <= named
    missing = sorted(key for key in named if not re.search(rf'"{key}": ?"[^"]*[A-Za-z][^"]*"', sql))
    assert not missing, f"message keys without text: {missing}"
