"""Unit tests for connector-chart/files/apply_definitions.py (no network, no cluster)."""

import importlib.util
import json
import pathlib
import ssl
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("apply_definitions", ROOT / "connector-chart/files/apply_definitions.py")
ad = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ad)

RECEIVER = {
    "name": "Receiver", "platform": "internal_registry", "transport_type": "websub",
    "g2p_sender_id": "S", "g2p_register_mnemonic": "Farmer", "webhook_path_slug": "slug-1",
    "webhook_secret_from": {"secret": "s", "key": "k"},
    "source_config": {"hub_url": "http://hub", "topics": ["t"]},
}
ROW = {"connector_id": "abc", "name": "Receiver", "platform": "internal_registry",
       "transport_type": "websub", "g2p_sender_id": "S", "g2p_register_mnemonic": "Farmer",
       "webhook_path_slug": "slug-1", "source_config_json": '{"topics": ["t"], "hub_url": "http://hub"}'}


class SecretTests(unittest.TestCase):
    def test_kubernetes_secret_read_uses_cluster_ca_and_tls_1_2(self):
        create_context = ssl.create_default_context
        with (mock.patch("builtins.open", mock.mock_open(read_data="fixture")),
              mock.patch.object(ad.ssl, "create_default_context", side_effect=lambda cafile: create_context()) as tls,
              mock.patch.object(ad, "http", return_value=(200, {"data": {"key": "Zml4dHVyZQ=="}})) as http):
            ref = {"namespace": "example", "name": "example", "key": "key"}
            self.assertEqual(ad.read_client_secret({"clientSecret": ref}), "fixture")
        tls.assert_called_once_with(cafile=f"{ad.SA_DIR}/ca.crt")
        context = http.call_args.kwargs["context"]
        self.assertEqual(context.minimum_version, ssl.TLSVersion.TLSv1_2)
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)


class PlanTests(unittest.TestCase):
    def test_create_when_missing(self):
        plan = ad.plan_definition(RECEIVER, 0, [], {"CD_0_WEBHOOK_SECRET": "x"})
        self.assertEqual(plan["action"], "create")
        self.assertEqual(plan["body"]["webhook_secret"], "x")
        self.assertEqual(json.loads(plan["body"]["source_config_json"])["topics"], ["t"])

    def test_create_without_secret_fails(self):
        with self.assertRaises(ad.ApplyError):
            ad.plan_definition(RECEIVER, 0, [], {})

    def test_existing_keeps_stored_secret_when_env_empty(self):
        plan = ad.plan_definition(RECEIVER, 0, [ROW], {})
        self.assertNotIn("webhook_secret", plan["body"])
        self.assertEqual(plan["notes"]["missing_secrets"], ["webhook_secret"])

    def test_unchanged_ignores_json_key_order(self):
        plan = ad.plan_definition(RECEIVER, 0, [ROW], {})
        self.assertEqual(plan["action"], "unchanged")

    def test_patch_on_difference(self):
        changed = dict(RECEIVER, source_config={"hub_url": "http://hub", "topics": ["u"]})
        plan = ad.plan_definition(changed, 0, [ROW], {})
        self.assertEqual(plan["action"], "patch")
        self.assertEqual(plan["changed"], ["source_config_json"])

    def test_patch_when_secret_present(self):
        plan = ad.plan_definition(RECEIVER, 0, [ROW], {"CD_0_WEBHOOK_SECRET": "x"})
        self.assertEqual(plan["action"], "patch")

    def test_transport_change_is_refused(self):
        with self.assertRaises(ad.ApplyError):
            ad.plan_definition(dict(RECEIVER, transport_type="webhook"), 0, [ROW], {})

    def test_match_by_previous_name_and_slug(self):
        renamed = dict(RECEIVER, name="New", previous_names=["Receiver"])
        self.assertEqual(ad.find_existing(renamed, [ROW])["connector_id"], "abc")
        by_slug = dict(RECEIVER, name="Other")
        self.assertEqual(ad.find_existing(by_slug, [ROW])["connector_id"], "abc")

    def test_auth_secret_all_or_nothing(self):
        odk = {"name": "ODK", "platform": "odk_central", "transport_type": "odk_central",
               "g2p_sender_id": "L", "g2p_register_mnemonic": "L",
               "auth_secret_from": {"email": {}, "password": {}}}
        body, notes = ad.desired_body(odk, 2, {"CD_2_AUTH_EMAIL": "e"})
        self.assertNotIn("auth_secret_json", body)
        self.assertEqual(notes["missing_secrets"], ["auth_secret_json"])
        body, _ = ad.desired_body(odk, 2, {"CD_2_AUTH_EMAIL": "e", "CD_2_AUTH_PASSWORD": "p"})
        self.assertEqual(json.loads(body["auth_secret_json"]), {"email": "e", "password": "p"})

    def test_plain_auth_values_go_with_the_secret_fields(self):
        kafka = {"name": "iFarm", "platform": "ifarm", "transport_type": "kafka_consumer",
                 "g2p_sender_id": "L", "g2p_register_mnemonic": "L",
                 "auth_values": {"username": "u", "sasl_mechanism": "SCRAM-SHA-512"},
                 "auth_secret_from": {"password": {}}}
        body, notes = ad.desired_body(kafka, 3, {})
        self.assertNotIn("auth_secret_json", body)
        self.assertEqual(notes["missing_secrets"], ["auth_secret_json"])
        body, _ = ad.desired_body(kafka, 3, {"CD_3_AUTH_PASSWORD": "p"})
        self.assertEqual(json.loads(body["auth_secret_json"]),
                         {"username": "u", "sasl_mechanism": "SCRAM-SHA-512", "password": "p"})

    def test_subscription_rules(self):
        self.assertTrue(ad.wants_subscription(RECEIVER))
        self.assertFalse(ad.wants_subscription(dict(RECEIVER, subscribe=False)))
        self.assertFalse(ad.wants_subscription(dict(RECEIVER, enabled=False)))
        self.assertFalse(ad.wants_subscription(dict(RECEIVER, transport_type="odk_central")))


class MainTests(unittest.TestCase):
    def run_main(self, rows, definitions, retired=()):
        calls = []

        def fake_http(method, url, token=None, body=None, **kw):
            calls.append((method, url.split("//", 1)[1].split("/", 1)[1], body))
            if method == "GET" and url.endswith("/connectors"):
                return 200, rows
            if method == "POST" and url.endswith("/connectors"):
                return 201, {"connector_id": "new1"}
            if url.endswith("sync-subscriptions"):
                return 200, {"all_subscribe_ok": True, "topics_attempted": ["t"], "hub_url": "h"}
            return 200, {}

        config = {"apiBase": "http://api", "adminAuth": {"enabled": False},
                  "definitions": definitions, "retired": list(retired)}
        with mock.patch.object(ad, "http", fake_http), mock.patch.object(ad, "wait_for_api"), \
                mock.patch.object(ad, "open", mock.mock_open(read_data=json.dumps(config)), create=True), \
                mock.patch.dict(ad.os.environ, {"CD_0_WEBHOOK_SECRET": "x"}):
            code = ad.main()
        return code, calls

    def test_create_then_subscribe(self):
        code, calls = self.run_main([], [RECEIVER])
        self.assertEqual(code, 0)
        self.assertEqual([c[0] for c in calls], ["GET", "POST", "POST"])
        self.assertTrue(calls[2][1].endswith("connectors/new1/websub/sync-subscriptions"))

    def test_second_run_patches_and_subscribes_again(self):
        code, calls = self.run_main([ROW], [RECEIVER])
        self.assertEqual(code, 0)
        self.assertEqual([c[0] for c in calls], ["GET", "PATCH", "POST"])

    def test_retired_row_is_deleted_and_missing_one_is_not(self):
        other = dict(ROW, connector_id="old", name="Old")
        code, calls = self.run_main([ROW, other], [], retired=["Old", "Gone"])
        self.assertEqual(code, 0)
        self.assertEqual([c[0] for c in calls], ["GET", "DELETE"])

    def test_failure_returns_nonzero(self):
        code, _ = self.run_main([], [dict(RECEIVER, g2p_sender_id=None)])
        self.assertEqual(code, 1)


class ValuesTests(unittest.TestCase):
    def test_definitions_files_hold_no_secret_values_and_names_are_unique(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML not installed")
        for name in ("definitions.newdev.yaml", "definitions.staging.yaml"):
            data = yaml.safe_load((ROOT / name).read_text())["connectorDefinitions"]
            names = [d["name"] for d in data["definitions"]]
            self.assertEqual(len(names), len(set(names)), name)
            slugs = [d["webhook_path_slug"] for d in data["definitions"] if d.get("webhook_path_slug")]
            self.assertEqual(len(slugs), len(set(slugs)), name)
            for d in data["definitions"]:
                self.assertNotIn("webhook_secret", d)
                self.assertNotIn("auth_secret_json", d)
                if d["transport_type"] == "websub":
                    self.assertIn(d["webhook_path_slug"], d["source_config"]["callback_url"])


if __name__ == "__main__":
    unittest.main()


class DeclaredDataModelTests(unittest.TestCase):
    """Each declared definition names a data model the registry seed defines; the partner API answers
    DATA_MODEL_NOT_FOUND (HTTP 500) for any other, so every submission of that definition fails."""

    META = ROOT.parents[1] / "cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data"

    def test_every_data_model_is_seeded(self):
        import yaml
        seeded = " ".join(p.read_text(encoding="utf-8") for p in self.META.rglob("*.sql"))
        for env in ("newdev", "staging"):
            values = yaml.safe_load((ROOT / f"definitions.{env}.yaml").read_text(encoding="utf-8"))
            definitions = values.get("connectorDefinitions", values).get("definitions", [])
            self.assertTrue(definitions, env)
            for d in definitions:
                with self.subTest(env=env, definition=d["name"]):
                    self.assertIn(f"'{d['data_model_mnemonic']}'", seeded)
                    self.assertNotEqual(d["data_model_mnemonic"], "CSR_DATA_MODEL")

    def test_odk_forms_use_the_odk_intake_model_on_both_environments(self):
        import yaml
        for env in ("newdev", "staging"):
            values = yaml.safe_load((ROOT / f"definitions.{env}.yaml").read_text(encoding="utf-8"))
            definitions = values.get("connectorDefinitions", values).get("definitions", [])
            odk = [d for d in definitions if d["platform"] == "odk_central"]
            self.assertEqual(len(odk), 4, env)
            self.assertEqual({d["data_model_mnemonic"] for d in odk}, {"ODK_TO_CROP_INTAKE"}, env)

    def test_ifarm_activities_come_from_kafka_once_each_and_finished_only(self):
        import jmespath
        import yaml
        values = yaml.safe_load((ROOT / "definitions.staging.yaml").read_text(encoding="utf-8"))
        ifarm = next(d for d in values["connectorDefinitions"]["definitions"] if d["platform"] == "ifarm")
        cfg = ifarm["source_config"]
        self.assertEqual((ifarm["transport_type"], ifarm["data_model_mnemonic"]), ("kafka_consumer", "IFARM_TO_CROP_INTAKE"))
        self.assertEqual(ifarm["g2p_sender_id"], "Crop_sown_partner_internal")
        self.assertIs(cfg["sign_registry_payload"], True)
        self.assertIs(cfg["hold_while_registry_unreachable"], True)
        self.assertEqual(cfg["idempotency_key_path"], "event_id")
        self.assertEqual(set(ifarm["auth_secret_from"]), {"password", "ssl_ca_pem"})
        taken = {(share, moment) for share in ("planning", "sowing", "cultivation", "harvesting")
                 for moment in ("planned", "started", "completed", "deleted")
                 if jmespath.search(cfg["accept_when"], {"share_id": share, "moment": moment})}
        self.assertEqual(taken, {("planning", "planned"), ("sowing", "completed"),
                                 ("cultivation", "completed"), ("harvesting", "completed")})
        production = {(moment, event) for moment in ("planned", "changed", "completed", "deleted")
                      for event in ("production.record.created", "production.record.approved")
                      if jmespath.search(cfg["accept_when"], {"share_id": "production", "moment": moment, "event_type": event})}
        self.assertEqual({event for _, event in production}, {"production.record.approved"})

    def test_odk_deliveries_are_signed_as_the_crop_partner(self):
        import yaml
        for env in ("newdev", "staging"):
            values = yaml.safe_load((ROOT / f"definitions.{env}.yaml").read_text(encoding="utf-8"))
            definitions = values["connectorDefinitions"]["definitions"]
            for d in [d for d in definitions if d["platform"] == "odk_central"]:
                with self.subTest(env=env, definition=d["name"]):
                    self.assertEqual(d["g2p_sender_id"], "Crop_sown_partner_internal")
                    self.assertIs(d["source_config"]["sign_registry_payload"], True)
        # The connector signs message.payload, so that is what the Partner API has to verify.
        paths = (self.META / "registry-inbound-message-rules/incoming_model_key_paths.sql").read_text(encoding="utf-8")
        row = next(line for line in paths.splitlines() if "'odk_to_crop_intake_key_path'" in line)
        self.assertIn("'$.body.header.signature','$.body.message.payload'", row)
