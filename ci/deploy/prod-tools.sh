# Sourced by the prod scripts (deploy-prod-dashboard-ui.sh, ci/dashboard/verify-prod.sh). The Jenkins controller, the
# only host ATI allows, has neither helm nor kubectl: both run from pinned images with the kubeconfig read-only, as in
# ci/deploy/deploy-prod.sh.
: "${KUBECONFIG:?bind the prod kubeconfig (Jenkins credential prod-crop-kubeconfig)}"
HELM_IMAGE=${HELM_IMAGE:-alpine/helm:3.19.0}
KUBECTL_IMAGE=${KUBECTL_IMAGE:-registry.k8s.io/kubectl:v1.31.4}

helm() {
  docker run --rm --network host -u "$(id -u):$(id -g)" -e HOME=/tmp -e KUBECONFIG=/kubeconfig \
    -v "$KUBECONFIG:/kubeconfig:ro" -v "$PWD:$PWD" -w "$PWD" "$HELM_IMAGE" "$@"
}
kubectl() {
  docker run --rm --network host -u "$(id -u):$(id -g)" -e HOME=/tmp -e KUBECONFIG=/kubeconfig \
    -v "$KUBECONFIG:/kubeconfig:ro" "$KUBECTL_IMAGE" "$@"
}
fetch() {  # fetch <url> <sha256> <path>
  curl -fsSL --retry 3 -o "$3" "$1"
  [ "$(sha256sum "$3" | cut -d' ' -f1)" = "$2" ] || { echo "STOP: $1 does not match its pinned sha256" >&2; exit 1; }
}
