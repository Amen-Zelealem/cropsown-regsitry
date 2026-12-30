"""Every field label on a register, intake form or popup has an Amharic translation.

The staff portal looks a label up by its English text in the language's domain
translations. A label with no entry stays in English when the portal language is
switched, which left Planning and Submission screens half translated.
"""
import json
from seed_rows import rows, sections

LABEL_KEYS = ("widget-label", "label", "title", "section-label", "section_label", "placeholder",
              "widget-description", "column-label")
# Free text that is the same in every language, or already looked up by a code.
SAME_IN_EVERY_LANGUAGE = {"Plus code", "Pula ID", "ODK Farmer ID", "Email"}


def labels():
    found = set()

    def walk(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if key in LABEL_KEYS and isinstance(value, str):
                    found.add(value)
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    for schema in sections().values():
        walk(schema)
    return found


def amharic():
    (row,) = [r for r in rows("registry_languages") if r["language_code"] == "am"]
    return json.loads(row["domain_translation"])


def test_every_label_has_an_amharic_translation():
    translated = amharic()
    missing = sorted(l for l in labels() if l and l not in translated and not l.startswith("cropsown_"))
    assert not missing, missing


def test_amharic_labels_are_not_english():
    translated = amharic()
    for label in labels():
        if label in translated and label not in SAME_IN_EVERY_LANGUAGE:
            assert translated[label] != label, label
