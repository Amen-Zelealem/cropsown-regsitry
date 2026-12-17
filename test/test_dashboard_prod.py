"""The Crop dashboards on prod: images promoted by digest from main, delivered and verified only by the gated job."""
import copy
import datetime
from pathlib import Path
import re
import sys
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ci" / "deploy"))
import dashboard_prod as d  # noqa: E402

REGISTRY = "379220350808.dkr.ecr.ap-south-1.amazonaws.com"
A = "sha256:" + "a" * 64
B = "sha256:" + "b" * 64
NOW = datetime.datetime(2026, 12, 15, tzinfo=datetime.timezone.utc)
API_AUTH = {
    "AUTH_ENABLED": "true",
    "AUTH_ISSUER": "https://keycloak-oan.ati.gov.et/realms/staff",
    "AUTH_IAM_URL": "https://staff-iam-oan.ati.gov.et",
    "AUTH_AUDIENCE": "cropsown-registry-dashboard-api",
    "AUTH_ROLE": "charts:read",
}
UI_ENV = {
    "PUBLIC_URL": "https://cropsown-registry-dashboard-oan.ati.gov.et",
    "IAM_URL": "https://staff-iam-oan.ati.gov.et",
    "COOKIE_DOMAIN": ".ati.gov.et",
    "AUTH_ENABLED": "true",
    "DASHBOARD_API_AUTH": "client-credentials",
    "DASHBOARD_API_URL": "http://cropsown-registry-dashboard-api",
}


def api_pin():
    return d.write_pin("api", REGISTRY, A, "1" * 40, "2" * 40, "3" * 40,
                       REGISTRY + "/eoan/cropsown-registry/dashboard-api@" + A, now=NOW)


def ui_pin():
    return d.write_pin("ui", REGISTRY, B, "4" * 40, "5" * 40, "6" * 40,
                       REGISTRY + "/oan/cropsown-registry/dashboard-ui@" + B, now=NOW)


def env(values):
    return [{"name": k, "value": v} for k, v in values.items()]


def workload(kind, name, container, image, values=None):
    return {"kind": kind, "metadata": {"name": name}, "spec": {"template": {"spec": {"containers": [
        {"name": container, "image": image, "env": env(values or {})}]}}}}


def api_render(image, auth=None, extra=()):
    return yaml.safe_dump_all([
        workload("Deployment", "cropsown-registry-dashboard-api", "dashboard-api", image, auth or API_AUTH),
        {"kind": "Service", "metadata": {"name": "cropsown-registry-dashboard-api"}, "spec": {"type": "ClusterIP"}},
        *extra])


def ui_render(pin, image=None, values=None, grant="", gateway="istio-system/oan",
              host="cropsown-registry-dashboard-oan.ati.gov.et", extra=()):
    ref = d.image_ref("ui", pin)
    return yaml.safe_dump_all([
        workload("Deployment", "cropsown-registry-dashboard", "dashboard", image or ref, values or UI_ENV),
        {"kind": "Service", "metadata": {"name": "cropsown-registry-dashboard"}, "spec": {"type": "ClusterIP"}},
        workload("Job", "cropsown-registry-dashboard-iam-setup", "setup", ref, {"GRANT_USERS": grant}),
        workload("Job", "cropsown-registry-dashboard-chart-smoke", "verify-charts", ref),
        {"kind": "VirtualService", "metadata": {"name": "cropsown-registry-dashboard-public"},
         "spec": {"hosts": [host], "gateways": [gateway]}},
        *extra])


def live(kind, pin, image_id=None, ready=True, replicas=1):
    c = d.COMPONENTS[kind]
    deployment = {"spec": {"replicas": replicas, "template": {"spec": {"containers": [
        {"name": c["container"], "image": d.image_ref(kind, pin)}]}}},
        "status": {"updatedReplicas": replicas, "readyReplicas": replicas}}
    pods = {"items": [{"metadata": {}, "status": {"containerStatuses": [
        {"name": c["container"], "ready": ready,
         "imageID": image_id or "docker-pullable://%s@%s" % (pin["image"]["repository"], pin["image"]["digest"])}]}}
        for _ in range(replicas)]}
    return deployment, pods


class CommittedPinTests(unittest.TestCase):
    def test_both_pins_are_valid_and_not_promoted(self):
        api, ui = d.load("api"), d.load("ui")
        self.assertFalse(api["promoted"])
        self.assertFalse(ui["promoted"])
        self.assertEqual((ui["chart"]["name"], ui["chart"]["version"]), ("cropsown-registry-dashboard", "0.1.2"))
        d.require_pair(api, ui)

    def test_written_pins_keep_the_uat_digest_under_the_main_tag(self):
        api, ui = api_pin(), ui_pin()
        self.assertEqual(api["image"], {"repository": REGISTRY + "/eoan/cropsown-registry/dashboard-api",
                                        "tag": "main-111111111111", "digest": A})
        self.assertEqual(ui["chart"], d.load("ui")["chart"])
        self.assertEqual(d.image_ref("api", api), REGISTRY + "/eoan/cropsown-registry/dashboard-api@" + A)
        self.assertEqual(d.image_ref("ui", ui),
                         REGISTRY + "/eoan/cropsown-registry/dashboard-ui:main-444444444444@" + B)
        self.assertEqual(d.values("api", api)["dashboardApi"]["image"]["digest"], A)
        self.assertEqual(d.values("ui", ui), {"image": {"repository": REGISTRY + "/eoan/cropsown-registry/dashboard-ui",
                                                        "tag": "main-444444444444@" + B}})


class PinRulesTests(unittest.TestCase):
    CHANGES = [
        lambda p: p.update(sourceBranch="staging"),
        lambda p: p.update(sourceRepository="https://github.com/x/fork.git"),
        lambda p: p.update(promoted="yes"),
        lambda p: p["image"].update(tag="latest"),
        lambda p: p["image"].update(repository=p["image"]["repository"].replace("eoan/", "oan/")),
        lambda p: p["image"].update(digest="sha256:short"),
        lambda p: p["promotedFrom"].update(image=REGISTRY + "/oan/cropsown-registry/x@sha256:" + "c" * 64),
        lambda p: p["promotedFrom"].update(environment="develop"),
        lambda p: p.update(builtFrom="abc"),
    ]

    def test_pin_fields_are_strict(self):
        for kind, make in (("api", api_pin), ("ui", ui_pin)):
            for change in self.CHANGES:
                pin = copy.deepcopy(make())
                change(pin)
                with self.assertRaises(d.PinError, msg=kind):
                    d.validate(kind, pin)

    def test_ui_chart_is_pinned_by_commit_and_sha(self):
        for change in (lambda c: c.update(sha256="0" * 63), lambda c: c.update(version="0.1.3"),
                       lambda c: c.update(url=c["url"].replace("59f9fd3136f1964732f7c35a2c74144ae41c9532", "main"))):
            pin = copy.deepcopy(d.load("ui"))
            change(pin["chart"])
            with self.assertRaises(d.PinError):
                d.validate("ui", pin)
        pin = copy.deepcopy(d.load("api"))
        pin["chart"] = d.load("ui")["chart"]
        with self.assertRaisesRegex(d.PinError, "names no chart"):
            d.validate("api", pin)

    def test_a_pin_that_is_not_promoted_carries_nothing(self):
        pin = copy.deepcopy(d.load("api"))
        pin["image"] = api_pin()["image"]
        with self.assertRaisesRegex(d.PinError, "not promoted carries no image"):
            d.validate("api", pin)
        with self.assertRaisesRegex(d.PinError, "no layer"):
            d.values("ui", d.load("ui"))

    def test_the_ui_needs_the_promoted_api(self):
        with self.assertRaisesRegex(d.PinError, "dashboard API"):
            d.require_pair(d.load("api"), ui_pin())
        d.require_pair(api_pin(), ui_pin())
        d.require_pair(api_pin(), d.load("ui"))


class RenderTests(unittest.TestCase):
    def test_api_not_promoted_keeps_the_chart_image_but_checks_ati_auth(self):
        today = REGISTRY + "/eoan/cropsown-registry/dashboard-api@sha256:" + "f" * 64
        self.assertIn(today, d.check_render("api", d.load("api"), api_render(today)))
        with self.assertRaisesRegex(d.PinError, "AUTH_ISSUER"):
            d.check_render("api", d.load("api"), api_render(today, dict(API_AUTH, AUTH_ISSUER="https://x/realms/staff")))

    def test_api_promoted_must_render_the_pinned_image_and_no_route(self):
        pin = api_pin()
        d.check_render("api", pin, api_render(d.image_ref("api", pin)))
        with self.assertRaisesRegex(d.PinError, "not the pinned"):
            d.check_render("api", pin, api_render(REGISTRY + "/eoan/cropsown-registry/dashboard-api@" + B))
        route = {"kind": "VirtualService", "metadata": {"name": "cropsown-registry-dashboard-api"}, "spec": {}}
        with self.assertRaisesRegex(d.PinError, "routed"):
            d.check_render("api", pin, api_render(d.image_ref("api", pin), extra=[route]))

    def test_ui_render_with_the_pin_and_ati_settings_passes(self):
        pin = ui_pin()
        self.assertIn("cropsown-registry-dashboard-oan.ati.gov.et", d.check_render("ui", pin, ui_render(pin)))

    def test_ui_render_mismatches_stop(self):
        pin = ui_pin()
        cases = [
            ({"image": REGISTRY + "/oan/cropsown-registry/dashboard-ui:1027e7775505@" + B}, "not the pinned"),
            ({"values": dict(UI_ENV, PUBLIC_URL="https://cropsown-registry-dashboard.qa.oanstaging.com")}, "PUBLIC_URL"),
            ({"values": dict(UI_ENV, COOKIE_DOMAIN=".qa.oanstaging.com")}, "COOKIE_DOMAIN"),
            ({"grant": "admin"}, "grants"),
            ({"gateway": "cropsown-registry-dashboard-public"}, "VirtualService"),
            ({"host": "cropsown-registry-dashboard.ati.gov.et"}, "VirtualService"),
            ({"extra": [{"kind": "CronJob", "metadata": {"name": "ecr"}, "spec": {}}]}, "Gateway or ECR"),
        ]
        for kwargs, message in cases:
            with self.subTest(kwargs=kwargs), self.assertRaisesRegex(d.PinError, message):
                d.check_render("ui", pin, ui_render(pin, **kwargs))

    def test_a_hook_on_another_image_stops(self):
        pin = ui_pin()
        documents = list(yaml.safe_load_all(ui_render(pin)))
        documents[3]["spec"]["template"]["spec"]["containers"][0]["image"] = "node:24"
        with self.assertRaisesRegex(d.PinError, "chart-smoke"):
            d.check_render("ui", pin, yaml.safe_dump_all(documents))


class LiveTests(unittest.TestCase):
    def test_pods_on_the_pinned_digest_pass_and_others_stop(self):
        for kind, pin in (("api", api_pin()), ("ui", ui_pin())):
            self.assertIn("ready pod", d.check_live(kind, pin, *live(kind, pin)))
            with self.assertRaisesRegex(d.PinError, "not the pinned digest"):
                d.check_live(kind, pin, *live(kind, pin, image_id="docker-pullable://x@sha256:" + "c" * 64))
            with self.assertRaisesRegex(d.PinError, "not the pinned digest"):
                d.check_live(kind, pin, *live(kind, pin, ready=False))
            with self.assertRaisesRegex(d.PinError, "no Deployment"):
                d.check_live(kind, pin, None, {"items": []})
            deployment, pods = live(kind, pin)
            deployment["status"]["readyReplicas"] = 0
            with self.assertRaisesRegex(d.PinError, "Rollout incomplete"):
                d.check_live(kind, pin, deployment, pods)

    def test_not_promoted_compares_nothing(self):
        self.assertIn("nothing to compare", d.check_live("ui", d.load("ui"), None, {"items": []}))


class DeliveryTests(unittest.TestCase):
    def read(self, path):
        return (ROOT / path).read_text(encoding="utf-8")

    def test_prod_values_are_ati_and_grant_no_one(self):
        values = yaml.safe_load(self.read("ci/deploy/prod/cropsown-dashboard.yaml"))
        self.assertRegex(values["host"], d.HOST)
        self.assertEqual(values["iam"], {"url": "https://staff-iam-oan.ati.gov.et", "cookieDomain": ".ati.gov.et"})
        self.assertEqual(values["iamSetup"]["grantUsers"], [])
        self.assertEqual(values["ecrPullSecret"], {"enabled": False})
        self.assertEqual(values["imagePullSecrets"], [{"name": "ecr-creds"}])
        self.assertEqual(values["ingress"]["public"]["existingGateway"], d.GATEWAY)
        self.assertNotIn("image", values)
        self.assertNotRegex(yaml.safe_dump(values), r"oanstaging|development")

    def test_prod_deploy_checks_both_pins_first_and_delivers_the_ui_last(self):
        script = self.read("ci/deploy/deploy-prod.sh")
        order = ["dashboard_prod.py api check", "dashboard_prod.py ui check", "dashboard_prod.py api values",
                 "dashboard_prod.py api check-render", 'if [ "${DRY_RUN:-0}" = 1 ]',
                 "DRY_RUN=1 bash ci/deploy/deploy-prod-dashboard-ui.sh", "--atomic --wait --timeout 30m",
                 "bash ci/dashboard/verify-prod.sh api", "\nbash ci/deploy/deploy-prod-dashboard-ui.sh"]
        positions = [script.index(step) for step in order]
        self.assertEqual(positions, sorted(positions))
        self.assertLess(script.index("dashboard_prod.py ui check"), script.index("== running release"))

    def test_ui_deploy_checks_the_render_before_helm_changes_anything(self):
        script = self.read("ci/deploy/deploy-prod-dashboard-ui.sh")
        order = ["python3 ci/deploy/dashboard_prod.py ui promoted", "check-cluster prod", 'sh "$work/install/hosts-check.sh"',
                 "python3 ci/deploy/dashboard_prod.py ui check-render", 'if [ "${DRY_RUN:-0}" = 1 ]', "--reset-values --atomic --wait",
                 "bash ci/dashboard/verify-prod.sh ui"]
        positions = [script.index(step) for step in order]
        self.assertEqual(positions, sorted(positions))

    def test_promotion_is_an_operator_action_on_main_that_reads_staging_and_never_builds(self):
        operator = self.read("ci/pipelines/operator.groovy")
        self.assertIn("? ['dashboard-api-promote-main', 'dashboard-ui-promote-main', 'prod-dry-run', 'prod-deploy']", operator)
        self.assertIn("promote ? 'dashboard-promote' : environment", operator)
        pipeline = self.read("ci/pipelines/dashboard-promote.groovy")
        self.assertIn("staging-rke2-kubeconfig", pipeline)
        self.assertNotIn("prod-crop-kubeconfig", pipeline)
        promote = self.read("ci/dashboard/promote-main.sh")
        self.assertFalse(re.search(r"docker (buildx )?build ", promote))
        self.assertIn("must reach staging only", promote)


if __name__ == "__main__":
    unittest.main()
