import ast
from pathlib import Path

from seed_rows import sections, widgets


FIELD_RULES = Path(__file__).resolve().parents[1] / "src/openg2p_registry_cropsown_extension/register_domain/services/field_rules.py"
RULES = {
    node.targets[0].id: frozenset(ast.literal_eval(node.value.args[0]))
    for node in ast.parse(FIELD_RULES.read_text(encoding="utf-8")).body
    if isinstance(node, ast.Assign)
    and isinstance(node.targets[0], ast.Name)
    and node.targets[0].id in {"NON_NEGATIVE_FIELDS", "PERCENTAGE_FIELDS"}
}
NON_NEGATIVE_FIELDS = RULES["NON_NEGATIVE_FIELDS"]
PERCENTAGE_FIELDS = RULES["PERCENTAGE_FIELDS"]


def test_number_widgets_match_server_minimum_and_percentage_limits():
    constrained = {}
    for schema in sections().values():
        for widget in widgets(schema):
            field = widget.get("widget-data-path")
            if widget.get("widget") != "number" or field not in NON_NEGATIVE_FIELDS | PERCENTAGE_FIELDS:
                continue
            constrained.setdefault(field, []).append(widget)

    assert constrained
    for field, field_widgets in constrained.items():
        expected = {"min": 0, "max": 100} if field in PERCENTAGE_FIELDS else {"min": 0}
        assert all({key: widget.get("widget-data-validation", {}).get(key) for key in expected} == expected for widget in field_widgets), field
