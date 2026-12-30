"""Promote the staging chart of this source tree to a release candidate. Run by the main pipeline (ci/pipelines/main.groovy).

    python3 ci/release/promote_rc.py <oan-helm checkout> <output directory>

The release candidate is the chart that staging ran, nothing rebuilt: oan-helm's promote_chart.py finds the chart in
repository/staging/ whose source commit has exactly the source tree of this checkout, adds the release candidate version
as a tag to every ECR image of it (same digests) and packages the chart again under that version. If staging never ran
this tree it fails: main only ever gets what staging ran first.

The version is <init.yaml version>-rc.<BUILD_NUMBER> (ci/image_names.py). publish_chart.py then adds
the archive to repository/main/, the channel of main (release candidates published earlier are in repository/staging/).

Needs BUILD_NUMBER, the aws CLI with ECR credentials, git and helm. DRY_RUN=1 tags nothing in ECR. Standard library only:
it runs on the stock Python 3.7 of the Jenkins agents. Exit codes: 0 promoted, 1 failure.
"""
import argparse
import importlib.util
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ci"))
import image_names  # noqa: E402

CHART = "openg2p-cropsown-registry"
RELEASE = "cropsown-registry"
NAMESPACE = "crop"
# The release candidates go to UAT, ATI's oan-cluster (oan-helm environments/ati/). Written as a chart annotation only.
OVERLAY = "environments/ati/values/crop.yaml"


def load_promote(oan_helm):
    path = Path(oan_helm) / "scripts" / "ci" / "promote_chart.py"
    if not path.is_file():
        raise ValueError("%s is missing: check out oan-helm's scripts/ci first" % path)
    spec = importlib.util.spec_from_file_location("oan_promote_chart", str(path))
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))  # promote_chart.py imports its neighbours
    spec.loader.exec_module(module)
    return module


def rc_version(build=None):
    return image_names.tag("rc", os.environ.get("BUILD_NUMBER", "") if build is None else build)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Promote the staging chart of this tree to a release candidate.")
    parser.add_argument("oan_helm", help="a checkout of oan-helm with scripts/ci")
    parser.add_argument("output", help="directory for the release candidate archive")
    args = parser.parse_args(argv)
    try:
        version = rc_version()
        print("release candidate %s %s" % (CHART, version))
        promote = load_promote(args.oan_helm)
        os.chdir(str(ROOT))  # promote_chart.py reads the git tree of the current directory
        archive = promote.promote(argparse.Namespace(
            chart=CHART, release=RELEASE, namespace=NAMESPACE, overlay=OVERLAY,
            output=str(Path(args.output).resolve()), version=version, channel="staging",
        ))
        print(archive)
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print("FAIL: %s: %s" % (error.__class__.__name__, error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
