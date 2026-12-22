"""Render this repository's registry chart templates on their own, without the platform subchart."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import yaml

CHART = Path(__file__).resolve().parents[2] / "helm" / "openg2p-cropsown-registry"
HELM = os.environ.get("HELM", "helm")


def values():
    return yaml.safe_load((CHART / "values.yaml").read_text(encoding="utf-8"))


def render(templates, data, *args):
    """Helm output for the named templates of the chart, rendered with `data` as values."""
    with tempfile.TemporaryDirectory() as directory:
        fixture = Path(directory)
        (fixture / "templates").mkdir()
        for name in templates:
            shutil.copyfile(CHART / "templates" / name, fixture / "templates" / name)
        (fixture / "Chart.yaml").write_text("apiVersion: v2\nname: contract\nversion: 1.0.0+test\n")
        (fixture / "values.yaml").write_text(yaml.safe_dump(data))
        return subprocess.run([HELM, "template", "owned", str(fixture), *args],
                              capture_output=True, text=True, encoding="utf-8")


class ChartContracts(unittest.TestCase):
    def documents(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        return [document for document in yaml.safe_load_all(result.stdout) if document]

    def test_the_celery_worker_replaces_its_database_connections_at_every_use(self):
        # Its task modules run on separate event loops and share the pool.
        self.assertEqual(values()["registry"]["celeryWorker"]["envVars"]["REGISTRY_CELERY_WORKERS_DB_POOL_RECYCLE"], "0")

    def test_celery_beat_waits_for_its_configured_redis_broker(self):
        broker = "REGISTRY_CELERY_BEAT_CELERY_BROKER_URL"
        for override in (None, "rediss://custom-redis.example:6380/2"):
            with self.subTest(broker=override):
                command = [HELM, "template", "oan-check", str(CHART), "--namespace", "oan-check"]
                if override:
                    command += ["--set-string", f"registry.celeryBeat.envVars.{broker}={override}"]
                result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
                deployment, = [
                    doc for doc in self.documents(result)
                    if doc["kind"] == "Deployment"
                    and doc["spec"]["selector"]["matchLabels"].get("app.kubernetes.io/component")
                    == "celery-beat-producer"
                ]
                pod = deployment["spec"]["template"]["spec"]
                init, = [container for container in pod["initContainers"] if container["name"] == "wait-for-redis"]
                env, = [entry for entry in pod["containers"][0]["env"] if entry["name"] == broker]
                self.assertEqual(init["env"], [env])
                self.assertEqual(env["value"], override or "redis://oan-check-redis-master:6379/0")
                self.assertIn(f'"${broker}" PING', init["args"][0])
                self.assertIn("= PONG", init["args"][0])

    def test_a_failed_startup_migration_fails_the_pod_and_the_init_waits_for_the_grant(self):
        command = [HELM, "template", "oan-check", str(CHART), "--namespace", "oan-check"]
        result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
        for component, module, prefix, env in (
            ("staff-portal-api", "openg2p_registry_staff_api", "STAFF_PORTAL", "REGISTRY_STAFF_PORTAL_API"),
            ("partner-api", "openg2p_registry_partner_api", "PARTNER", "REGISTRY_PARTNER_API"),
        ):
            with self.subTest(component=component):
                deployment, = [
                    doc for doc in self.documents(result)
                    if doc["kind"] == "Deployment"
                    and doc["spec"]["selector"]["matchLabels"].get("app.kubernetes.io/component") == component
                ]
                pod = deployment["spec"]["template"]["spec"]
                container = pod["containers"][0]
                self.assertEqual(container["command"], ["sh", "-c"])
                start, = container["args"]
                self.assertTrue(start.startswith(f"python3 -m {module}.main migrate && exec "), start)
                self.assertNotIn(";", start)
                init, = [item for item in pod["initContainers"] if item["name"] == "postgres-checker"]
                wait = init["args"][1]
                self.assertIn("has_schema_privilege(current_user,'public','CREATE')", wait)
                self.assertIn(f'PGPASSWORD="${{{env}_DB_PASSWORD}}"', wait)
                self.assertNotIn("pg_isready", wait)
                names = {entry["name"] for entry in init["env"]}
                self.assertLessEqual({f"{env}_DB_{key}" for key in ("HOSTNAME", "USERNAME", "PASSWORD", "DBNAME")}, names)
                self.assertTrue(all("value" not in entry for entry in init["env"] if entry["name"].endswith("_DB_PASSWORD")))

    def test_odk_geo_sync_is_off_by_default_and_reads_its_password_from_a_secret(self):
        data = values()
        self.assertFalse(data["odkGeoSync"]["enabled"])
        self.assertFalse(data["odkGeoSync"]["runOnInstall"])
        data["odkGeoSync"].update(
            enabled=True, runOnInstall=True,
            image={"repository": "example.invalid/odk-geo-sync", "tag": "source-123", "digest": ""},
            odk={"url": "https://central.example.invalid", "projectId": "5",
                 "credentialsSecret": {"name": "registry-central", "emailKey": "email", "passwordKey": "password"}})
        documents = self.documents(render(("odk-geo-sync.yaml", "_oan.tpl"), data))
        self.assertEqual({document["kind"] for document in documents}, {"CronJob", "Job"})
        cron = next(document for document in documents if document["kind"] == "CronJob")
        self.assertEqual(cron["spec"]["concurrencyPolicy"], "Forbid")
        container = cron["spec"]["jobTemplate"]["spec"]["template"]["spec"]["containers"][0]
        self.assertTrue(container["securityContext"]["readOnlyRootFilesystem"])
        self.assertFalse(container["securityContext"]["allowPrivilegeEscalation"])
        env = {item["name"]: item for item in container["env"]}
        self.assertEqual(env["ODK_CENTRAL_PASSWORD"]["valueFrom"]["secretKeyRef"]["name"], "registry-central")
        self.assertNotIn("value", env["ODK_CENTRAL_PASSWORD"])
        self.assertEqual(env["ODK_PROJECT_ID"]["value"], "5")

    def test_staff_access_job_is_opt_in_and_refuses_an_incomplete_setup(self):
        data = {"registry": {"dbSeed": {"image": {"repository": "example.invalid/seed", "tag": "fixture"}}},
                "staffAccess": dict(values()["staffAccess"], enabled=False, existingSecret="fixture-secret", policyKeys=["fixture-policy"])}
        template = ("staff-access-job.yaml",)
        self.assertEqual(self.documents(render(template, data)), [])
        data["staffAccess"]["enabled"] = True
        job = self.documents(render(template, data))[0]
        container = job["spec"]["template"]["spec"]["containers"][0]
        self.assertEqual(container["command"], ["python3", "/seed/staff_access.py"])
        self.assertEqual(container["envFrom"][0]["secretRef"]["name"], "fixture-secret")
        self.assertFalse(job["spec"]["template"]["spec"]["automountServiceAccountToken"])
        self.assertEqual({item["name"]: item["value"] for item in container["env"]}["STAFF_SEED_REGISTRY"], "cropsown")
        for broken in ({"existingSecret": ""}, {"policyKeys": []}):
            self.assertNotEqual(render(template, dict(data, staffAccess=dict(data["staffAccess"], **broken))).returncode, 0)

    def test_dashboard_api_requires_authentication_and_pins_its_image(self):
        data = values()
        data["dashboardApi"].update(
            enabled=True, image={"repository": "example.invalid/api", "digest": "sha256:" + "a" * 64},
            imagePullSecrets=[{"name": "preserved-pull"}], envFrom=[{"secretRef": {"name": "preserved-env"}}])
        data["dashboardApi"]["auth"]["issuer"] = "https://iam.verification.invalid/realms/staff"
        templates = ("_oan.tpl", "_reporting.tpl", "dashboard-api.yaml")
        deployment = next(d for d in self.documents(render(templates, data)) if d["kind"] == "Deployment")
        pod = deployment["spec"]["template"]["spec"]
        container = pod["containers"][0]
        env = {item["name"]: item for item in container["env"]}
        self.assertEqual(env["AUTH_ENABLED"]["value"], "true")
        self.assertEqual(env["AUTH_ROLE"]["value"], "charts:read")
        self.assertEqual(container["image"], "example.invalid/api@sha256:" + "a" * 64)
        self.assertEqual(pod["imagePullSecrets"], [{"name": "preserved-pull"}])
        self.assertEqual(container["envFrom"], [{"secretRef": {"name": "preserved-env"}}])
        self.assertIn("secretKeyRef", env["PGPASSWORD"]["valueFrom"])
        for setting, message in (
                ("dashboardApi.auth.enabled=false", "require dashboardApi.auth.enabled=true"),
                ("dashboardApi.env.AUTH_ENABLED=false", "reserved authentication settings")):
            rejected = render(templates, data, "--set", setting)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn(message, rejected.stderr)
        rejected = render(templates, data, "--set", "dashboardApi.auth.issuer=,dashboardApi.auth.iamUrl=")
        self.assertIn("issuer or dashboardApi.auth.iamUrl is required", rejected.stderr)

    def test_keycloak_defaults_inherit_subchart_and_follow_global_overrides(self):
        raw_values = (CHART / "values.yaml").read_text(encoding="utf-8")
        self.assertNotIn("keycloak.development.oanstaging.com", raw_values)
        data = values()
        for key in (
            "keycloakBaseUrl",
            "keycloakIssuerUrl",
            "keycloakExternalIssuerUrl",
            "masterDataTokenUrl",
        ):
            self.assertNotIn(key, data["global"])

        def container_env(docs, suffix, container_name):
            deployment = next(
                d for d in docs
                if d["kind"] == "Deployment" and d["metadata"]["name"].endswith(suffix)
            )
            container = next(
                c for c in deployment["spec"]["template"]["spec"]["containers"]
                if c["name"] == container_name
            )
            return {item["name"]: item.get("value") for item in container.get("env", [])}

        def render_full(*extra_args):
            return self.documents(subprocess.run(
                [
                    HELM, "template", "oan-check", str(CHART),
                    "--namespace", "oan-check", *extra_args,
                ],
                capture_output=True, text=True, encoding="utf-8",
            ))

        def assert_keycloak_env(docs, base_url, issuer_url):
            token_url = f"{issuer_url}/protocol/openid-connect/token"
            expected = (
                ("-staff-portal-api", "staff-portal-api", "KEYCLOAK_BASE_URL", base_url),
                ("-staff-portal-api", "staff-portal-api",
                 "REGISTRY_STAFF_PORTAL_API_MASTER_DATA_TOKEN_URL", token_url),
                ("-partner-api", "partner-api", "KEYCLOAK_BASE_URL", base_url),
                ("-partner-api", "partner-api",
                 "REGISTRY_PARTNER_API_MASTER_DATA_TOKEN_URL", token_url),
                ("-celery-worker", "celery-worker", "KEYCLOAK_BASE_URL", base_url),
                ("-celery-worker", "celery-worker",
                 "REGISTRY_CELERY_WORKERS_AWE_TOKEN_ISSUER_BASE_URL", base_url),
                ("-celery-worker", "celery-worker",
                 "REGISTRY_CELERY_WORKERS_AWE_TOKEN_URL", token_url),
                ("-staff-portal-ui", "staff-portal-ui",
                 "KEYCLOAK_LOGOUT_URL", f"{issuer_url}/protocol/openid-connect/logout"),
            )
            for suffix, container, env_name, wanted in expected:
                with self.subTest(container=container, env=env_name, base=base_url):
                    self.assertEqual(container_env(docs, suffix, container)[env_name], wanted)

        default_base = "https://keycloak.oan-check.openg2p.org"
        default_issuer = f"{default_base}/realms/staff"
        default_render = subprocess.run(
            [HELM, "template", "oan-check", str(CHART), "--namespace", "oan-check"],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertNotIn("keycloak.development.oanstaging.com", default_render.stdout)
        assert_keycloak_env(self.documents(default_render), default_base, default_issuer)

        override_base = "https://keycloak.example.invalid"
        override_issuer = f"{override_base}/realms/custom"
        assert_keycloak_env(
            render_full(
                "--set-string", f"global.keycloakBaseUrl={override_base}",
                "--set-string", f"global.keycloakIssuerUrl={override_issuer}",
            ),
            override_base,
            override_issuer,
        )

        dash_data = values()
        dash_data["dashboardApi"].update(
            enabled=True,
            image={"repository": "example.invalid/api", "digest": "sha256:" + "a" * 64},
        )
        dash_docs = self.documents(render(
            ("_oan.tpl", "_reporting.tpl", "dashboard-api.yaml"),
            dash_data, "--namespace", "oan-check",
        ))
        self.assertEqual(
            container_env(dash_docs, "-dashboard-api", "dashboard-api")["AUTH_ISSUER"],
            default_issuer,
        )

        sync_data = values()
        sync_data["odkGeoSync"].update(
            enabled=True,
            image={"repository": "example.invalid/sync", "digest": "sha256:" + "a" * 64},
            masterData={
                **sync_data["odkGeoSync"]["masterData"],
                "clientId": "test-client",
                "clientSecret": {"name": "test-secret", "key": "client_secret"},
            },
            odk={
                **sync_data["odkGeoSync"]["odk"],
                "url": "https://odk.example.invalid",
                "projectId": 1,
                "credentialsSecret": {
                    "name": "odk-secret", "emailKey": "email", "passwordKey": "password",
                },
            },
        )
        sync_docs = self.documents(render(
            ("_oan.tpl", "odk-geo-sync.yaml"), sync_data, "--namespace", "oan-check",
        ))
        sync_job = next(d for d in sync_docs if d["kind"] == "CronJob")
        sync_pod = sync_job["spec"]["jobTemplate"]["spec"]["template"]["spec"]
        sync_env = {item["name"]: item.get("value") for item in sync_pod["containers"][0]["env"]}
        self.assertEqual(
            sync_env["MDS_TOKEN_URL"], f"{default_issuer}/protocol/openid-connect/token"
        )


if __name__ == "__main__":
    unittest.main()
