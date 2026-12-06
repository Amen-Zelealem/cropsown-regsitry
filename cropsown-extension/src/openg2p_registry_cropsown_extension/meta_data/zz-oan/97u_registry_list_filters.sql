-- Registry lists: the filters and the ID column.
--
-- Filters. The platform list filters a register on the columns its filter_schema
-- names, with static options only (no cascading between filters; Clear all is
-- the platform's own). The Crop Sown list offered seasons as CROP_SEASON_MEHER,
-- CROP_SEASON_BELG and CROP_SEASON_BEGA, while every record holds the Master
-- Data CROP_SEASON codes the forms write (SEASON_MEHER, SEASON_BELG,
-- SEASON_IRRIGATION), so a season filter found nothing. The season options are
-- now those codes, with the pack's labels.
--
-- Location: Region is a list of the Master Data regions (level 1 of the ETH-OAN
-- geography, by P-code, the value the record stores). Zone, Woreda and Kebele
-- are text filters on the stored names: the static list a dropdown needs would
-- be 101 zones, 1,138 woredas and 17,833 kebeles, all shown whatever the region.
-- Status filters the record status (Active, Inactive); without it the platform
-- shows active records only.
--
-- The schema is written whole, so the list is the same on a new database and on
-- one seeded from older metadata (ON CONFLICT DO NOTHING kept older schemas).
-- At most 10 filters per register (the platform's limit).

UPDATE "public"."g2p_register_schemas"
SET "filter_schema" = '[
 {"field_name": "crop_year", "display_label": "Crop year", "filter_type": "text", "order": 1, "allowed_operators": ["eq"]},
 {"field_name": "production_season", "display_label": "Production season", "filter_type": "dropdown", "order": 2, "allowed_operators": ["eq", "in"],
  "options_source": [{"label": "Meher (main rains)", "value": "SEASON_MEHER"}, {"label": "Belg (short rains)", "value": "SEASON_BELG"}, {"label": "Irrigation (dry season)", "value": "SEASON_IRRIGATION"}]},
 {"field_name": "record_status", "display_label": "Status", "filter_type": "dropdown", "order": 3, "allowed_operators": ["eq", "in"],
  "options_source": [{"label": "Active", "value": "ACTIVE"}, {"label": "Inactive", "value": "INACTIVE"}]},
 {"field_name": "region", "display_label": "Region", "filter_type": "dropdown", "order": 4, "allowed_operators": ["eq", "in"],
  "options_source": [{"label": "Addis Ababa", "value": "ET14"}, {"label": "Afar", "value": "ET02"}, {"label": "Amhara", "value": "ET03"}, {"label": "Benishangul-Gumuz", "value": "ET06"}, {"label": "Central Ethiopia", "value": "ET07"}, {"label": "Dire Dawa", "value": "ET15"}, {"label": "Gambela", "value": "ET12"}, {"label": "Harari", "value": "ET13"}, {"label": "Oromia", "value": "ET04"}, {"label": "Sidama", "value": "ET16"}, {"label": "Somali", "value": "ET05"}, {"label": "South Ethiopia People", "value": "ET08"}, {"label": "South West Ethiopia People", "value": "ET11"}, {"label": "Tigray", "value": "ET01"}]},
 {"field_name": "zone_name", "display_label": "Zone", "filter_type": "text", "order": 5, "allowed_operators": ["contains", "eq"]},
 {"field_name": "woreda_name", "display_label": "Woreda", "filter_type": "text", "order": 6, "allowed_operators": ["contains", "eq"]},
 {"field_name": "kebele_name", "display_label": "Kebele", "filter_type": "text", "order": 7, "allowed_operators": ["contains", "eq"]},
 {"field_name": "farmer_id", "display_label": "Farmer ID", "filter_type": "text", "order": 8, "allowed_operators": ["eq"]},
 {"field_name": "fayda_fan_id", "display_label": "Fayda FAN ID", "filter_type": "text", "order": 9, "allowed_operators": ["eq"]}
]'::json
WHERE "register_id" = (SELECT "register_id" FROM "public"."g2p_register_definitions" WHERE "register_mnemonic" = 'CropSown');

-- The Farmers list had no filters. Its records keep the region P-code in region_id.
UPDATE "public"."g2p_register_schemas"
SET "filter_schema" = '[
 {"field_name": "record_status", "display_label": "Status", "filter_type": "dropdown", "order": 1, "allowed_operators": ["eq", "in"],
  "options_source": [{"label": "Active", "value": "ACTIVE"}, {"label": "Inactive", "value": "INACTIVE"}]},
 {"field_name": "region_id", "display_label": "Region", "filter_type": "dropdown", "order": 2, "allowed_operators": ["eq", "in"],
  "options_source": [{"label": "Addis Ababa", "value": "ET14"}, {"label": "Afar", "value": "ET02"}, {"label": "Amhara", "value": "ET03"}, {"label": "Benishangul-Gumuz", "value": "ET06"}, {"label": "Central Ethiopia", "value": "ET07"}, {"label": "Dire Dawa", "value": "ET15"}, {"label": "Gambela", "value": "ET12"}, {"label": "Harari", "value": "ET13"}, {"label": "Oromia", "value": "ET04"}, {"label": "Sidama", "value": "ET16"}, {"label": "Somali", "value": "ET05"}, {"label": "South Ethiopia People", "value": "ET08"}, {"label": "South West Ethiopia People", "value": "ET11"}, {"label": "Tigray", "value": "ET01"}]},
 {"field_name": "zone_name", "display_label": "Zone", "filter_type": "text", "order": 3, "allowed_operators": ["contains", "eq"]},
 {"field_name": "woreda_name", "display_label": "Woreda", "filter_type": "text", "order": 4, "allowed_operators": ["contains", "eq"]},
 {"field_name": "kebele_name", "display_label": "Kebele", "filter_type": "text", "order": 5, "allowed_operators": ["contains", "eq"]},
 {"field_name": "farmer_id", "display_label": "Farmer ID", "filter_type": "text", "order": 6, "allowed_operators": ["eq"]},
 {"field_name": "fayda_fan_id", "display_label": "Fayda FAN ID", "filter_type": "text", "order": 7, "allowed_operators": ["eq"]}
]'::json
WHERE "register_id" = (SELECT "register_id" FROM "public"."g2p_register_definitions" WHERE "register_mnemonic" = 'Farmer');

-- ID column. Every register list heads its functional ID column with the one core
-- translation "id", whatever the register. It said "Crop sown ID", so the Farmers
-- list showed Farmer IDs under "Crop sown ID". The platform has no per-register
-- key for that header, so it says "ID": on the Crop Sown list the values are Crop
-- sown IDs (REG/S1/...), on the Farmers list Farmer IDs. Every language.
UPDATE "public"."registry_languages"
SET "core_translation" = (COALESCE("core_translation"::jsonb, '{}'::jsonb) || '{"id": "ID"}'::jsonb)::json;
