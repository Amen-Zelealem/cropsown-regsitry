"""The db-seed image must carry the reporting views the Helm hook applies."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "docker" / "db-seed"


class DbSeedReportingViewsTests(unittest.TestCase):
    def test_dockerfile_copies_reporting_views_after_seed_cleanup(self):
        text = (SEED / "Dockerfile").read_text()
        copy = "COPY docker/db-seed/reporting_views.sql /seed/reporting_views.sql"
        self.assertIn(copy, text)
        self.assertGreater(text.index(copy), text.index("rm -rf /seed/"))

    def test_reporting_views_are_idempotent_and_named_for_dashboard(self):
        sql = (SEED / "reporting_views.sql").read_text()
        for view in ("cs_rpt_crop_sown", "cs_rpt_sowing"):
            self.assertIn(f"DROP MATERIALIZED VIEW IF EXISTS {view}", sql)
            self.assertIn(f"CREATE MATERIALIZED VIEW {view}", sql)
        self.assertNotIn("\r", sql)
        for line in sql.splitlines():
            if line.startswith("CREATE") and "INDEX" in line:
                self.assertIn("IF NOT EXISTS", line)

    def test_the_hook_waits_for_every_table_the_views_read(self):
        # Crop staging 33: the hook waited only for g2p_register_cultivations, which an older register
        # already has, and then failed on g2p_attribute_values before staff-api had migrated.
        import re
        sql = (SEED / "reporting_views.sql").read_text()
        hook = (ROOT / "helm/openg2p-cropsown-registry/templates/reporting-views.yaml").read_text()
        for table in sorted(set(re.findall(r"\b(?:FROM|JOIN)\s+(g2p_\w+)", sql))):
            self.assertIn("'" + table + "'", hook, table)

    def test_the_views_do_not_need_the_legacy_attribute_table(self):
        # Crop staging 53: a register installed on the current platform has no g2p_attribute_values, so the
        # hook waited for it until it gave up. Labels go through cs_rpt_attribute_labels, empty without it.
        sql = (SEED / "reporting_views.sql").read_text()
        hook = (ROOT / "helm/openg2p-cropsown-registry/templates/reporting-views.yaml").read_text()
        self.assertNotIn("JOIN g2p_attribute_values", sql)
        self.assertIn("to_regclass('public.g2p_attribute_values') IS NOT NULL", sql)
        self.assertIn("WHERE false", sql)
        self.assertNotIn("'g2p_attribute_values'", hook)
        self.assertLess(sql.index("CREATE VIEW cs_rpt_attribute_labels"), sql.index("CREATE MATERIALIZED VIEW cs_rpt_crop_sown"))

    def _ownership_block(self):
        sql = (SEED / "reporting_views.sql").read_text()
        start = sql.index("LEFT JOIN LATERAL (")
        return sql[start:sql.index(") o ON true")]

    def test_ownership_comes_from_planning_first_then_cultivation_sowing_harvest(self):
        # Staging holds ownership on Planning rows only: cultivations are empty and no sowings exist yet.
        block = self._ownership_block()
        order = [block.index(t) for t in (
            "FROM g2p_register_plannings pl", "FROM g2p_register_cultivations cu",
            "NULLIF(TRIM(sw.ownership_type), '')", "FROM g2p_register_harvests hv")]
        self.assertEqual(order, sorted(order))
        for marker in ("1 AS stage", "''), 2,", "''), 3, true, true", "''), 4,"):
            self.assertIn(marker, block)
        self.assertIn("ORDER BY src.stage, src.same_land DESC, src.same_crop DESC, src.created_at DESC", block)

    def test_ownership_ignores_empty_values_and_inactive_rows(self):
        block = self._ownership_block()
        self.assertIn("WHERE src.ownership_type IS NOT NULL", block)
        for alias in ("pl", "cu", "hv"):
            self.assertIn(f"{alias}.record_status = 'ACTIVE'", block)
            self.assertIn(f"{alias}.link_internal_record_id = sw.link_internal_record_id", block)

    def test_owned_matches_owner_spellings_case_insensitively(self):
        sql = (SEED / "reporting_views.sql").read_text()
        self.assertIn("LOWER(o.ownership_type) IN ('owner', 'owned', 'ownership_type_owner')", sql)

    def test_clustered_area_counts_when_area_sown_is_empty(self):
        sql = (SEED / "reporting_views.sql").read_text()
        self.assertIn("COALESCE(sw.area_sown, sw.cluster_area_sown)::numeric(18, 6) AS area_sown_ha", sql)

    def test_lands_without_sowing_line_get_a_row_from_planning(self):
        sql = (SEED / "reporting_views.sql").read_text()
        tail = sql[sql.index("UNION ALL\n-- Lands with a planning row"):]
        self.assertIn("FROM g2p_register_plannings pl", tail)
        self.assertIn("'planning:' || pl.internal_record_id", tail)
        self.assertIn("WHERE NOT EXISTS", tail)
        self.assertIn("sw.land_id IS NOT DISTINCT FROM pl.land_id", tail)
        self.assertIn("NULL::numeric(18, 6)", tail)


if __name__ == "__main__":
    unittest.main()
