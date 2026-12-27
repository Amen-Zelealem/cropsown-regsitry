"""Guard: the AWE policy keys join across the registry database and the AWE database.

An approval is routed by policy_key across two databases seeded by different files:
  * registry: g2p_registry_awe_policy_configurations binds a register, intake form or section to a policy_key
    (meta_data/register-metadata/zzz_default_approval_awe.sql and zzz_farmer_reference_awe.sql; the reset in
    zzzzzzzzz_default_binding_reset.sql re-keys older rows to the same defaults)
  * AWE: approval_policy, approval_stage and approver_rule (awe_meta_data/)
Nothing checks the join at runtime: a binding to a key the AWE does not have leaves the change request or intake
without an approval, and the stage and rule seeds insert through a JOIN on policy_key and stage_order, so a
mistyped key or order inserts nothing. test_default_approvals.py checks the shape of each policy; this checks
that the two sides meet.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cropsown-extension/tests"))
import seed_rows  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "cropsown-extension/src/openg2p_registry_cropsown_extension"
META = EXT / "meta_data"
AWE = EXT / "awe_meta_data"
VALUE = r"(?:'([^']*)'|NULL)"


def rows(paths, table):
    """The VALUES text of every INSERT INTO table in paths. A statement ends at a semicolon that ends a line."""
    for path in paths:
        for match in re.finditer(rf'INSERT\s+INTO\s+(?:"?public"?\.)?"?{table}"?[\s(](.*?);[ \t]*$',
                                 path.read_text(), re.S | re.I | re.M):
            yield match.group(1)


def bindings():
    """{config id: (scope, register id, intake form id, section id, policy type, policy key)} as seeded."""
    columns = ("policy_scope", "register_id", "intake_form_id", "section_id", "policy_type", "policy_key")
    return {r["awe_policy_config_id"]: tuple(r[c] or "" for c in columns)
            for r in seed_rows.rows("g2p_registry_awe_policy_configurations")}


def test_registry_bindings_join_the_awe_policies():
    registers = {r["register_id"] for r in seed_rows.rows("g2p_register_definitions")}
    forms = {r["form_id"]: r["register_id"] for r in seed_rows.rows("g2p_intake_form_definitions")}
    sections = {(r["register_id"], r["section_id"]) for r in seed_rows.rows("g2p_register_sections")}
    awe = sorted(AWE.glob("*.sql"))
    policies = {key: (status, artifact) for values in rows(awe, "approval_policy") for key, status, artifact in
                re.findall(r"\('[0-9a-f-]+','([^']+)',\d+,'[^']*',(?:'[^']*'|NULL),'([a-z]+)','([^']+)'", values)}
    stages = {(key, order) for values in rows(awe, "approval_stage")
              for key, order in re.findall(r"\('[0-9a-f-]+','([^']+)',(\d+),'[^'{][^']*'\)", values)}
    rules = {(key, order) for values in rows(awe, "approver_rule")
             for key, order in re.findall(r"\('[0-9a-f-]+','([^']+)',(\d+),'\{", values)}
    bound = bindings()
    assert len(registers) == 10 and len(forms) >= 4 and len(bound) >= 7
    assert len(policies) == 5 and stages and rules

    problems = []
    for config_id, (scope, register, form, section, policy_type, key) in sorted(bound.items()):
        if register not in registers:
            problems.append((config_id, "unknown register", register))
        if scope == "INTAKE_FORM" and forms.get(form) != register:
            problems.append((config_id, "intake form not of this register", form))
        if scope == "SECTION" and (register, section) not in sections:
            problems.append((config_id, "section not of this register", section))
        if key not in policies:
            problems.append((config_id, "no AWE policy", key))
        elif policies[key] != ("active", policy_type):
            problems.append((config_id, "policy not active or of another artifact type", key, policies[key]))
        elif not any(k == key for k, _ in stages):
            problems.append((config_id, "policy has no stage", key))
    problems += [("stage", "no AWE policy", key) for key, _ in stages if key not in policies]
    problems += [("rule", "no such stage", key, order) for key, order in rules
                 if (key, order) not in stages]
    problems += [("stage", "no approver rule", key, order) for key, order in stages if (key, order) not in rules]
    assert not problems, problems


def test_every_intake_form_resolves_to_an_intake_policy():
    """The platform resolves an intake form's policy as its own binding, else the register's intake binding.

    An intake form with neither is saved with no approval task and can never be approved, because direct
    approval is closed. The register-level row covers a form added after this seed.
    """
    bound = list(bindings().values())
    forms = {r["form_id"]: r["register_id"] for r in seed_rows.rows("g2p_intake_form_definitions")}
    own = {form for scope, _, form, _, policy_type, _ in bound
           if scope == "INTAKE_FORM" and policy_type == "registry.intake_form"}
    fallback = {register for scope, register, _, _, policy_type, _ in bound
                if scope == "REGISTER" and policy_type == "registry.intake_form"}
    unbound = sorted(form for form, register in forms.items() if form not in own and register not in fallback)
    assert not unbound, f"intake forms with no approval policy: {unbound}"
    crop_register = "6b06a95a-9a6c-5a33-a33d-c1625716c59c"
    assert crop_register in fallback, "the crop register needs a register-level intake policy"
