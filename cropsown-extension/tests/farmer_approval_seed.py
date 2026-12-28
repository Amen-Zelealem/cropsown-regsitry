"""Evaluate the approval configuration seeded for Farmer requests."""
import json
import re
from pathlib import Path

from seed_rows import rows

PACKAGE = Path(__file__).resolve().parents[1] / "src/openg2p_registry_cropsown_extension"


def _jsonlogic(rule, context):
    if isinstance(rule, list):
        return [_jsonlogic(item, context) for item in rule]
    if isinstance(rule, dict):
        operator, operands = next(iter(rule.items()))
        values = [_jsonlogic(item, context) for item in operands] if isinstance(operands, list) else []
        if operator == "var":
            return context.get(operands)
        if operator == "==":
            return values[0] == values[1]
        if operator == "and":
            return all(values)
        raise AssertionError(f"Unsupported seeded JSONLogic operator: {operator}")
    return rule


def bound_policy(section_id):
    bindings = rows("g2p_registry_awe_policy_configurations")
    (binding,) = [row for row in bindings if row.get("section_id") == section_id]
    return binding


def policy_stages(policy_key):
    """Read stage count and skip_if from seed SQL, as the workflow resolves them."""
    stage_file = PACKAGE / "awe_meta_data/20_approval_stage.sql"
    auto_file = PACKAGE / "awe_meta_data/60_farmer_from_registry_auto_approve.sql"
    text = "\n".join(path.read_text(encoding="utf-8") for path in (stage_file, auto_file))
    stages = {}
    for match in re.finditer(r"INSERT INTO public\.approval_stage(?P<body>.*?);", text, re.S | re.I):
        body = match.group("body")
        rows_match = re.search(r"FROM \(VALUES(?P<values>.*?)\) AS v\(id,policy_key,stage_order,name\)", body, re.S)
        if not rows_match:
            continue
        skip_match = re.search(
            r"CAST\(NULL AS integer\),CAST\(NULL AS integer\),(?:CAST\()?'((?:[^']|'')*)'(?: AS json\))?",
            body, re.I,
        )
        assert skip_match, "approval stage seed must specify skip_if"
        skip_text = skip_match.group(1).replace("''", "'")
        skip_if = None if skip_text.lower() == "null" else json.loads(skip_text)
        mode_match = re.search(r"SELECT v\.id,p\.id,v\.stage_order,v\.name,'([^']+)',(\d+)", body, re.I)
        assert mode_match
        for key, order in re.findall(r"\('[^']+','([^']+)',(\d+),'[^']+'\)", rows_match.group("values")):
            if key == policy_key:
                stages[int(order)] = {
                    "skip_if": skip_if, "mode": mode_match.group(1), "mode_value": int(mode_match.group(2))
                }
    return [{"stage_order": order, **stage} for order, stage in sorted(stages.items())]


def policy_approvers(policy_key):
    text = (PACKAGE / "awe_meta_data/30_approver_rule.sql").read_text(encoding="utf-8")
    rows_block = re.search(
        r"FROM \(VALUES(?P<values>.*?)\) AS v\(id,policy_key,stage_order,rule_value\)", text, re.S
    )
    assert rows_block
    result = {}
    for _, key, order, rule_value in re.findall(
        r"\('([^']+)','([^']+)',(\d+),'((?:[^']|'')*)'\)", rows_block.group("values")
    ):
        if key == policy_key:
            result.setdefault(int(order), []).append(json.loads(rule_value.replace("''", "'")))
    return result


def workflow_stages_for(section_id):
    binding = bound_policy(section_id)
    stages = policy_stages(binding["policy_key"])
    pending = [stage for stage in stages if not (stage["skip_if"] is not None
               and _jsonlogic(stage["skip_if"], {}))]
    # AWE creates a task when at least one stage remains; otherwise it approves
    # the request through the all_stages_skipped path.
    return pending
