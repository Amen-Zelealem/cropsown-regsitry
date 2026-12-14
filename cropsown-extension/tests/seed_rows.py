"""The seeded definition rows, read from the meta_data files (each file is one INSERT of rows)."""
import json
import re
from pathlib import Path

META = Path(__file__).resolve().parents[1] / "src/openg2p_registry_cropsown_extension/meta_data"
_HEAD = re.compile(r'^\s*INSERT\s+INTO\s+(?:"?public"?\.)?"?(\w+)"?\s*\(([^)]*)\)\s*VALUES', re.M | re.I)
_VALUE = re.compile(r"\s*(?:'((?:[^']|'')*)'|(NULL|TRUE|FALSE|now\(\))|(-?\d+(?:\.\d+)?))\s*")


def rows(table):
    """Every row the seed writes into a table, as dicts; JSON columns stay text."""
    found = []
    for path in sorted(META.rglob("*.sql")):
        text = re.sub(r"(?m)^\s*--.*$", "", path.read_text(encoding="utf-8"))
        for head in _HEAD.finditer(text):
            if head.group(1) != table:
                continue
            columns = [c.strip().strip('"') for c in head.group(2).split(",")]
            at = head.end()
            while text[at:].lstrip().startswith(("(", ",")) and not text[at:].lstrip().startswith("ON CONFLICT"):
                at = text.index("(", at) + 1
                values = []
                while True:
                    match = _VALUE.match(text, at)
                    quoted, word, number = match.groups()
                    if quoted is not None:
                        values.append(quoted.replace("''", "'"))
                    elif word is not None:
                        values.append({"NULL": None, "TRUE": True, "FALSE": False, "now()": word}[word])
                    else:
                        values.append(float(number) if "." in number else int(number))
                    at = match.end() + 1
                    if text[match.end()] == ")":
                        break
                found.append(dict(zip(columns, values)))
    return found


def sections():
    """{section_id: its UI schema}."""
    return {r["section_id"]: json.loads(r["section_ui_schema"]) for r in rows("g2p_register_sections")
            if r.get("section_ui_schema")}


def translations(code="en"):
    merged = {}
    for row in rows("registry_languages"):
        if row["language_code"] == code:
            merged.update(json.loads(row.get("domain_translation") or "{}"))
    return merged


def widgets(node):
    """Every widget and column of a UI schema, depth first."""
    if isinstance(node, dict):
        if any(k in node for k in ("widget", "widget-id", "column-key")):
            yield node
        for value in node.values():
            yield from widgets(value)
    elif isinstance(node, list):
        for value in node:
            yield from widgets(value)
