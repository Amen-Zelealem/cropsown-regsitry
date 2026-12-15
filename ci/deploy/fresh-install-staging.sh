#!/usr/bin/env bash
# Staging only: start the Crop registry again on empty databases.
#
# This repository has no database upgrade code, so a database made by an earlier release has to be
# recreated. The release is uninstalled and its two databases are renamed to <name>_bak_<time>; the
# deploy that follows installs the chart as a first deploy does. Nothing is dropped: to go back,
# uninstall, rename the databases back and redeploy the earlier release. Commons, the connector and the
# dashboard releases and the secrets the chart keeps are not touched.
#
# Database names: REGISTRY_DB defaults to cropsown_registry; IDGEN_DB defaults to the DB_NAME of the
# release's id-generator Deployment. Either can be set in the environment.
#
# Run by the staging pipeline when FRESH_INSTALL is ticked. KUBECONFIG is bound by Jenkins.
set -euo pipefail
: "${KUBECONFIG:?Jenkins must bind staging-rke2-kubeconfig}"
NAMESPACE=crop
RELEASE=cropsown-registry
REGISTRY_DB="${REGISTRY_DB:-cropsown_registry}"
STAMP=$(date -u +%Y%m%d%H%M%S)
POD=fresh-install-$STAMP

if ! helm status "$RELEASE" -n "$NAMESPACE" > /dev/null 2>&1; then
  echo "$RELEASE is not installed; the deploy that follows installs it."
  exit 0
fi

# The ID-generator database is the one the release uses: DB_NAME on its id-generator container.
IDGEN_DB="${IDGEN_DB:-$(kubectl get deployment -n "$NAMESPACE" "$RELEASE-id-generator" \
  -o jsonpath='{.spec.template.spec.containers[?(@.name=="id-generator")].env[?(@.name=="DB_NAME")].value}' 2> /dev/null || true)}"
[ -n "$IDGEN_DB" ] || {
  echo "Cannot tell the ID-generator database: Deployment $RELEASE-id-generator has no DB_NAME on its id-generator container. Set IDGEN_DB; nothing was changed." >&2
  exit 1
}
DATABASES=("$REGISTRY_DB" "$IDGEN_DB")

trap 'kubectl delete pod -n "$NAMESPACE" "$POD" --ignore-not-found --wait=false > /dev/null 2>&1 || true' EXIT
kubectl apply -f - <<POD
apiVersion: v1
kind: Pod
metadata:
  name: $POD
  namespace: $NAMESPACE
spec:
  restartPolicy: Never
  activeDeadlineSeconds: 1800
  containers:
    - name: postgres
      image: docker.io/openg2p/postgresql:16.4.0-debian-12-r14
      command: ["sleep", "1800"]
      env:
        - name: PGHOST
          value: commons-postgresql.commons.svc.cluster.local
        - name: PGUSER
          value: postgres
        - name: PGPASSWORD
          valueFrom:
            secretKeyRef:
              name: commons-postgresql
              key: postgres-password
POD
kubectl wait -n "$NAMESPACE" --for=condition=Ready "pod/$POD" --timeout=300s > /dev/null
sql() { kubectl exec -n "$NAMESPACE" "$POD" -- psql -X -At -v ON_ERROR_STOP=1 -d postgres -c "$1"; }

# Both databases must be there before anything is removed.
for name in "${DATABASES[@]}"; do
  [ "$(sql "SELECT count(*) FROM pg_database WHERE datname = '$name'")" = 1 ] || { echo "no database $name; nothing was changed" >&2; exit 1; }
done

helm uninstall "$RELEASE" -n "$NAMESPACE" --wait --timeout 15m
for name in "${DATABASES[@]}"; do
  sql "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '$name' AND pid <> pg_backend_pid()" > /dev/null
  sql "ALTER DATABASE \"$name\" RENAME TO \"${name}_bak_$STAMP\""
  echo "kept $name as ${name}_bak_$STAMP"
done
