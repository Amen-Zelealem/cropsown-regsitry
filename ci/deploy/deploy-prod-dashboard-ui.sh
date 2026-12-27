#!/usr/bin/env bash
# Deliver the Crop dashboard UI to prod (ATI oan-cluster): release cropsown-registry-dashboard, namespace crop. Run by
# ci/deploy/deploy-prod.sh after the registry (whose dashboard API it reads), so only through the gated operator
# actions prod-dry-run / prod-deploy on main:
#
#   KUBECONFIG=<prod kubeconfig> ci/deploy/deploy-prod-dashboard-ui.sh            # install or upgrade, then verify
#   KUBECONFIG=<prod kubeconfig> DRY_RUN=1 ci/deploy/deploy-prod-dashboard-ui.sh  # server dry run, nothing applied
#
# ci/deploy/dashboard-ui-prod.json decides: promoted=false changes nothing on the cluster. Promoted, it needs the
# promoted dashboard API (dashboard_prod.py ui check). Chart: the one staging runs, from oan-helm at a pinned commit,
# checked against its sha256. Values: ci/deploy/prod/cropsown-dashboard.yaml, then the image layer from the pin
# (last). Before Helm changes anything the render is checked: oan-helm's hosts check, with ATI's domain file, both from
# the registry pin's oan-helm commit, and dashboard_prod.py ui check-render (the pinned digest in every container,
# ATI's IAM and Gateway, no default grants). helm upgrade --install --reset-values --atomic: git is the only source of
# the values; the chart's post-upgrade smoke hook makes a real authorized chart call with the dashboard's service
# credentials, so a dashboard that cannot read charts rolls back. ci/dashboard/verify-prod.sh ui then checks what runs.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
source ci/deploy/prod-tools.sh
release=cropsown-registry-dashboard
ns=crop
work=$(mktemp -d "$PWD/.prod-dashboard-ui.XXXXXX")
trap 'rm -rf "$work"' EXIT

echo "== dashboard UI pin"
python3 ci/deploy/dashboard_prod.py ui check | sed 's/^/   /'
if [ "$(python3 ci/deploy/dashboard_prod.py ui promoted)" != true ]; then
  echo "   nothing to deliver; release $release on prod left as it is"
  exit 0
fi
python3 ci/deploy/oan_chart.py check-cluster prod "$KUBECONFIG" --credential "${KUBECONFIG_CREDENTIAL:-prod-crop-kubeconfig}" \
  | sed 's/^/   /'

echo "== chart"
read -r url sha version < <(python3 ci/deploy/dashboard_prod.py ui chart)
chart="$work/$release-$version.tgz"
fetch "$url" "$sha" "$chart"
echo "   $url (sha256 ok)"

echo "== values"
mkdir -p "$work/values" "$work/install"
python3 ci/deploy/dashboard_prod.py ui values "$work/values/image.yaml"
flags=(-f ci/deploy/prod/cropsown-dashboard.yaml -f "$work/values/image.yaml")
echo "   ci/deploy/prod/cropsown-dashboard.yaml"
echo "   ci/deploy/dashboard-ui-prod.json (image)"

echo "== render"
helm template "$release" "$chart" -n "$ns" "${flags[@]}" > "$work/render.yaml"
read -r domain_url domain_sha < <(python3 ci/deploy/oan_chart.py values-files prod | head -1)
case "$domain_url" in */environments/ati/values/domain.yaml) ;; *) echo "STOP: the first prod values file is not domain.yaml" >&2; exit 1 ;; esac
fetch "$domain_url" "$domain_sha" "$work/values/domain.yaml"
read -r check_url check_sha < <(python3 ci/deploy/oan_chart.py hosts-check prod)
fetch "$check_url" "$check_sha" "$work/install/hosts-check.sh"
sh "$work/install/hosts-check.sh" < "$work/render.yaml"
python3 ci/deploy/dashboard_prod.py ui check-render "$work/render.yaml"

if [ "${DRY_RUN:-0}" = 1 ]; then
  echo "== dashboard UI dry run (nothing applied)"
  helm upgrade --install "$release" "$chart" -n "$ns" "${flags[@]}" --reset-values --dry-run=server --hide-secret \
    | awk '/^kind: /{k=$2} /^  name: /{if(k){print k, $2; k=""}}' | sort | uniq -c | sort -k2
  exit 0
fi

echo "== install or upgrade $release ($version)"
helm upgrade --install "$release" "$chart" -n "$ns" "${flags[@]}" --reset-values --atomic --wait --timeout 15m
helm history "$release" -n "$ns" --max 2

echo "== dashboard UI (delivered)"
bash ci/dashboard/verify-prod.sh ui
