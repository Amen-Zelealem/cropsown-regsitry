"""Validate an isolated source port without running a registry or touching data."""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path


def verify(repo: Path, domain: str) -> dict:
    source = repo / f"{domain}-extension/src/openg2p_registry_{domain}_extension"
    status = json.loads((repo / "docs/refactor/STATUS.json").read_text(encoding="utf-8"))
    errors = []
    assert status["promotion_ready"] is True
    assert status["blockers"]
    count = 0
    for path in source.rglob("*.py"):
        body = path.read_text(encoding="utf-8-sig")
        tree = ast.parse(body, filename=str(path))
        count += 1
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Attribute) and isinstance(node.value, (ast.Name, ast.Lambda)):
                        owner = ast.unparse(target.value)
                        if owner.startswith("G2P") and ("Service" in owner or "Worker" in owner):
                            errors.append(f"{path}:{node.lineno}: runtime method replacement")
        # The package __init__ may install the platform-alias finder (one module
        # object per submodule under both import names); nothing else may hook imports.
        alias_finder = path == source / "__init__.py" and "_PlatformAliasFinder" in body
        if ("sys.meta_path" in body and not alias_finder) or "setup_intake_hooks" in body or "from .worker_hooks" in body:
            errors.append(f"{path}: legacy import/worker patch")
        if "db_engine_master_data" in body or "SELECT display_name FROM g2p_geo_level_values" in body:
            errors.append(f"{path}: direct Master Data database read")
    for role in ("staff-api", "partner-api", "celery"):
        text = (repo / f"docker/{role}/Dockerfile").read_text(encoding="utf-8")
        if f"ENV REGISTRY_EXTENSION_MODULE=openg2p_registry_{domain}_extension" not in text:
            errors.append(f"{role}: wrong extension module")
        if re.search(r"core-patches|site-packages|COPY.*patch|apply_patches", text):
            errors.append(f"{role}: platform patch")
    pins = set()
    for path in (repo / "docker").glob("*/Dockerfile"):
        pin = re.search(r"^ARG RP_VERSION=(\S+)", path.read_text(encoding="utf-8"), re.M)
        if pin:
            pins.add(pin[1])
    profile = json.loads((repo / "ci/deploy/oan-chart.json").read_text(encoding="utf-8"))
    pin = profile["registry"]
    pins.add(pin["platformVersion"])
    if not re.fullmatch(r"https://raw\.githubusercontent\.com/Centre-for-Open-Societal-Systems/oan-helm/[0-9a-f]{40}/repository/",pin["repository"]):
        errors.append("central chart commit is not immutable")
    # The registry chart is promotion-ready since oan-helm 1.0.0-dev.17 (the
    # Farmer reference was proven end to end). The dashboard chart 0.1.2 has run on
    # staging since 17 November 2026, so New Dev deploys it too.
    if pin["promotionReady"] is not True or profile["dashboard"]["promotionReady"] is not True:
        errors.append("chart pins do not match the accepted promotion state")
    for name in ("openg2p-connector-service", "openg2p-connector-ui"):
        if any((repo / name).rglob("Chart.yaml")) or (repo / name / "Dockerfile").exists():
            errors.append("retired vendored source remains: " + name)
    if pins != {"1.2.2-rc.614"}:
        errors.append(f"split platform pins: {pins}")
    if (repo / "farmer-extension").exists():
        errors.append("upstream Farmer example package remains")
    if any((repo / f"docker/{role}/core-patches").exists() for role in ("staff-api", "partner-api", "celery")):
        errors.append("platform patches remain")
    if any((repo / "docker/staff-ui").rglob("patch-*.js")):
        errors.append("compiled UI patches remain")
    factory = source / "register_domain/factory"
    # The ingest worker imports this module to run the post-ingest hook; only the
    # domain service resolver belongs here (no id generator factory).
    if factory.exists() and {path.name for path in factory.iterdir() if path.suffix == ".py"} != {
            "__init__.py", "g2p_register_domain_factory.py"}:
        errors.append("domain factory holds more than the domain service resolver")
    if (source / "register_domain/controllers/g2p_animal_bulk_import_controller.py").exists():
        errors.append("custom bulk import remains")
    awe = source / "awe_meta_data"
    if awe.exists():
        # 40_callback_secret.sql.tpl is the platform seed's own template: the
        # image replaces awe_meta_data, so without it AWE has no callback_secret
        # row for this release and every finalize fails (AWE-ERR-006).
        # 50_either_officer_or_admin.sql moves stages seeded before 28 Oct 2026
        # to any-n/1 in place (reviewed: test/test_default_approvals.py).
        # 60_verified_update_skips_review.sql is the optional Farmer-reference policy that
        # skips review for verified UPDATEs; no binding uses it by default
        # (reviewed: test/test_verified_update_policy.py).
        # 70_staff_role_approvers.sql adds the staff portal role rules: validator at stage 1,
        # Data Supervisor at stage 2 (reviewed: test/test_staff_role_approvers.py).
        supported = {"10_approval_policy.sql", "20_approval_stage.sql", "30_approver_rule.sql", "40_callback_secret.sql.tpl",
                     "50_either_officer_or_admin.sql", "60_verified_update_skips_review.sql", "70_staff_role_approvers.sql"}
        files = {path.name for path in awe.iterdir() if path.is_file()}
        if files != supported:
            errors.append("Unreviewed or legacy approval seed files remain")
        else:
            stage = (awe / "20_approval_stage.sql").read_text(encoding="utf-8")
            rule = (awe / "30_approver_rule.sql").read_text(encoding="utf-8")
            # Since 28 Oct 2026 each stage completes on one decision (any-n, 1)
            # from the named officer or admin; the stages stay sequential user
            # stages with on_empty=block.
            if ("'block'" not in stage or "'any-n',1," not in stage or "'all'" in stage or "'user'" not in rule
                    or "alex.carter" not in rule or "nina.patel" not in rule or '"admin"' not in rule
                    or "geo_woreda_approver_ids" in rule):
                errors.append("OpenG2P default approvals must use sequential any-n/1 block user stages (named officer or admin)")
    seed = (repo / "docker/db-seed/Dockerfile").read_text(encoding="utf-8")
    if 'ENTRYPOINT ["/seed/entrypoint.sh"]' not in seed or "preflight" in seed:
        errors.append("seed image must run the native seed entrypoint")
    if not re.fullmatch(r"[0-9a-f]{64}",pin["sha256"]):
        errors.append("missing immutable central chart checksum")
    # No branch-specific auto-deployment may be introduced by curation.
    jenkins = (repo / "Jenkinsfile").read_text(encoding="utf-8")
    if "branch 'develop-refactor'" in jenkins or 'branch "develop-refactor"' in jenkins:
        errors.append("refactor deploy enabled")
    if errors:
        raise ValueError("\n".join(errors))
    return {"domain": domain, "python_files_parsed": count, "platform_pins": sorted(pins), "promotion_ready": True, "source_checks": "PASS"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path)
    parser.add_argument("domain", choices=("cropsown", "livestock"))
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.repo.resolve(), args.domain), indent=2))
    except (ValueError, AssertionError) as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)
