"""The planning, cultivation and harvest reporting views the Crop dashboard reads."""
import re
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SQL = (ROOT / "docker" / "db-seed" / "reporting_views.sql").read_text()
VIEWS = {
    "cs_rpt_planning": "g2p_register_plannings",
    "cs_rpt_cultivation": "g2p_register_cultivations",
    "cs_rpt_harvest": "g2p_register_harvests",
}
# What the API's WHERE clause filters on, so one clause works on every view.
FILTER_COLUMNS = (
    "record_status", "crop_sown_record_status", "status", "crop_year", "production_season",
    "farmer_key", "commodity", "commodity_name",
    "region_code", "zone_code", "woreda_code", "kebele_code",
    "region_name", "zone_name", "woreda_name", "kebele_name",
)


def view_sql(view):
    start = SQL.index(f"CREATE MATERIALIZED VIEW {view} AS")
    return SQL[start:SQL.index(";\n", start)]


class PlanHarvestViewsTests(unittest.TestCase):
    def test_each_view_is_dropped_created_and_indexed_idempotently(self):
        for view in VIEWS:
            self.assertIn(f"DROP MATERIALIZED VIEW IF EXISTS {view}", SQL)
            self.assertIn(f"CREATE UNIQUE INDEX IF NOT EXISTS {view}_pk ON {view}", SQL)
        self.assertLess(SQL.index("CREATE MATERIALIZED VIEW cs_rpt_crop_sown"),
                        SQL.index("CREATE MATERIALIZED VIEW cs_rpt_planning"))

    def test_each_view_reads_its_register_table_and_only_active_lines(self):
        for view, table in VIEWS.items():
            body = view_sql(view)
            self.assertIn(f"FROM {table} ", body)
            self.assertRegex(body, r"WHERE \w+\.record_status = 'ACTIVE'")

    def test_each_view_carries_the_columns_the_dashboard_filters_on(self):
        for view in VIEWS:
            body = view_sql(view)
            for column in FILTER_COLUMNS:
                self.assertRegex(body, rf"\b{column}\b", f"{view}.{column}")

    def test_measures_are_named_with_their_unit(self):
        self.assertIn("AS planned_area_ha", view_sql("cs_rpt_planning"))
        self.assertIn("AS expected_yield_qtl", view_sql("cs_rpt_planning"))
        self.assertIn("AS forecast_production_qtl", view_sql("cs_rpt_planning"))
        self.assertIn("AS actual_crop_area_ha", view_sql("cs_rpt_cultivation"))
        self.assertIn("AS area_harvested_ha", view_sql("cs_rpt_harvest"))
        self.assertIn("AS qty_harvested_qtl", view_sql("cs_rpt_harvest"))

    def test_a_clustered_harvest_falls_back_to_its_cluster_figures(self):
        body = view_sql("cs_rpt_harvest")
        self.assertIn("hv.cluster_area_harvested", body)
        self.assertIn("hv.cluster_qty_harvested", body)

    def test_no_personal_data_is_carried(self):
        for view in VIEWS:
            body = view_sql(view)
            for column in ("land_id", "latitude", "longitude"):
                self.assertNotRegex(body, rf"\b\w+\.{column}\b", f"{view}.{column}")

    def test_the_hook_waits_for_the_tables_the_views_read(self):
        hook = (ROOT / "helm/openg2p-cropsown-registry/templates/reporting-views.yaml").read_text()
        for table in VIEWS.values():
            self.assertIn("'" + table + "'", hook)

    def test_crop_sown_view_carries_crop_year_display_label(self):
        body = view_sql("cs_rpt_crop_sown")
        self.assertIn("AS crop_year,", body)
        self.assertIn("AS crop_year_name,", body)
        self.assertIn("LEFT JOIN cs_rpt_attribute_labels cy ON cy.value_id = cs.crop_year", body)

    def test_the_block_does_not_touch_the_sowing_view(self):
        block = SQL[SQL.index("DROP MATERIALIZED VIEW IF EXISTS cs_rpt_planning"):]
        self.assertNotIn("cs_rpt_sowing", re.sub(r"--[^\n]*", "", block))


if __name__ == "__main__":
    unittest.main()
