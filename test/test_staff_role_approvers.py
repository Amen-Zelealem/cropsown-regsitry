"""Staff portal roles approve through the workflow engine.

A Keycloak client role grants nothing in the approval workflow engine (AWE) by itself: AWE assigns a stage's
tasks only to the users its approver rules resolve, and the staff portal shows Approve and Reject only on a task
assigned to the signed-in user. 70_staff_role_approvers.sql adds `role` rules (AWE looks up the role's holders
on the named client when the stage starts) following the OpenG2P registry roles: the validator verifies at
stage 1, the Data Supervisor approves the verified record at stage 2.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEEDS = ROOT / "cropsown-extension/src/openg2p_registry_cropsown_extension/awe_meta_data"
CONFIGURATION = ROOT / "docs/refactor/configuration"
CLIENT = "cropsown-registry-staff-portal"
# The client roles the platform chart registers on the staff portal client.
PLATFORM_ROLES = {"Intake Officer", "Intake Validator", "Data Editor", "Data Validator", "Data Supervisor",
                  "Integration Manager", "Operations Administrator", "Schema Designer", "Integration Specialist",
                  "Reference Data Specialist", "Technical Administrator"}
EXPECTED = {
    "registry.change_request.cropsown.default": ("Data Validator", "Data Supervisor"),
    "registry.change_request.cropsown-farmer.default": ("Data Validator", "Data Supervisor"),
    "registry.change_request.cropsown-farmer.verified-update-skips-review": ("Data Validator", "Data Supervisor"),  # retired
    "registry.intake_form.cropsown.default": ("Intake Validator", "Data Supervisor"),
}


def code(path):
    return "\n".join(line for line in path.read_text().splitlines() if not line.lstrip().startswith("--"))


def seeded_rules():
    rows = re.findall(r"\('([0-9a-f-]{36})','(registry\.[^']+)',(\d),'(\{[^']*\})'\)",
                      code(SEEDS / "70_staff_role_approvers.sql"))
    return [(rule_id, key, int(order), json.loads(value)) for rule_id, key, order, value in rows]


def test_every_policy_stage_gets_its_staff_role():
    rules = seeded_rules()
    found = {}
    for _, key, order, value in rules:
        assert set(value) == {"role", "client"} and value["client"] == CLIENT
        assert value["role"] in PLATFORM_ROLES
        found.setdefault(key, {})[order] = value["role"]
    assert found == {key: {1: first, 2: second} for key, (first, second) in EXPECTED.items()}
    ids = [rule_id for rule_id, *_ in rules]
    assert len(ids) == len(set(ids)) == 8


def test_seeded_policies_exist_and_the_seed_is_insert_only():
    sql = code(SEEDS / "70_staff_role_approvers.sql")
    other = "\n".join(code(p) for p in SEEDS.glob("*.sql") if p.name != "70_staff_role_approvers.sql")
    for key in EXPECTED:
        if key.endswith("verified-update-skips-review"):
            continue  # retired policy: its rows join to nothing and are skipped
        assert f"'{key}',1," in other and f"'{key}',2," in other, key
    assert "'role'" in sql and "'approver',FALSE" in sql
    assert "WHERE NOT EXISTS" in sql and "r.rule_type='role'" in sql and "ON CONFLICT (id) DO NOTHING" in sql
    assert not re.search(r"(?mi)^\s*(UPDATE|DELETE)\b", sql)
    # Rules carry the exact client and role; the stages and the named officer rules are unchanged.
    assert "approval_stage SET" not in sql and "approval_policy SET" not in sql


def test_documented_policies_list_the_role_rules():
    shipped = {p["policy_key"]: p for p in json.loads((CONFIGURATION / "default-awe-policies.json").read_text())}
    for key, roles in EXPECTED.items():
        if key not in shipped:
            continue  # the retired verified-update policy has no documented copy
        for stage, role in zip(shipped[key]["stages"], roles):
            assert {"rule_type": "role", "rule_value": {"role": role, "client": CLIENT},
                    "kind": "approver", "required": False} in stage["rules"], (key, stage["stage_order"])
