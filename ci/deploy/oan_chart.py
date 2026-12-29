"""Exact central chart consumer, following Farmer's verified archive contract.

No dependency resolution, local-chart fallback, extraction or environment writes.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tarfile
import urllib.request

PROFILE = Path(__file__).with_name("oan-chart.json")
# Prod (ATI's oan-cluster) deploys only a staging rc that UAT ran, with ATI's values from oan-helm environments/ati.
PROD_PROFILE = Path(__file__).with_name("oan-chart-prod.json")
OAN_HELM = "https://raw.githubusercontent.com/Centre-for-Open-Societal-Systems/oan-helm/"
CENTRAL_CACHE = Path(__file__).resolve().parents[2] / ".central-charts"


def yaml_document(data):
    try:
        import yaml
    except ModuleNotFoundError:
        # The deploy node runs the stock Python without site packages or a
        # container registry; ci/deploy/vendor carries the pure-Python PyYAML
        # (MIT, ci/deploy/vendor/yaml/LICENSE) of ci/deploy/requirements.txt.
        sys.path.append(str(Path(__file__).with_name("vendor")))
        try:
            import yaml
        except ModuleNotFoundError:
            raise ValueError('Install ci/deploy/requirements.txt before chart verification') from None
    try:
        return yaml.safe_load(data)
    except yaml.YAMLError:
        raise ValueError('Invalid packaged YAML metadata') from None

def profiles():
    return json.loads(PROFILE.read_text(encoding="utf-8"))

def validate_pin(pin):
    if not re.fullmatch(r"https://raw\.githubusercontent\.com/Centre-for-Open-Societal-Systems/oan-helm/[0-9a-f]{40}/repository/(?:staging/|main/)?",pin["repository"]):
        raise ValueError("Central chart URL must pin an immutable oan-helm commit")
    if not re.fullmatch(r"[0-9a-f]{64}",pin["sha256"]):
        raise ValueError("Missing central chart SHA-256")
    if not re.fullmatch(r"[a-z0-9-]+",pin["name"]) or not re.fullmatch(r"\d+\.\d+\.\d+(?:-[a-zA-Z0-9.-]+)?",pin["version"]):
        raise ValueError("Invalid central chart identity/version")
    if pin["version"].startswith("0.0.0"):
        raise ValueError("Placeholder chart version is forbidden")
    # Values are fetched from the chart commit; a separate url that names another commit is never read.
    # No str.removesuffix here: the deploy node runs a Python older than 3.9.
    values = pin.get("values") or {}
    if values.get("url") and values["url"] != pin["repository"][:-len("repository/")] + values.get("path", ""):
        raise ValueError("Central public-values url must be the file at the pinned chart commit")
    return pin

def url(pin):
    validate_pin(pin)
    return pin["repository"] + pin["name"] + "-" + pin["version"] + ".tgz"

def verify(path, pin):
    validate_pin(pin)
    if hashlib.sha256(Path(path).read_bytes()).hexdigest() != pin["sha256"]:
        raise ValueError("Central chart checksum mismatch")
    with tarfile.open(path,"r:gz") as archive:
        def read(name):
            member = archive.getmember(pin["name"] + "/" + name)
            if not member.isfile() or member.size > 1024*1024:
                raise ValueError("Invalid packaged chart metadata")
            return yaml_document(archive.extractfile(member))
        info = read("Chart.yaml")
        if info["name"] != pin["name"] or info["version"] != pin["version"]:
            raise ValueError("Wrong central chart name/version")
        if pin.get("platformVersion"):
            dependency = {"alias":"registry","name":"openg2p-registry", "repository":"https://openg2p.github.io/openg2p-helm",
                          "version":pin["platformVersion"]}
            if info.get("dependencies") != [dependency] or info.get("appVersion") != pin["platformVersion"]:
                raise ValueError("Central chart/platform pin mismatch")
            child = read("charts/openg2p-registry/Chart.yaml")
            if child["name"] != dependency["name"] or child["version"] != pin["platformVersion"]:
                raise ValueError("Wrong packaged native platform")
            if not pin["promotionReady"]:
                member = archive.extractfile(pin["name"] + "/templates/refactor-promotion-gate.yaml")
                if b'fail "develop-refactor is incomplete:' not in member.read():
                    raise ValueError("Blocked candidate lost its native render gate")
    return pin

def fetch(pin, destination):
    target_dir = Path(destination)
    target_dir.mkdir(parents=True,exist_ok=True)
    target = target_dir / (pin["name"] + "-" + pin["version"] + ".tgz")
    if target.exists():
        verify(target,pin)
        return target.resolve()
    cached = CENTRAL_CACHE / pin['sha256'] / target.name
    # Atomic replacement only after a successful bounded download/checksum.
    partial = target.with_suffix(".partial")
    try:
        if cached.exists():
            verify(cached,pin)
            data = cached.read_bytes()
        else:
            with urllib.request.urlopen(url(pin),timeout=30) as response:
                data = response.read(32*1024*1024+1)
        if len(data)>32*1024*1024:
            raise ValueError("Central chart exceeds approved size limit")
        partial.write_bytes(data)
        verify(partial,pin)
        partial.replace(target)
    finally:
        if partial.exists():
            partial.unlink()
    return target.resolve()

def is_deployable(pin, environment):
    validate_pin(pin)
    return pin.get("environment") == environment and pin.get("promotionReady") is True


def require_deployable(pin, environment):
    if not is_deployable(pin, environment):
        raise ValueError("Deployment blocked: refactor acceptance and environment preservation evidence are required; existing environments are unchanged")


def fetch_values(pin, destination):
    """Retrieve reviewed public values from the same immutable central commit."""
    validate_pin(pin)
    values = pin['values']
    if not re.fullmatch(r'environments/dev/values/[a-z-]+\.yaml',values['path']):
        raise ValueError('Invalid central public-values path')
    if not re.fullmatch(r'[a-f0-9]{64}',values['sha256']):
        raise ValueError('Missing central public-values checksum')
    cached = CENTRAL_CACHE / values['sha256'] / Path(values['path']).name
    if cached.exists():
        data = cached.read_bytes()
    else:
        uri = pin['repository'].removesuffix('repository/')+values['path']
        with urllib.request.urlopen(uri,timeout=30) as response:
            data = response.read(1024*1024+1)
    if len(data)>1024*1024 or hashlib.sha256(data).hexdigest()!=values['sha256']:
        raise ValueError('Central public-values checksum mismatch')
    if not isinstance(yaml_document(data),dict):
        raise ValueError('Invalid central public-values document')
    target=Path(destination)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(data)
    return target.resolve()

# A chart of oan-helm's staging channel: <v>-staging.<n> (the staging build) or <v>-rc.<n> (the release candidate the
# main build makes from it, same image digests). Both are what UAT ran; develop builds are not.
PROD_VERSION = r"\d+\.\d+\.\d+-(?:staging|rc)\.\d+"


def prod_values_files(pin):
    """ATI's values files in the order Helm applies them (domain, web addresses, the release's own), each with the
    sha256 it must have, all read at one pinned oan-helm commit: a change in oan-helm reaches prod only through a new pin."""
    values = pin.get("values") or {}
    commit, files = values.get("commit") or "", values.get("files") or []
    if not re.fullmatch(r"[0-9a-f]{40}", commit) or not files:
        raise ValueError("Prod values are not pinned (commit and files required)")
    result = []
    for entry in files:
        path, digest = entry.get("path") or "", entry.get("sha256") or ""
        if not (re.fullmatch(r"environments/ati/values/[a-z-]+(?:/[a-z-]+)?\.yaml", path)
                and re.fullmatch(r"[0-9a-f]{64}", digest)):
            raise ValueError("Prod values are not pinned (environments/ati path and sha256 required)")
        result.append((OAN_HELM + commit + "/" + path, digest))
    return result


def prod_hosts_check(pin):
    """oan-helm's own web address check (every host <name>-oan.<domain>), from the same commit as the values."""
    values = pin.get("values") or {}
    check = values.get("hostsCheck") or {}
    if check.get("path") != "environments/ati/install/hosts-check.sh" or not re.fullmatch(r"[0-9a-f]{64}", check.get("sha256") or ""):
        raise ValueError("Prod hosts check is not pinned (path and sha256 required)")
    return OAN_HELM + values["commit"] + "/" + check["path"], check["sha256"]


def validate_prod(pin):
    """The prod pin: a staging rc of oan-helm's staging channel, ATI's values and cluster, and the releases it may upgrade."""
    validate_pin(pin)
    # A release candidate of main is in repository/main/; one published before main had its own channel, and every
    # <version>-staging.<n>, is in repository/staging/.
    channel = re.search(r"/repository/(staging|main)/$", pin["repository"])
    if not channel:
        raise ValueError("Prod must pin a chart of oan-helm's staging or main channel (repository/staging/ or repository/main/)")
    if channel.group(1) == "main" and "-rc." not in pin["version"]:
        raise ValueError("repository/main/ holds only the release candidates of main (<version>-rc.<n>)")
    if not re.fullmatch(PROD_VERSION, pin["version"]):
        raise ValueError("Prod must pin a staging rc (<version>-staging.<n> or <version>-rc.<n>), the chart UAT ran")
    if (pin.get("environment"), pin.get("namespace"), pin.get("release")) != ("prod", "crop", "cropsown-registry"):
        raise ValueError("Prod pin must name environment prod, namespace crop and release cropsown-registry")
    if pin.get("promotionReady") is not True:
        raise ValueError("Prod pin must be promotion ready")
    if not re.fullmatch(r"[0-9a-f]{40}", pin.get("sourceCommit") or ""):
        raise ValueError("Prod pin must record the chart's source commit")
    previous = pin.get("upgradeFrom")
    if not isinstance(previous, list) or any(not isinstance(v, str) or not re.fullmatch(PROD_VERSION, v) for v in previous) \
            or pin["version"] in previous:
        raise ValueError("upgradeFrom must list the staging rcs prod may run before this pin, other than the pin itself")
    cluster = pin.get("cluster") or {}
    servers = cluster.get("apiServers")
    if not cluster.get("kubeconfigCredential") or not isinstance(servers, list) or not servers \
            or any(not isinstance(s, str) or not s.startswith("https://") for s in servers):
        raise ValueError("Prod pin must name its kubeconfig credential and API servers")
    prod_values_files(pin)
    prod_hosts_check(pin)
    return pin


def prod_profile():
    return validate_prod(json.loads(PROD_PROFILE.read_text(encoding="utf-8"))["registry"])


def require_current(pin, metadata_text):
    """Prod moves only between reviewed versions: the pinned one again, or up from one named in upgradeFrom.

    Staging rcs are numbered by the staging Jenkins build, and that counter restarted (1.0.0-staging.60 was published
    before 1.0.0-staging.1), so version order says nothing about age: the pin names its predecessors instead.
    metadata_text is `helm get metadata -o json` of the running release.
    """
    text = (metadata_text or "").strip()
    if not text:
        raise ValueError("Deployment blocked: there is no prod release; the first install is oan-helm "
                         "environments/ati/install/crop.sh")
    running = json.loads(text)
    if running.get("chart") != pin["name"]:
        raise ValueError("Deployment blocked: the release runs chart %r, the pin names %r" % (running.get("chart"), pin["name"]))
    version = running.get("version")
    if version == pin["version"]:
        return "prod runs the pinned %s %s: redeploy" % (pin["name"], version)
    if version in pin["upgradeFrom"]:
        return "prod runs %s, listed in upgradeFrom: upgrade to %s" % (version, pin["version"])
    raise ValueError("Deployment blocked: prod runs %s %s, which is neither the pinned %s nor in its upgradeFrom %s. "
                     "Pin the chart prod runs, or add it to upgradeFrom after reviewing the change between them."
                     % (pin["name"], version, pin["version"], pin["upgradeFrom"]))


def check_cluster(pin, kubeconfig_text, credential):
    """The kubeconfig is the prod credential and reaches only ATI's API server."""
    cluster = pin["cluster"]
    if credential != cluster["kubeconfigCredential"]:
        raise ValueError("Kubernetes credential belongs to another environment")
    config = yaml_document(kubeconfig_text) or {}
    clusters = config.get("clusters") or []
    if len(clusters) != 1 or (clusters[0].get("cluster") or {}).get("server") not in cluster["apiServers"]:
        raise ValueError("Kubernetes server does not match prod")
    return "kubeconfig points at prod only"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action",choices=("url","verify","fetch","values","prefetch","require-deployable","is-deployable","platform","version",
                                          "values-files","hosts-check","require-current","check-cluster"))
    parser.add_argument("role",choices=("registry","dashboard","prod"))
    parser.add_argument("argument",nargs="?")
    parser.add_argument("--credential")
    args = parser.parse_args()
    if args.role == "prod":
        pin = prod_profile()
        if args.action == "values-files":
            for item in prod_values_files(pin): print(*item)
            return
        if args.action == "hosts-check":
            print(*prod_hosts_check(pin))
            return
        if args.action == "require-current":
            print(require_current(pin, Path(args.argument).read_text(encoding="utf-8")))
            return
        if args.action == "check-cluster":
            print(check_cluster(pin, Path(args.argument).read_text(encoding="utf-8"), args.credential))
            return
        if args.action in ("values", "prefetch"):
            raise ValueError("prod values come from values-files")
    elif args.action in ("values-files", "hosts-check", "require-current", "check-cluster"):
        raise ValueError(args.action + " is a prod action")
    else:
        pin = validate_pin(profiles()[args.role])
    if args.action=="url": print(url(pin))
    elif args.action=="verify": verify(args.argument,pin); print("PASS: central chart checksum, identity and native platform")
    elif args.action=="fetch": print(fetch(pin,args.argument))
    elif args.action=="values": print(fetch_values(pin,args.argument))
    elif args.action=="prefetch":
        fetch(pin,CENTRAL_CACHE / pin['sha256'])
        fetch_values(pin,CENTRAL_CACHE / pin['values']['sha256'] / Path(pin['values']['path']).name)
        print('PASS: central archive and public values verified for offline deploy transport')
    elif args.action=="require-deployable": require_deployable(pin,args.argument or "dev")
    elif args.action=="is-deployable": print("true" if is_deployable(pin,args.argument or "dev") else "false")
    elif args.action=="platform": print(pin["platformVersion"])
    elif args.action=="version": print(pin["version"])

if __name__=="__main__":
    try:
        main()
    except (ValueError,OSError,KeyError,tarfile.TarError) as error:
        raise SystemExit("FAIL: " + str(error)) from None
