-- Crop Sown Registry reporting layer
-- =============================================================================
-- Flattens the register into small, indexed materialized views that the
-- cropsown-registry-dashboard-api service reads. That service reads ONLY these
-- views, never the g2p_register_* tables, so a change to the register's schema
-- is absorbed here, in the repository that owns the schema.
--
--   cs_rpt_crop_sown  one row per farmer-plot-season registration
--                     (g2p_register_crop_sowns): geography, workflow status,
--                     lifecycle stage, season and year.
--   cs_rpt_sowing     one row per sowing line (g2p_register_sowings): crop,
--                     area sown in hectares, sowing date, pest flag and the
--                     plot's ownership type, with the registration's
--                     geography, status and farmer carried down.
--
-- Geography
-- ---------
-- A registration stores each level as a lookup key (REGION_ET04) plus its
-- display name (region_name). The P-code the dashboards filter and draw maps by
-- is the key without its level prefix (ET04).
--
-- Ownership
-- ---------
-- The plot's ownership type is held on several stages, and which one is filled
-- depends on how the record was entered. Each sowing line takes the first
-- non-empty value from its registration's ACTIVE rows, in this order:
--   1. planning (same Land ID preferred), where staff capture the land first
--   2. cultivation
--   3. the sowing line itself
--   4. harvest
-- Within a stage a row for the same Land ID, then the same crop, then the
-- newest wins. Empty strings count as missing. A line with none has NULL
-- ownership and the dashboard reports it as Unknown.
--
-- Area
-- ----
-- area_sown is captured in hectares (the sowing form has no unit field); a
-- clustered line holds its area in cluster_area_sown instead, used when
-- area_sown is empty. area_sown_ha is the column to aggregate, so a unit can be
-- introduced here later without touching the dashboards.
--
-- Lands not sown yet
-- ------------------
-- A planning row whose Land ID has no sowing line in the same registration adds
-- one row of its own, with its ownership but no crop and no area, so the land
-- owned and tenure charts count the land before anything is sown.
--
-- Personal data
-- -------------
-- None. Farmer, surveyor and supervisor names, phone numbers, GPS points and
-- ids are not carried. A farmer is counted through farmer_key, a one-way hash
-- of the farmer's Farmer ID (farmer_id, the link to the Farmer Registry), so "how many farmers" is answerable without the id. Farmer attributes (name, gender, district)
-- are not held by this registry; a dashboard that needs them reads the Farmer Registry's own
-- reporting view through the dashboard-api, joined on the Farmer ID.
--
-- Record status
-- -------------
-- Every row is kept, whatever its record_status: the service counts ACTIVE
-- records by default and needs the others for a status breakdown.
--
-- Refresh
-- -------
-- Materialized, so Postgres never updates them on its own. The reporting job
-- re-applies this file on every install/upgrade; a CronJob refreshes them in
-- dependency order (cs_rpt_crop_sown before cs_rpt_sowing, which reads it).
-- CONCURRENTLY needs the unique indexes created below.
-- =============================================================================

DROP MATERIALIZED VIEW IF EXISTS cs_rpt_sowing CASCADE;
DROP MATERIALIZED VIEW IF EXISTS cs_rpt_crop_sown CASCADE;

-- ---------------------------------------------------------------------------
-- Labels
-- ---------------------------------------------------------------------------
-- The older platform kept list values in g2p_attribute_values; the current one
-- serves them from Master Data and does not create that table (a register
-- installed fresh on it has none). Labels come from that table where it
-- exists; elsewhere the label views are empty and every *_name column falls
-- back to the stored code or name.
DROP VIEW IF EXISTS cs_rpt_attribute_labels CASCADE;
DO $$
BEGIN
  IF to_regclass('public.g2p_attribute_values') IS NOT NULL THEN
    EXECUTE 'CREATE VIEW cs_rpt_attribute_labels AS SELECT value_id::text AS value_id, value_display::text AS value_display FROM public.g2p_attribute_values';
  ELSE
    EXECUTE 'CREATE VIEW cs_rpt_attribute_labels AS SELECT NULL::text AS value_id, NULL::text AS value_display WHERE false';
  END IF;
END $$;

-- ---------------------------------------------------------------------------
-- Registrations
-- ---------------------------------------------------------------------------
CREATE MATERIALIZED VIEW cs_rpt_crop_sown AS
SELECT
    cs.internal_record_id                                   AS crop_sown_id,
    cs.record_status,
    NULLIF(TRIM(cs.status), '')                             AS status,
    NULLIF(TRIM(cs.lifecycle_stage), '')                    AS lifecycle_stage,
    NULLIF(TRIM(cs.crop_year), '')                          AS crop_year,
    COALESCE(NULLIF(TRIM(cy.value_display), ''), NULLIF(TRIM(cs.crop_year), '')) AS crop_year_name,
    NULLIF(TRIM(cs.production_season), '')                  AS production_season,
    COALESCE(NULLIF(TRIM(ps.value_display), ''), NULLIF(TRIM(cs.production_season), '')) AS production_season_name,
    cs.created_at::date                                     AS registration_date,
    md5(COALESCE(NULLIF(cs.farmer_id, ''),
                 NULLIF(cs.fayda_fan_id, ''), cs.internal_record_id)) AS farmer_key,

    COALESCE(NULLIF(TRIM(cs.region_name), ''), NULLIF(TRIM(gr.value_display), ''), NULLIF(TRIM(cs.region), '')) AS region_name,
    COALESCE(NULLIF(TRIM(cs.zone_name), ''),   NULLIF(TRIM(gz.value_display), ''), NULLIF(TRIM(cs.zone), ''))   AS zone_name,
    COALESCE(NULLIF(TRIM(cs.woreda_name), ''), NULLIF(TRIM(gw.value_display), ''), NULLIF(TRIM(cs.woreda), '')) AS woreda_name,
    COALESCE(NULLIF(TRIM(cs.kebele_name), ''), NULLIF(TRIM(gk.value_display), ''), NULLIF(TRIM(cs.kebele), '')) AS kebele_name,
    NULLIF(regexp_replace(TRIM(cs.region), '^[A-Za-z]+[-_]', ''), '') AS region_code,
    NULLIF(regexp_replace(TRIM(cs.zone),   '^[A-Za-z]+[-_]', ''), '') AS zone_code,
    NULLIF(regexp_replace(TRIM(cs.woreda), '^[A-Za-z]+[-_]', ''), '') AS woreda_code,
    NULLIF(regexp_replace(TRIM(cs.kebele), '^[A-Za-z]+[-_]', ''), '') AS kebele_code
FROM g2p_register_crop_sowns cs
LEFT JOIN cs_rpt_attribute_labels cy ON cy.value_id = cs.crop_year
LEFT JOIN cs_rpt_attribute_labels ps ON ps.value_id = cs.production_season
LEFT JOIN cs_rpt_attribute_labels gr ON gr.value_id = cs.region
LEFT JOIN cs_rpt_attribute_labels gz ON gz.value_id = cs.zone
LEFT JOIN cs_rpt_attribute_labels gw ON gw.value_id = cs.woreda
LEFT JOIN cs_rpt_attribute_labels gk ON gk.value_id = cs.kebele;

CREATE UNIQUE INDEX IF NOT EXISTS cs_rpt_crop_sown_pk ON cs_rpt_crop_sown (crop_sown_id);
CREATE INDEX IF NOT EXISTS cs_rpt_crop_sown_geo_idx ON cs_rpt_crop_sown (region_code, zone_code, woreda_code, kebele_code);

-- ---------------------------------------------------------------------------
-- Sowing lines
-- ---------------------------------------------------------------------------
CREATE MATERIALIZED VIEW cs_rpt_sowing AS
SELECT
    sw.internal_record_id                                   AS sowing_id,
    c.crop_sown_id,
    sw.record_status,
    c.record_status                                         AS crop_sown_record_status,
    c.status,
    c.lifecycle_stage,
    c.crop_year,
    c.production_season,
    c.farmer_key,

    NULLIF(TRIM(sw.commodity), '')                          AS commodity,
    COALESCE(NULLIF(TRIM(cm.value_display), ''), NULLIF(TRIM(sw.commodity), '')) AS commodity_name,
    NULLIF(TRIM(sw.season), '')                             AS season,
    COALESCE(NULLIF(TRIM(se.value_display), ''), NULLIF(TRIM(sw.season), ''))    AS season_name,
    COALESCE(sw.area_sown, sw.cluster_area_sown)::numeric(18, 6) AS area_sown_ha,
    sw.sowing_date,
    COALESCE(sw.sowing_date, c.registration_date)           AS recorded_on,
    sw.has_pest_disease,
    o.ownership_type,
    COALESCE(NULLIF(TRIM(ow.value_display), ''), o.ownership_type) AS ownership_type_name,
    (LOWER(o.ownership_type) IN ('owner', 'owned', 'ownership_type_owner')) AS is_owned,

    c.region_name, c.zone_name, c.woreda_name, c.kebele_name,
    c.region_code, c.zone_code, c.woreda_code, c.kebele_code
FROM g2p_register_sowings sw
JOIN cs_rpt_crop_sown c ON c.crop_sown_id = sw.link_internal_record_id
LEFT JOIN LATERAL (
    SELECT src.ownership_type
    FROM (
        SELECT NULLIF(TRIM(pl.ownership_type), '') AS ownership_type, 1 AS stage,
               (pl.land_id IS NOT DISTINCT FROM sw.land_id) AS same_land,
               (pl.commodity IS NOT DISTINCT FROM sw.commodity) AS same_crop, pl.created_at
        FROM g2p_register_plannings pl
        WHERE pl.link_internal_record_id = sw.link_internal_record_id AND pl.record_status = 'ACTIVE'
        UNION ALL
        SELECT NULLIF(TRIM(cu.ownership_type), ''), 2,
               (cu.land_id IS NOT DISTINCT FROM sw.land_id),
               (cu.commodity IS NOT DISTINCT FROM sw.commodity), cu.created_at
        FROM g2p_register_cultivations cu
        WHERE cu.link_internal_record_id = sw.link_internal_record_id AND cu.record_status = 'ACTIVE'
        UNION ALL
        SELECT NULLIF(TRIM(sw.ownership_type), ''), 3, true, true, sw.created_at
        UNION ALL
        SELECT NULLIF(TRIM(hv.ownership_type), ''), 4,
               (hv.land_id IS NOT DISTINCT FROM sw.land_id),
               (hv.commodity IS NOT DISTINCT FROM sw.commodity), hv.created_at
        FROM g2p_register_harvests hv
        WHERE hv.link_internal_record_id = sw.link_internal_record_id AND hv.record_status = 'ACTIVE'
    ) src
    WHERE src.ownership_type IS NOT NULL
    ORDER BY src.stage, src.same_land DESC, src.same_crop DESC, src.created_at DESC
    LIMIT 1
) o ON true
LEFT JOIN cs_rpt_attribute_labels cm ON cm.value_id = sw.commodity
LEFT JOIN cs_rpt_attribute_labels se ON se.value_id = sw.season
LEFT JOIN cs_rpt_attribute_labels ow ON ow.value_id = o.ownership_type
UNION ALL
-- Lands with a planning row but no sowing line yet: one row each, so the land
-- owned and tenure charts count them. Nothing is sown, so no crop and no area.
SELECT
    'planning:' || pl.internal_record_id,
    c.crop_sown_id,
    pl.record_status,
    c.record_status,
    c.status,
    c.lifecycle_stage,
    c.crop_year,
    c.production_season,
    c.farmer_key,

    NULL, NULL,
    NULLIF(TRIM(pl.season), ''),
    COALESCE(NULLIF(TRIM(se.value_display), ''), NULLIF(TRIM(pl.season), '')),
    NULL::numeric(18, 6),
    NULL::date,
    c.registration_date,
    NULL::boolean,
    NULLIF(TRIM(pl.ownership_type), ''),
    COALESCE(NULLIF(TRIM(ow.value_display), ''), NULLIF(TRIM(pl.ownership_type), '')),
    (LOWER(NULLIF(TRIM(pl.ownership_type), '')) IN ('owner', 'owned', 'ownership_type_owner')),

    c.region_name, c.zone_name, c.woreda_name, c.kebele_name,
    c.region_code, c.zone_code, c.woreda_code, c.kebele_code
FROM g2p_register_plannings pl
JOIN cs_rpt_crop_sown c ON c.crop_sown_id = pl.link_internal_record_id
LEFT JOIN cs_rpt_attribute_labels se ON se.value_id = pl.season
LEFT JOIN cs_rpt_attribute_labels ow ON ow.value_id = NULLIF(TRIM(pl.ownership_type), '')
WHERE NOT EXISTS (
    SELECT 1 FROM g2p_register_sowings sw
    WHERE sw.link_internal_record_id = pl.link_internal_record_id
      AND sw.land_id IS NOT DISTINCT FROM pl.land_id
);

CREATE UNIQUE INDEX IF NOT EXISTS cs_rpt_sowing_pk ON cs_rpt_sowing (sowing_id);
CREATE INDEX IF NOT EXISTS cs_rpt_sowing_crop_sown_idx ON cs_rpt_sowing (crop_sown_id);
CREATE INDEX IF NOT EXISTS cs_rpt_sowing_commodity_idx ON cs_rpt_sowing (commodity);
CREATE INDEX IF NOT EXISTS cs_rpt_sowing_geo_idx ON cs_rpt_sowing (region_code, zone_code, woreda_code, kebele_code);

-- =============================================================================
-- Plan, cultivation and harvest lines
-- =============================================================================
-- One row per ACTIVE planning, cultivation and harvest line, with the
-- registration's geography, status, crop year and season carried down, the same
-- filter columns as cs_rpt_sowing so the dashboard applies one set of filters to
-- every view. Areas are hectares and quantities quintals (1 quintal = 100 kg),
-- the units the register's forms record. Retired lines are not carried.
--
--   cs_rpt_planning     planned area, expected yield and the forecast production
--   cs_rpt_cultivation  actual crop area and actual yield
--   cs_rpt_harvest      area harvested and quantity harvested
--
-- Expected yield is entered in quintals for the planning line as a whole (the
-- register's own yield performance is quantity harvested / expected yield), so
-- the forecast production of a line is that expected yield.
DROP MATERIALIZED VIEW IF EXISTS cs_rpt_planning CASCADE;
DROP MATERIALIZED VIEW IF EXISTS cs_rpt_cultivation CASCADE;
DROP MATERIALIZED VIEW IF EXISTS cs_rpt_harvest CASCADE;

CREATE MATERIALIZED VIEW cs_rpt_planning AS
SELECT
    pl.internal_record_id                                   AS planning_id,
    c.crop_sown_id,
    pl.record_status,
    c.record_status                                         AS crop_sown_record_status,
    c.status,
    c.lifecycle_stage,
    c.crop_year,
    c.production_season,
    c.farmer_key,

    NULLIF(TRIM(pl.commodity), '')                          AS commodity,
    COALESCE(NULLIF(TRIM(cm.value_display), ''), NULLIF(TRIM(pl.commodity), '')) AS commodity_name,
    NULLIF(TRIM(pl.season), '')                             AS season,
    COALESCE(NULLIF(TRIM(se.value_display), ''), NULLIF(TRIM(pl.season), ''))    AS season_name,
    pl.planned_area::numeric(18, 6)                         AS planned_area_ha,
    pl.expected_yield::numeric(18, 6)                       AS expected_yield_qtl,
    pl.expected_yield::numeric(18, 6)                       AS forecast_production_qtl,
    pl.planned_date,

    c.region_name, c.zone_name, c.woreda_name, c.kebele_name,
    c.region_code, c.zone_code, c.woreda_code, c.kebele_code
FROM g2p_register_plannings pl
JOIN cs_rpt_crop_sown c ON c.crop_sown_id = pl.link_internal_record_id
LEFT JOIN cs_rpt_attribute_labels cm ON cm.value_id = pl.commodity
LEFT JOIN cs_rpt_attribute_labels se ON se.value_id = pl.season
WHERE pl.record_status = 'ACTIVE';

CREATE UNIQUE INDEX IF NOT EXISTS cs_rpt_planning_pk ON cs_rpt_planning (planning_id);
CREATE INDEX IF NOT EXISTS cs_rpt_planning_crop_sown_idx ON cs_rpt_planning (crop_sown_id);
CREATE INDEX IF NOT EXISTS cs_rpt_planning_commodity_idx ON cs_rpt_planning (commodity);
CREATE INDEX IF NOT EXISTS cs_rpt_planning_geo_idx ON cs_rpt_planning (region_code, zone_code, woreda_code, kebele_code);

CREATE MATERIALIZED VIEW cs_rpt_cultivation AS
SELECT
    cu.internal_record_id                                   AS cultivation_id,
    c.crop_sown_id,
    cu.record_status,
    c.record_status                                         AS crop_sown_record_status,
    c.status,
    c.lifecycle_stage,
    c.crop_year,
    c.production_season,
    c.farmer_key,

    NULLIF(TRIM(cu.commodity), '')                          AS commodity,
    COALESCE(NULLIF(TRIM(cm.value_display), ''), NULLIF(TRIM(cu.commodity), '')) AS commodity_name,
    NULLIF(TRIM(cu.season), '')                             AS season,
    COALESCE(NULLIF(TRIM(se.value_display), ''), NULLIF(TRIM(cu.season), ''))    AS season_name,
    cu.actual_crop_area::numeric(18, 6)                     AS actual_crop_area_ha,
    cu.actual_yield::numeric(18, 6)                         AS actual_yield_qtl,
    cu.actual_cultivation_date                              AS cultivation_date,

    c.region_name, c.zone_name, c.woreda_name, c.kebele_name,
    c.region_code, c.zone_code, c.woreda_code, c.kebele_code
FROM g2p_register_cultivations cu
JOIN cs_rpt_crop_sown c ON c.crop_sown_id = cu.link_internal_record_id
LEFT JOIN cs_rpt_attribute_labels cm ON cm.value_id = cu.commodity
LEFT JOIN cs_rpt_attribute_labels se ON se.value_id = cu.season
WHERE cu.record_status = 'ACTIVE';

CREATE UNIQUE INDEX IF NOT EXISTS cs_rpt_cultivation_pk ON cs_rpt_cultivation (cultivation_id);
CREATE INDEX IF NOT EXISTS cs_rpt_cultivation_crop_sown_idx ON cs_rpt_cultivation (crop_sown_id);
CREATE INDEX IF NOT EXISTS cs_rpt_cultivation_commodity_idx ON cs_rpt_cultivation (commodity);
CREATE INDEX IF NOT EXISTS cs_rpt_cultivation_geo_idx ON cs_rpt_cultivation (region_code, zone_code, woreda_code, kebele_code);

-- A clustered harvest row holds its figures in the cluster_* columns; it is read
-- from them only when the independent pair is empty, as the register does.
CREATE MATERIALIZED VIEW cs_rpt_harvest AS
SELECT
    hv.internal_record_id                                   AS harvest_id,
    c.crop_sown_id,
    hv.record_status,
    c.record_status                                         AS crop_sown_record_status,
    c.status,
    c.lifecycle_stage,
    c.crop_year,
    c.production_season,
    c.farmer_key,

    NULLIF(TRIM(hv.commodity), '')                          AS commodity,
    COALESCE(NULLIF(TRIM(cm.value_display), ''), NULLIF(TRIM(hv.commodity), '')) AS commodity_name,
    (CASE WHEN hv.area_harvested IS NOT NULL OR hv.qty_harvested IS NOT NULL
          THEN hv.area_harvested ELSE hv.cluster_area_harvested END)::numeric(18, 6) AS area_harvested_ha,
    (CASE WHEN hv.area_harvested IS NOT NULL OR hv.qty_harvested IS NOT NULL
          THEN hv.qty_harvested ELSE hv.cluster_qty_harvested END)::numeric(18, 6)   AS qty_harvested_qtl,
    COALESCE(hv.harvest_date, hv.cluster_harvest_date)      AS harvest_date,

    c.region_name, c.zone_name, c.woreda_name, c.kebele_name,
    c.region_code, c.zone_code, c.woreda_code, c.kebele_code
FROM g2p_register_harvests hv
JOIN cs_rpt_crop_sown c ON c.crop_sown_id = hv.link_internal_record_id
LEFT JOIN cs_rpt_attribute_labels cm ON cm.value_id = hv.commodity
WHERE hv.record_status = 'ACTIVE';

CREATE UNIQUE INDEX IF NOT EXISTS cs_rpt_harvest_pk ON cs_rpt_harvest (harvest_id);
CREATE INDEX IF NOT EXISTS cs_rpt_harvest_crop_sown_idx ON cs_rpt_harvest (crop_sown_id);
CREATE INDEX IF NOT EXISTS cs_rpt_harvest_commodity_idx ON cs_rpt_harvest (commodity);
CREATE INDEX IF NOT EXISTS cs_rpt_harvest_geo_idx ON cs_rpt_harvest (region_code, zone_code, woreda_code, kebele_code);
