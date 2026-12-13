"""The committed central-chart pin: exact oan-helm commit, consistent between archive and public values."""
import json
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ci" / "deploy"))
import oan_chart  # noqa: E402

PIN = json.loads((Path(__file__).resolve().parents[1] / "ci" / "deploy" / "oan-chart.json").read_text(encoding="utf-8"))
COMMIT = re.compile(r"oan-helm/([0-9a-f]{40})/")


class CommittedPinTests(unittest.TestCase):
    def test_registry_pin_is_valid_and_values_come_from_the_same_commit(self):
        registry = oan_chart.validate_pin(PIN["registry"])
        self.assertEqual(COMMIT.search(registry["repository"]).group(1), COMMIT.search(registry["values"]["url"]).group(1))

    def test_registry_pin_includes_the_ten_digit_farmer_overlay(self):
        # Head of oan-helm main when the pin was last moved (60d00d4): it still has the dev Crop overlay that sets
        # the farmer ID length to 10 (oan-helm #326) and adds the Farmer lookup settings (oan-helm #363).
        registry = PIN["registry"]
        self.assertEqual(COMMIT.search(registry["repository"]).group(1), "e6c420d2fcb2bd5b6b9be01137b62fe204bd0062")
        self.assertEqual(registry["values"]["sha256"], "b7f4a1dd6aa6dd1143cab1bd7ac7ac13fad226be13a20a0565264b504aa33c2f")

    def test_chart_archive_and_environment_are_unchanged(self):
        registry = PIN["registry"]
        self.assertEqual(registry["version"], "1.0.0-dev.25")
        self.assertEqual(registry["sha256"], "fa20102e863fc8d6133c66d7a95d67f2584210090893ddd64792aec9a3816b62")
        self.assertEqual(registry["environment"], "dev")
        self.assertFalse(oan_chart.is_deployable(registry, "staging"))

    def test_dashboard_pin_is_untouched(self):
        dashboard = PIN["dashboard"]
        self.assertEqual(COMMIT.search(dashboard["repository"]).group(1), "0e3be00c81b122d005a42b4f536ef37e3ccd9692")
        self.assertEqual(dashboard["sha256"], "3126720aef8d5ce9314195c8b253a4886d5c6c7e757a104af0303a0c617de064")


if __name__ == "__main__":
    unittest.main()
