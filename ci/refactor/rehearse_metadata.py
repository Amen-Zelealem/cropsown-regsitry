"""Run one registry's metadata source through native DDL in a disposable DB."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import re
import time
import os
import xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

# Test modules that take minutes run first, so the pool finishes with the short ones.
SLOW_FIRST = ()

ROOT = Path(__file__).resolve().parents[2]

def main(domain):
    portable = (ROOT / f"{domain}-extension").is_dir()
    repo = ROOT if portable else ROOT / f"OAN/worktrees/{domain}-registry/develop-refactor"
    probes = ROOT / "ci/refactor" if portable else ROOT / "tools/registry_refactor"
    output = repo / "ci-output/refactor/new-dev"
    output.mkdir(parents=True, exist_ok=True)
    # Every bind-mounted writer uses the host identity; never chown shared
    # repository trees or alter the database container's native user.
    writer_user = ["--user", f"{os.getuid()}:{os.getgid()}"] if hasattr(os, "getuid") else []
    network = "oan-refactor-metadata-" + domain
    database = network + "-db"
    password = os.environ.get("REFACTOR_DB_PASSWORD", "postgres")
    created_network = created_database = False
    network_id = database_id = None
    def run(*args):
        result = subprocess.run(args,capture_output=True,text=True,encoding="utf-8",errors="replace")
        if result.returncode:
            raise RuntimeError((result.stderr or result.stdout)[-3500:])
        return result
    def remove_stale():
        # An aborted build skips the cleanup below and leaves this run's labelled
        # database and network behind; the next build of the same registry would
        # then fail on "already exists". Builds of one registry never overlap, so
        # a same-name leftover carrying our label is safe to remove.
        for kind, name, label in (("container", database, "{{index .Config.Labels \"oan-refactor.disposable\"}}"),
                                  ("network", network, "{{index .Labels \"oan-refactor.disposable\"}}")):
            found = subprocess.run(["docker",kind,"inspect","--format",label,name],capture_output=True,text=True)
            if found.returncode == 0 and found.stdout.strip() == "metadata":
                run("docker","rm","--force","--volumes",name) if kind == "container" else run("docker","network","rm",name)
    remove_stale()
    try:
        network_id = run("docker","network","create","--label","oan-refactor.disposable=metadata",network).stdout.strip()
        created_network = True
        # 1g per test worker: the onboarding tests open up to 24 concurrent sessions against databases holding the full
        # native DDL. At 256m a backend was OOM-killed in the cgroup and the postmaster restarted into crash recovery
        # mid-suite ("Consistent recovery state has not been yet reached"), failing every later test. Connections: 50
        # per worker, above the 24 sessions one module opens.
        workers = max(1, int(os.environ.get("REFACTOR_TEST_WORKERS", "3")))
        database_id = run("docker","run","--detach",f"--memory={workers}g","--name",database,"--network",network,"--label","oan-refactor.disposable=metadata",
            "-e",f"POSTGRES_PASSWORD={password}","-e",f"PGPASSWORD={password}","-e","POSTGRES_DB=refactor_metadata","postgres:15-alpine",
            "-c",f"max_connections={max(100, 50 * workers)}").stdout.strip()
        created_database = True
        def wait_ready(when):
            # Ready means a real query over TCP succeeds three times in a row. pg_isready alone also answers while the
            # entrypoint's socket-only init server runs or while the server is still recovering.
            streak = 0
            deadline = time.monotonic() + 90
            while streak < 3:
                if time.monotonic() > deadline:
                    raise RuntimeError(f"Disposable database not ready {when}:\n" + database_log())
                query = subprocess.run(["docker","exec",database,"psql","-X","-h","127.0.0.1","-U","postgres",
                    "-d","postgres","-tAc","SELECT 1"],capture_output=True,text=True)
                streak = streak + 1 if query.returncode == 0 and query.stdout.strip() == "1" else 0
                time.sleep(0.5)
        def database_log():
            logs = subprocess.run(["docker","logs","--tail","40",database],capture_output=True,text=True,errors="replace")
            return "--- disposable database log (last 40 lines) ---\n" + (logs.stdout + logs.stderr)[-4000:]
        wait_ready("after start")
        def probe(mode):
            result = run("docker","run","--rm",*writer_user,"--memory=768m","--network",network,"--entrypoint","python",
                "-e",f"REFACTOR_DB_PASSWORD={password}",
                "-v",f"{repo.as_posix()}:/work","-v",f"{probes.as_posix()}:/probe:ro",
                os.environ.get("OAN_REFACTOR_TEST_IMAGE","oan/farmer-reference-tests:rc557"),"/probe/metadata_probe.py","/work",domain,mode)
            print(result.stdout.splitlines()[-1],flush=True)
        probe("ddl")
        package = repo / f"{domain}-extension/src/openg2p_registry_{domain}_extension"
        files = sorted((package / "meta_data").rglob("*.sql"))
        steps = []
        for attempt in (1,2):
            for path in files:
                # Use native psql parsing/autocommit/ON_ERROR_STOP behavior,
                # preserving literal percent signs and DO/dollar-quoted blocks.
                raw = path.read_bytes()
                result = subprocess.run(["docker","exec","-i",database,"psql","-X","-U","postgres",
                    "-d","refactor_metadata","-v","ON_ERROR_STOP=0","-v","VERBOSITY=sqlstate"],
                    input=raw,capture_output=True)
                errors = re.findall(rb"ERROR:\s+([0-9A-Z]{5})",result.stderr)
                steps.append({"pass":attempt,"path":path.relative_to(repo).as_posix(),
                    "sha256":hashlib.sha256(raw).hexdigest(),"sqlstate_errors":[code.decode() for code in errors],
                    "psql_exit_code":result.returncode})
            probe(str(attempt))
        # Run the complete extension suite against this owned disposable DB server, never an environment DB.
        # Package initialization aliases ORM modules, so each test module runs in a fresh process (its own container),
        # and some ledger fixtures reset their own public test tables, so each module has its own database. Nothing is
        # shared between two modules but the server, so REFACTOR_TEST_WORKERS (default 3) modules run at a time; 1 runs
        # them one after another as before. Reports are combined in name order whatever the finishing order.
        modules = sorted((repo/f"{domain}-extension/tests").glob("test_*.py"))
        def run_module(item):
            module_index, test_module = item
            report = test_module.stem + ".xml"
            # Ledger fixtures drop only their own tables/types. Keep them away
            # from native seeded metadata and from other modules' public DDL.
            # These databases live solely in the exact owned container and are
            # removed with it; no environment/database connection is accepted.
            module_database = f"extension_test_{module_index:03d}"
            wait_ready("before " + test_module.name)
            run("docker","exec",database,"psql","-X","-U","postgres","-d","postgres",
                "-v","ON_ERROR_STOP=1","-c",f"CREATE DATABASE {module_database}")
            try:
                result = run("docker","run","--rm",*writer_user,"--memory=768m","--network",network,"--entrypoint","python",
                    "-v",f"{repo.as_posix()}:/work","-w","/work",
                    "-e",f"REGISTRY_EXTENSION_MODULE=openg2p_registry_{domain}_extension",
                    "-e",f"PYTHONPATH=/work/{domain}-extension/src:/work/{domain}-extension/tests",
                    "-e",f"FARMER_TEST_DATABASE_URL=postgresql+asyncpg://postgres:{password}@{database}/{module_database}",
                    os.environ.get("OAN_REFACTOR_TEST_IMAGE","oan/farmer-reference-tests:rc557"),
                    "-m","pytest","-q","-p","no:cacheprovider",f"{domain}-extension/tests/{test_module.name}",
                    f"--junitxml=/work/ci-output/refactor/new-dev/{report}")
            except RuntimeError as error:
                # Show whether the database itself failed (an OOM kill reads "terminated by signal 9: Killed").
                raise RuntimeError(f"{test_module.name}: {error}\n{database_log()}") from None
            print(test_module.name + ": " + result.stdout.splitlines()[-1],flush=True)
            return report
        order = sorted(enumerate(modules), key=lambda item: (item[1].name not in SLOW_FIRST, item[0]))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            reports = dict(zip((test_module for _, test_module in order), pool.map(run_module, order)))
        combined = ET.Element("testsuites")
        for test_module in modules:
            module_result = ET.parse(output/reports[test_module]).getroot()
            for suite in module_result if module_result.tag == "testsuites" else [module_result]:
                combined.append(suite)
        ET.ElementTree(combined).write(output/"full-extension.xml",encoding="utf-8",xml_declaration=True)
        cases = list(combined.iter("testcase"))
        failures = [case for case in cases if case.find("failure") is not None or case.find("error") is not None]
        if failures:
            raise RuntimeError("Full native extension suite reported failed/error testcases")
        popup = [case for case in cases if "test_popup_identity_metadata" in case.get("classname", "")]
        if any(case.find("skipped") is not None for case in cases):
            raise RuntimeError("The native extension suite must run without skips")
        if len(popup) != 4 or any(case.find("skipped") is not None for case in popup):
            raise RuntimeError("All four popup metadata regressions must execute")
        print(json.dumps({"registry":domain,"full_extension_testcases":len(cases)}),flush=True)
        output = repo / "ci-output/refactor/new-dev"
        first = json.loads((output / "target-pass-1.json").read_text(encoding="utf-8"))
        second = json.loads((output / "target-pass-2.json").read_text(encoding="utf-8"))
        proof = {"registry":domain,"native_psql_semantics":True,"steps":steps,
                 "repeat_metadata_identical":first["metadata"] == second["metadata"],
                 "existing_environment_modified":False,"disposable_database_removed":True}
        (output / "seed-rehearsal.json").write_bytes((json.dumps(proof,indent=2)+"\n").encode("utf-8"))
        print(json.dumps({"registry":domain,"repeat_metadata_identical":proof["repeat_metadata_identical"],
            "files_with_errors":len([step for step in steps if step["sqlstate_errors"]])}),flush=True)
        if not proof["repeat_metadata_identical"] or any(step["sqlstate_errors"] or step["psql_exit_code"] for step in steps):
            raise RuntimeError("Metadata rehearsal failed: SQL errors or non-identical repeated configuration; inspect seed-rehearsal.json")
    finally:
        if created_database:
            owned = run("docker","inspect","--format",'{{.Id}} {{index .Config.Labels "oan-refactor.disposable"}}',database).stdout.strip()
            if owned != database_id + " metadata":
                raise RuntimeError("Disposable database identity changed; refusing cleanup")
            run("docker","rm","--force","--volumes",database)
        if created_network:
            owned = run("docker","network","inspect","--format",'{{.Id}} {{index .Labels "oan-refactor.disposable"}}',network).stdout.strip()
            if owned != network_id + " metadata":
                raise RuntimeError("Disposable network identity changed; refusing cleanup")
            run("docker","network","rm",network)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("domain",choices=("cropsown","livestock"))
    args=parser.parse_args()
    main(args.domain)
