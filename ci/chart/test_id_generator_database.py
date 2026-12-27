"""The ID generator's DB_NAME, DB_USER and password Secret as the chart renders them.

A changed DB_NAME points the ID generator at another database, so its sequences start again and can issue IDs
twice. The deploy guard refuses such a change; this test fails it at review. The chart renders
<release>_idgenerator unless an environment file sets registry.idgenerator.global.idGeneratorDB.
"""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

CHART = Path(__file__).resolve().parents[2] / "helm" / "openg2p-cropsown-registry"
HELM = os.environ.get("HELM", "helm")
RELEASE = "cropsown-registry"
NAME = RELEASE.replace("-", "_")


def id_generator_env(*values):
    command = [HELM, "template", RELEASE, str(CHART), "--namespace", "oan-check"]
    with tempfile.TemporaryDirectory() as directory:
        for index, data in enumerate(values):
            path = Path(directory) / f"values-{index}.yaml"
            path.write_text(yaml.safe_dump(data), encoding="utf-8")
            command += ["-f", str(path)]
        result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
    if result.returncode:
        raise AssertionError(result.stderr)
    [deployment] = [document for document in yaml.safe_load_all(result.stdout)
                    if document and document["kind"] == "Deployment"
                    and document["metadata"]["name"] == RELEASE + "-id-generator"]
    [container] = deployment["spec"]["template"]["spec"]["containers"]
    return {entry["name"]: entry for entry in container["env"] if entry["name"].startswith("DB_")}


class IdGeneratorDatabase(unittest.TestCase):
    def test_default_render_is_the_release_named_database_and_a_secret_reference(self):
        env = id_generator_env()
        self.assertEqual(env["DB_NAME"], {"name": "DB_NAME", "value": NAME + "_idgenerator"})
        self.assertEqual(env["DB_USER"], {"name": "DB_USER", "value": NAME + "_idgenerator_user"})
        self.assertEqual(env["DB_PASSWORD"]["valueFrom"]["secretKeyRef"],
                         {"name": RELEASE + "-idgenerator", "key": RELEASE + "-idgenerator-db-user"})


if __name__ == "__main__":
    unittest.main()
