#!/usr/bin/env bash
# Promote the Crop dashboard image UAT runs to an immutable `main` image for prod, and propose the prod pin.
#
#   ci/dashboard/promote-main.sh api   # cropsown-registry-dashboard-api main -> ci/deploy/dashboard-api-prod.json
#   ci/dashboard/promote-main.sh ui    # oan_cropsown_dashboard main          -> ci/deploy/dashboard-ui-prod.json
#
# Run by the operator actions dashboard-api-promote-main / dashboard-ui-promote-main (ci/pipelines/dashboard-promote.groovy)
# on an oan-ci-deploy agent with the staging kubeconfig and ECR credentials. Read-only on the cluster; in ECR it only
# adds one immutable tag. Nothing is built: prod gets the exact bytes UAT ran.
#
#   1. UAT image: the image of the component's Deployment in staging (namespace crop) and the digest every ready pod
#      pulled. They must agree, so the digest is what UAT really runs, not what a values file says.
#   2. Provenance: the image's org.opencontainers.image.revision label. Its git tree must equal the tree of the
#      repository's main head. main changes only by a staging -> main merge commit (that repository's
#      ci/check_promotion.sh holds main to it), so equal trees mean main holds exactly the code UAT tested; any other
#      change to main stops here. An image without the label stops.
#   3. Copy: eoan/cropsown-registry/dashboard-<api|ui>:main-<main commit 12>, same digest. Same repository: ECR
#      put-image of the identical manifest. Another repository (oan/..., openg2p/...): docker buildx imagetools create,
#      then the digest is checked; a copy with another digest stops. An existing tag must already hold that digest.
#   4. Writes promotion/dashboard-<api|ui>-prod.json (archived by Jenkins). Commit it as ci/deploy/dashboard-<kind>-prod.json
#      through the usual pull requests; prod-dry-run and prod-deploy then deliver it.
#
# Env: KUBECONFIG (staging), AWS credentials, ECR_REGISTRY (<account>.dkr.ecr.ap-south-1.amazonaws.com).
set -euo pipefail
kind=${1:?api or ui}
: "${KUBECONFIG:?bind the staging kubeconfig}"
: "${ECR_REGISTRY:?set the ECR registry}"
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
export AWS_REGION=${AWS_REGION:-ap-south-1}
case "$kind" in
  api) source=https://github.com/Centre-for-Open-Societal-Systems/cropsown-registry-dashboard-api.git
       name=cropsown-registry-dashboard-api container=dashboard-api ;;
  ui)  source=https://github.com/Centre-for-Open-Societal-Systems/oan_cropsown_dashboard.git
       name=cropsown-registry-dashboard container=dashboard ;;
  *)   echo "STOP: api or ui" >&2; exit 1 ;;
esac
path=eoan/cropsown-registry/dashboard-$kind
work=$(mktemp -d "$PWD/.dashboard-promote.XXXXXX")
trap 'rm -rf "$work"' EXIT
export DOCKER_CONFIG="$work/docker"
mkdir -p "$DOCKER_CONFIG" promotion
stop() { echo "STOP: $*" >&2; exit 1; }

# Staging only: a kubeconfig that reaches ATI's API server stops here.
python3 - "$KUBECONFIG" <<'EOF'
import json, sys, yaml
prod = json.load(open('ci/deploy/oan-chart-prod.json', encoding='utf-8'))['registry']['cluster']['apiServers']
config = yaml.safe_load(open(sys.argv[1], encoding='utf-8')) or {}
servers = [(c.get('cluster') or {}).get('server') for c in config.get('clusters') or []]
if not servers or any(server in prod for server in servers):
    sys.exit('STOP: the kubeconfig must reach staging only, not prod: %s' % servers)
EOF

echo "== UAT image (staging, namespace crop, Deployment $name)"
kubectl -n crop get deployment "$name" -o json > "$work/deployment.json"
kubectl -n crop get pods -l "$(python3 ci/deploy/dashboard_prod.py "$kind" labels)" -o json > "$work/pods.json"
uat_image=$(python3 - "$work/deployment.json" "$work/pods.json" "$container" <<'EOF'
import json, re, sys
deployment, pods = (json.load(open(p, encoding='utf-8')) for p in sys.argv[1:3])
name = sys.argv[3]
image = [c['image'] for c in deployment['spec']['template']['spec']['containers'] if c['name'] == name]
status = deployment.get('status') or {}
wanted = deployment['spec'].get('replicas', 1)
if len(image) != 1 or status.get('readyReplicas') != wanted or status.get('updatedReplicas') != wanted:
    sys.exit('STOP: the staging Deployment is not fully rolled out')
ids = {c['imageID'].rpartition('@')[2] for p in pods['items'] if not p['metadata'].get('deletionTimestamp')
       for c in p['status'].get('containerStatuses') or [] if c['name'] == name and c.get('ready')}
if len(ids) != 1 or not re.fullmatch(r'sha256:[0-9a-f]{64}', next(iter(ids))):
    sys.exit('STOP: staging pods do not all run one digest: %s' % sorted(ids))
digest = ids.pop()
host, _, rest = image[0].split('@')[0].partition('/')
repository = host + '/' + rest.split(':')[0]   # without :tag (a tag can only follow the last path segment)
if '@' in image[0] and image[0].rpartition('@')[2] != digest:
    sys.exit('STOP: the Deployment pins %s but the pods run %s' % (image[0], digest))
print(repository + '@' + digest)
EOF
)
digest=${uat_image##*@}
uat_repository=${uat_image%@*}
case "$uat_repository" in "$ECR_REGISTRY"/*) ;; *) stop "UAT image $uat_image is not in $ECR_REGISTRY" ;; esac
echo "   $uat_image"

aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "$ECR_REGISTRY" > /dev/null
docker buildx imagetools inspect "$uat_image" --format '{{json .Image}}' > "$work/image.json"
built_from=$(python3 - "$work/image.json" <<'EOF'
import json, sys
image = json.load(open(sys.argv[1], encoding='utf-8'))
configs = list(image.values()) if 'config' not in image else [image]   # an index gives one config per platform
revisions = {(c.get('config') or {}).get('Labels', {}).get('org.opencontainers.image.revision') for c in configs}
if len(revisions) != 1 or None in revisions:
    sys.exit('STOP: the UAT image has no single org.opencontainers.image.revision label: %s' % sorted(map(str, revisions)))
print(revisions.pop())
EOF
)
[[ "$built_from" =~ ^[0-9a-f]{40}$ ]] || stop "revision label is not a commit: $built_from"
echo "   built from $built_from"

echo "== $source main"
main_commit=$(git ls-remote --exit-code --heads "$source" refs/heads/main | cut -f1)
[[ "$main_commit" =~ ^[0-9a-f]{40}$ ]] || stop "cannot read main of $source"
git init --quiet "$work/src"
git -C "$work/src" fetch --quiet --depth 1 --filter=blob:none "$source" "$main_commit" "$built_from"
main_tree=$(git -C "$work/src" rev-parse "$main_commit^{tree}")
built_tree=$(git -C "$work/src" rev-parse "$built_from^{tree}")
echo "   main $main_commit (tree $main_tree)"
[ "$main_tree" = "$built_tree" ] || stop "main ($main_commit) is not the code UAT runs ($built_from).
      Promote staging -> main with a merge commit, or deliver main's code to staging first."

echo "== immutable main image"
tag=main-${main_commit:0:12}
target_repository=$ECR_REGISTRY/$path
existing=$(aws ecr describe-images --region "$AWS_REGION" --repository-name "$path" --image-ids imageTag="$tag" \
  --query 'imageDetails[0].imageDigest' --output text 2>/dev/null || true)
if [ -n "$existing" ] && [ "$existing" != None ]; then
  [ "$existing" = "$digest" ] || stop "$target_repository:$tag already exists with $existing, not $digest (tags are immutable)"
  echo "   $target_repository:$tag already holds $digest"
elif [ "$uat_repository" = "$target_repository" ]; then
  manifest=$(aws ecr batch-get-image --region "$AWS_REGION" --repository-name "$path" --image-ids imageDigest="$digest" \
    --query 'images[0].imageManifest' --output text)
  media=$(aws ecr batch-get-image --region "$AWS_REGION" --repository-name "$path" --image-ids imageDigest="$digest" \
    --query 'images[0].imageManifestMediaType' --output text)
  aws ecr put-image --region "$AWS_REGION" --repository-name "$path" --image-tag "$tag" \
    --image-manifest "$manifest" --image-manifest-media-type "$media" > /dev/null
else
  docker buildx imagetools create --tag "$target_repository:$tag" "$uat_image"
fi
copied=$(aws ecr describe-images --region "$AWS_REGION" --repository-name "$path" --image-ids imageTag="$tag" \
  --query 'imageDetails[0].imageDigest' --output text)
[ "$copied" = "$digest" ] || stop "$target_repository:$tag has $copied, not the UAT digest $digest"
echo "   $target_repository:$tag@$digest"

python3 ci/deploy/dashboard_prod.py "$kind" write-pin --registry "$ECR_REGISTRY" --digest "$digest" \
  --main-commit "$main_commit" --main-tree "$main_tree" --built-from "$built_from" --uat-image "$uat_image" \
  > "promotion/dashboard-$kind-prod.json"
python3 ci/deploy/dashboard_prod.py "$kind" --pin "promotion/dashboard-$kind-prod.json" promoted > /dev/null
echo "== proposed ci/deploy/dashboard-$kind-prod.json (commit it through pull requests to main)"
cat "promotion/dashboard-$kind-prod.json"
