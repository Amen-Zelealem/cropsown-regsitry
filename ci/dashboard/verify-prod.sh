#!/usr/bin/env bash
# After prod-deploy: prove prod runs the dashboard image its pin names, and that it answers as prod should.
#
#   ci/dashboard/verify-prod.sh api    # after the registry upgrade (ci/deploy/deploy-prod.sh)
#   ci/dashboard/verify-prod.sh ui     # after the UI release upgrade (ci/deploy/deploy-prod-dashboard-ui.sh)
#
# A promoted pin: the Deployment rolled out, its image is the pinned one, and every ready pod pulled the pinned digest
# (imageID), so a node cache or a mutable tag cannot stand in for it. Always (the API runs on prod either way), in the
# pod and through its ClusterIP Service:
#   api  /health 200 (it queries the registry database) and an anonymous chart call 401 (authentication fails closed);
#   ui   /api/health 200, an anonymous API call 401 and an anonymous page redirected to the IAM login, asked as the
#        public host would be (x-forwarded-host). The authorized chart call is the UI chart's smoke hook, inside the
#        --atomic upgrade.
#   ui with a pin that is not promoted: nothing to verify.
#
# Env: KUBECONFIG (prod). Fails the build on any difference; nothing rolls back here (docs/operations/dashboard-production.md).
set -euo pipefail
kind=${1:?api or ui}
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
source ci/deploy/prod-tools.sh
ns=crop
work=$(mktemp -d "$PWD/.dashboard-verify.XXXXXX")
trap 'rm -rf "$work"' EXIT
promoted=$(python3 ci/deploy/dashboard_prod.py "$kind" promoted)
case "$kind" in
  api) name=cropsown-registry-dashboard-api container=dashboard-api ;;
  ui)  name=cropsown-registry-dashboard container=dashboard
       [ "$promoted" = true ] || { echo "   dashboard UI not promoted: nothing delivered, nothing to verify"; exit 0; } ;;
  *)   echo "STOP: api or ui" >&2; exit 1 ;;
esac

kubectl -n "$ns" rollout status "deployment/$name" --timeout=5m
kubectl -n "$ns" get deployment "$name" -o json > "$work/deployment.json"
kubectl -n "$ns" get pods -l "$(python3 ci/deploy/dashboard_prod.py "$kind" labels)" -o json > "$work/pods.json"
python3 ci/deploy/dashboard_prod.py "$kind" check-live "$work/deployment.json" "$work/pods.json"

if [ "$kind" = api ]; then
  # The image has python and no curl.
  kubectl -n "$ns" exec "deployment/$name" -c "$container" -- python -c '
import sys, urllib.request, urllib.error
def status(url):
    try:
        return urllib.request.urlopen(url, timeout=10).status
    except urllib.error.HTTPError as error:
        return error.code
failed = False
for base in ("http://127.0.0.1:8000", "http://'"$name.$ns"'.svc.cluster.local"):
    health, anonymous = status(base + "/health"), status(base + "/api/v1/charts/cropKpis")
    ok = health == 200 and anonymous == 401
    failed |= not ok
    print("   %s /health %s, anonymous chart %s %s" % (base, health, anonymous, "ok" if ok else "WRONG (want 200, 401)"))
sys.exit(1 if failed else 0)
'
  echo "PASS: dashboard API on prod as pinned, healthy and closed to anonymous callers"
  exit 0
fi

host=$(python3 -c "import sys, yaml; print(yaml.safe_load(open(sys.argv[1]))['host'])" ci/deploy/prod/cropsown-dashboard.yaml)
# The image has node and no curl.
kubectl -n "$ns" exec "deployment/$name" -c "$container" -- node -e '
const [host, name, ns] = process.argv.slice(1)
const ask = (url) => fetch(url, { redirect: "manual", headers: { "x-forwarded-host": host, "x-forwarded-proto": "https" } })
;(async () => {
  let failed = false
  for (const base of ["http://127.0.0.1:3000", `http://${name}.${ns}.svc.cluster.local`]) {
    const health = (await ask(base + "/api/health")).status
    const api = (await ask(base + "/api/cropKpis")).status
    const page = await ask(base + "/")
    const location = page.headers.get("location") || ""
    const ok = health === 200 && api === 401 && page.status >= 300 && page.status < 400 && location.includes("/api/auth/login")
    failed ||= !ok
    console.log(`   ${base} /api/health ${health}, anonymous API ${api}, anonymous page ${page.status} -> ${location} ${ok ? "ok" : "WRONG (want 200, 401, login redirect)"}`)
  }
  process.exit(failed ? 1 : 0)
})().catch((error) => { console.error(error); process.exit(1) })
' "$host" "$name" "$ns"
echo "PASS: dashboard UI on prod as pinned, healthy and closed to anonymous visitors"
