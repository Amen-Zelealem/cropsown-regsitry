#!/usr/bin/env bash
# Offline check of the database names and the archive step in ci/deploy/fresh-install-crop-dev.sh and
# ci/deploy/fresh-install-staging.sh. kubectl, helm, ssh and the
# PostgreSQL tools are stubs, so nothing touches a cluster. It checks that the ID-generator database is
# read from the id-generator container of the release's Deployment (or taken from IDGEN_DB), that the
# script stops before the Job when no name is known, that a failed Job is reported at once instead of
# after a wait, and that the Job finds both databases before it dumps either one and says which is
# missing. The staging script must read the same name and stop before it uninstalls or renames anything
# when a database is missing.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
script=$PWD/ci/deploy/fresh-install-crop-dev.sh
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
mkdir "$dir/bin"
for tool in helm ssh python3 pg_restore; do printf '#!/usr/bin/env bash\necho "$(basename "$0") $*" >> "$STUB_DIR/calls"\nexit 0\n' > "$dir/bin/$tool"; done
# The archive Job is never run here: its pod never reports READY, and the first sleep ends the script.
printf '#!/usr/bin/env bash\necho slept >> "$STUB_DIR/sleeps"\nexit 99\n' > "$dir/bin/sleep"
cat > "$dir/bin/kubectl" <<'STUB'
#!/usr/bin/env bash
case "$1" in
  get)
    case "$2" in
      deployment) # only the id-generator container's DB_NAME counts
        [[ "$*" == *'containers[?(@.name=="id-generator")]'* && -n "${STUB_DEPLOYMENT_DB:-}" ]] && printf '%s' "$STUB_DEPLOYMENT_DB" ;;
      job) [[ -n "${STUB_JOB_FAILED:-}" ]] && printf True ;;
    esac ;;
  apply) cat > "$STUB_DIR/job.yaml" ;;
  logs) echo 'job log' ;;
  exec) # the staging script's psql; for the dev script the Job's READY file is never there
    if [[ "$*" == *psql* ]]; then
      if [[ "$*" == *"count(*) FROM pg_database"* ]]; then
        n=0
        for db in $STUB_DATABASES; do [[ "$*" == *"datname = '$db'"* ]] && n=1; done
        echo $n
      else
        echo "$*" >> "$STUB_DIR/sql"
      fi
    else
      exit 1
    fi ;;
esac
exit 0
STUB
cat > "$dir/bin/psql" <<'STUB'
#!/usr/bin/env bash
for db in $STUB_DATABASES; do
  if [[ "$*" == *"datname = '$db'"* ]]; then echo 1; fi
done
exit 0
STUB
printf '#!/usr/bin/env bash\necho "$*" >> "$STUB_DIR/dumps"; touch "${@: -1}"\n' > "$dir/bin/pg_dump"
chmod +x "$dir"/bin/*
export PGHOST=postgres.test STUB_DIR=$dir PATH="$dir/bin:$PATH" KUBECONFIG=unused AWS_ACCOUNT_ID=000000000000 BACKUP_SSH_KEY=unused

fail() { echo "FAIL: $*" >&2; exit 1; }

# Runs the install script up to the Job, leaving the applied manifest in $dir/job.yaml.
apply_job() {
  rm -f "$dir/job.yaml" "$dir/dumps" "$dir/sleeps"
  bash "$script" test-tag > "$dir/out" 2>&1 || true
}
# Runs the script the Job would run, against the databases in STUB_DATABASES.
run_job() {
  local pod=$dir/pod
  rm -rf "$pod" "$dir/dumps"
  mkdir "$pod"
  touch "$pod/DONE"
  sed -n '/^ *- |$/,$p' "$dir/job.yaml" | sed 1d | sed -e 's/^ \{14\}//' -e "s#^cd /tmp#cd $pod#" > "$dir/job.sh"
  bash "$dir/job.sh" > "$dir/job.out" 2>&1
}

# The name comes from the Deployment.
export STUB_DEPLOYMENT_DB=cropsown_registry_idgen
apply_job
grep -q 'value: "cropsown_registry_idgen"' "$dir/job.yaml" || fail 'IDGEN_DB was not read from the Deployment'
! grep -q cropsown_registry_idgenerator "$dir/job.yaml" || fail 'a stale database name is back'

# IDGEN_DB overrides the Deployment, and REGISTRY_DB can be overridden too.
IDGEN_DB=other_idgen REGISTRY_DB=other_registry apply_job
grep -q 'value: "other_idgen"' "$dir/job.yaml" || fail 'IDGEN_DB override ignored'
grep -q 'value: "other_registry"' "$dir/job.yaml" || fail 'REGISTRY_DB override ignored'

# No name anywhere: stop before the Job, say what to set.
STUB_DEPLOYMENT_DB= apply_job
[[ ! -e "$dir/job.yaml" ]] || fail 'a Job was applied without an ID-generator database name'
grep -q 'Set IDGEN_DB' "$dir/out" || fail 'no clear message when the name is unknown'

# A Job that fails is reported at once: no waiting, the log is shown, nothing is changed.
STUB_JOB_FAILED=1 apply_job
[[ ! -e "$dir/sleeps" ]] || fail 'the script waited although the Job had failed'
grep -q 'job log' "$dir/out" || fail 'the failed Job log was not shown'
grep -q 'Database archive failed; nothing was changed' "$dir/out" || fail 'no clear message when the Job fails'

# Both databases exist: both are dumped.
apply_job
REGISTRY_DB=cropsown_registry IDGEN_DB=cropsown_registry_idgen STUB_DATABASES='cropsown_registry cropsown_registry_idgen' run_job || { cat "$dir/job.out" >&2; fail 'the Job failed with both databases present'; }
[[ $(grep -c . "$dir/dumps") -eq 2 ]] || fail 'both databases should be dumped'

# One missing: nothing is dumped and the message names it.
for missing in cropsown_registry cropsown_registry_idgen; do
  present=cropsown_registry
  [[ $missing == cropsown_registry ]] && present=cropsown_registry_idgen
  if REGISTRY_DB=cropsown_registry IDGEN_DB=cropsown_registry_idgen STUB_DATABASES=$present run_job; then
    fail "the Job should fail when $missing is missing"
  fi
  [[ ! -e "$dir/dumps" ]] || fail "$missing missing: a database was dumped anyway"
  grep -q "Database $missing does not exist" "$dir/job.out" || fail "no clear message for missing $missing"
done

# Staging: the name is read the same way, and a missing database stops it before anything is changed.
staging=$PWD/ci/deploy/fresh-install-staging.sh
run_staging() {
  rm -f "$dir/calls" "$dir/sql"
  bash "$staging" > "$dir/out" 2>&1
}
STUB_DATABASES='cropsown_registry cropsown_registry_idgen' run_staging || { cat "$dir/out" >&2; fail 'staging failed with both databases present'; }
grep -q 'RENAME TO "cropsown_registry_idgen_bak_' "$dir/sql" || fail 'staging did not keep the ID-generator database the Deployment names'
! grep -q cropsown_registry_idgenerator "$dir/sql" || fail 'staging used a stale database name'
IDGEN_DB=other_idgen STUB_DATABASES='cropsown_registry other_idgen' run_staging || fail 'staging ignored IDGEN_DB'
grep -q 'RENAME TO "other_idgen_bak_' "$dir/sql" || fail 'staging IDGEN_DB override ignored'
STUB_DEPLOYMENT_DB= STUB_DATABASES='cropsown_registry' run_staging && fail 'staging ran without an ID-generator database name'
grep -q 'Set IDGEN_DB' "$dir/out" || fail 'staging gave no clear message when the name is unknown'
for missing in cropsown_registry cropsown_registry_idgen; do
  present=cropsown_registry
  [[ $missing == cropsown_registry ]] && present=cropsown_registry_idgen
  STUB_DATABASES=$present run_staging && fail "staging should stop when $missing is missing"
  ! grep -q 'helm uninstall' "$dir/calls" || fail "$missing missing: the release was uninstalled anyway"
  [[ ! -e "$dir/sql" ]] || fail "$missing missing: a database was changed anyway"
  grep -q "no database $missing" "$dir/out" || fail "no clear message for missing $missing"
done
echo 'fresh-install archive checks passed'
