"""Prod deploys only a staging rc that UAT ran, with ATI's pinned values, and moves only between reviewed versions."""
import copy
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ci" / "deploy"))
import oan_chart  # noqa: E402

PIN = json.loads((ROOT / "ci/deploy/oan-chart-prod.json").read_text(encoding="utf-8"))["registry"]
KUBECONFIG = """apiVersion: v1
kind: Config
clusters:
- name: ati
  cluster:
    server: %s
"""


def metadata(version, chart="openg2p-cropsown-registry"):
    return json.dumps({"name": "cropsown-registry", "chart": chart, "version": version, "status": "deployed"})


class CommittedProdPinTests(unittest.TestCase):
    def test_committed_pin_is_a_staging_rc_with_atis_values(self):
        pin = oan_chart.prod_profile()
        self.assertRegex(pin["repository"], r"/repository/(staging|main)/$")
        self.assertRegex(pin["version"], r"^\d+\.\d+\.\d+-(staging|rc)\.\d+$")
        self.assertEqual([url.rsplit("/environments/", 1)[1] for url, _ in oan_chart.prod_values_files(pin)],
                         ["ati/values/domain.yaml", "ati/values/hosts/crop.yaml", "ati/values/crop.yaml"])
        self.assertTrue(oan_chart.is_deployable(pin, "prod"))
        self.assertFalse(oan_chart.is_deployable(pin, "staging"))

    def test_values_and_hosts_check_come_from_one_oan_helm_commit(self):
        commit = PIN["values"]["commit"]
        urls = [url for url, _ in oan_chart.prod_values_files(PIN)] + [oan_chart.prod_hosts_check(PIN)[0]]
        self.assertEqual({re.search(r"oan-helm/([0-9a-f]{40})/", url).group(1) for url in urls}, {commit})

    def test_dev_pin_is_not_the_prod_pin(self):
        dev = json.loads((ROOT / "ci/deploy/oan-chart.json").read_text(encoding="utf-8"))["registry"]
        self.assertFalse(oan_chart.is_deployable(dev, "prod"))
        with self.assertRaises(ValueError):
            oan_chart.validate_prod(dev)


class ProdPinRulesTests(unittest.TestCase):
    def setUp(self):
        self.pin = copy.deepcopy(PIN)

    def rejected(self, pattern):
        with self.assertRaisesRegex(ValueError, pattern):
            oan_chart.validate_prod(self.pin)

    def test_develop_channel_is_rejected(self):
        self.pin["repository"] = re.sub(r"/repository/(staging|main)/$", "/repository/", self.pin["repository"])
        self.rejected("staging or main channel")

    def test_main_channel_holds_only_release_candidates(self):
        self.pin["repository"] = re.sub(r"/repository/(staging|main)/$", "/repository/main/", self.pin["repository"])
        self.pin.update(version="1.0.9-rc.3", upgradeFrom=[])
        self.assertIs(oan_chart.validate_prod(self.pin), self.pin)
        self.pin["version"] = "1.0.9-staging.3"
        self.rejected("only the release candidates")

    def test_develop_build_is_rejected(self):
        self.pin["version"] = "1.0.0-develop.14"
        self.rejected("staging rc")

    def test_staging_build_and_main_release_candidate_are_accepted(self):
        for version in ("1.0.26-staging.43", "1.0.26-rc.4"):
            pin = dict(self.pin, version=version, upgradeFrom=["1.0.0-staging.60"])
            self.assertEqual(oan_chart.validate_prod(pin)["version"], version)

    def test_moving_commit_is_rejected(self):
        self.pin["repository"] = re.sub(r"[0-9a-f]{40}", "main", self.pin["repository"])
        self.rejected("immutable")

    def test_values_outside_ati_are_rejected(self):
        self.pin["values"]["files"][2]["path"] = "environments/staging/values/cropsown.yaml"
        self.rejected("environments/ati")

    def test_unpinned_values_are_rejected(self):
        self.pin["values"]["files"][0]["sha256"] = ""
        self.rejected("sha256")

    def test_upgrade_from_itself_is_rejected(self):
        self.pin["upgradeFrom"] = [self.pin["version"]]
        self.rejected("upgradeFrom")

    def test_other_release_is_rejected(self):
        self.pin["namespace"] = "farmer"
        self.rejected("namespace crop")


class RequireCurrentTests(unittest.TestCase):
    def setUp(self):
        self.pin = copy.deepcopy(PIN)
        self.pin.update(version="1.0.0-staging.9", upgradeFrom=["1.0.0-staging.60"])

    def test_redeploy_of_the_pinned_chart(self):
        self.assertIn("redeploy", oan_chart.require_current(self.pin, metadata("1.0.0-staging.9")))

    def test_upgrade_from_a_listed_version_across_the_restarted_counter(self):
        # staging.60 was published before staging.9: the staging build counter restarted.
        self.assertIn("upgrade", oan_chart.require_current(self.pin, metadata("1.0.0-staging.60")))

    def test_unlisted_version_is_blocked(self):
        with self.assertRaisesRegex(ValueError, "neither the pinned"):
            oan_chart.require_current(self.pin, metadata("1.0.0-staging.8"))

    def test_downgrade_is_blocked(self):
        self.pin.update(version="1.0.0-staging.60", upgradeFrom=[])
        with self.assertRaisesRegex(ValueError, "neither the pinned"):
            oan_chart.require_current(self.pin, metadata("1.0.0-staging.9"))

    def test_missing_release_is_blocked(self):
        with self.assertRaisesRegex(ValueError, "no prod release"):
            oan_chart.require_current(self.pin, "")

    def test_other_chart_is_blocked(self):
        with self.assertRaisesRegex(ValueError, "runs chart"):
            oan_chart.require_current(self.pin, metadata("1.0.0-staging.9", chart="openg2p-farmer-registry"))


class ClusterTests(unittest.TestCase):
    def test_prod_kubeconfig(self):
        text = KUBECONFIG % PIN["cluster"]["apiServers"][0]
        self.assertIn("prod only", oan_chart.check_cluster(PIN, text, "prod-crop-kubeconfig"))

    def test_other_credential_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "credential"):
            oan_chart.check_cluster(PIN, KUBECONFIG % PIN["cluster"]["apiServers"][0], "staging-rke2-kubeconfig")

    def test_staging_server_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "server"):
            oan_chart.check_cluster(PIN, KUBECONFIG % "https://10.0.1.212:6443", "prod-crop-kubeconfig")


class ProdPipelineTests(unittest.TestCase):
    def test_operator_pipeline_quotes_are_balanced(self):
        # Jenkins compiles operator.groovy only when someone runs it: an apostrophe inside a single-quoted string (such
        # as "repository's") ends the string, and every operator action then fails to start.
        lines = (ROOT / "ci/pipelines/operator.groovy").read_text(encoding="utf-8").splitlines()
        odd = [n for n, line in enumerate(lines, 1)
               if not line.lstrip().startswith("//") and len(re.findall(r"(?<!\\)'", line)) % 2]
        self.assertEqual(odd, [], "lines with an unbalanced single quote in ci/pipelines/operator.groovy")

    def test_prod_actions_run_only_on_main_and_deploy_needs_a_backup(self):
        operator = (ROOT / "ci/pipelines/operator.groovy").read_text(encoding="utf-8")
        # main runs the prod actions and the dashboard promotions (which only read staging), nothing that builds.
        self.assertIn("env.BRANCH_NAME == 'main' ? ['dashboard-api-promote-main', 'dashboard-ui-promote-main', "
                      "'prod-dry-run', 'prod-deploy']", operator)
        self.assertIn("prod-deploy needs PROD_BACKUP_REF", operator)
        self.assertIn("submitter: 'admin'", operator)

    def test_deploy_script_checks_before_it_upgrades(self):
        script = (ROOT / "ci/deploy/deploy-prod.sh").read_text(encoding="utf-8")
        order = ["check-cluster prod", "require-deployable prod", "verify prod", "values-files prod",
                 "require-current prod", "hosts-check prod", "--dry-run=server", "--atomic --wait"]
        positions = [script.index(step) for step in order]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("PROD_BACKUP_REF", script)
        self.assertNotIn("--reuse-values", script)
        self.assertNotIn("--reset-values", script)


if __name__ == "__main__":
    unittest.main()
