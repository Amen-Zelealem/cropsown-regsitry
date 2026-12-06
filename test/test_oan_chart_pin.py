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
        # oan-helm #326 merge commit; its dev Crop overlay sets the farmer ID length to 10.
        registry = PIN["registry"]
        self.assertEqual(COMMIT.search(registry["repository"]).group(1), "a138433e8824b720d63e09bedf0a2086b38ae52e")
        self.assertEqual(registry["values"]["sha256"], "be8ac077ceb0895262de7ac9ee790eacc0f402bcc055f15bebcc693c6f854c44")

    def test_chart_archive_and_environment_are_unchanged(self):
        registry = PIN["registry"]
        self.assertEqual(registry["version"], "1.0.0-dev.20")
        self.assertEqual(registry["sha256"], "ca90d0c35dde61923953488a7d149fadd8d6ae5bc77401bc7ab48e848bb9a726")
        self.assertEqual(registry["environment"], "dev")
        self.assertFalse(oan_chart.is_deployable(registry, "staging"))

    def test_dashboard_pin_is_untouched(self):
        dashboard = PIN["dashboard"]
        self.assertEqual(COMMIT.search(dashboard["repository"]).group(1), "0e3be00c81b122d005a42b4f536ef37e3ccd9692")
        self.assertEqual(dashboard["sha256"], "3126720aef8d5ce9314195c8b253a4886d5c6c7e757a104af0303a0c617de064")


if __name__ == "__main__":
    unittest.main()
