-- g2p_register_schemas: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."g2p_register_schemas" ("register_id","deduplicate_schema","search_result_schema","filter_schema") VALUES
('0c0343ca-bac1-5c41-ae5d-72476fa21033','[
 {"weight": 0.4, "field_name": "commodity", "match_type": "exact"},
 {"weight": 0.3, "field_name": "season", "match_type": "exact"},
 {"weight": 0.3, "field_name": "land_uuid", "match_type": "exact"}
]','[
 {"order": 1, "field_name": "commodity", "display_label": "Commodity"},
 {"order": 2, "field_name": "season", "display_label": "Season"},
 {"order": 3, "field_name": "planned_area", "display_label": "Planned area"},
 {"order": 4, "field_name": "expected_yield", "display_label": "Expected yield"}
]','[
 {
  "order": 1,
  "field_name": "commodity",
  "filter_type": "select",
  "display_label": "Commodity",
  "allowed_operators": ["eq"]
 },
 {"order": 2, "field_name": "season", "filter_type": "select", "display_label": "Season", "allowed_operators": ["eq"]}
]'),
('17cab427-590c-5db2-b6dc-5e224de97f65','[
 {"weight": 0.4, "field_name": "infestation_type", "match_type": "exact"},
 {"weight": 0.6, "field_name": "observation_date", "match_type": "exact"}
]','[
 {"order": 1, "field_name": "infestation_type", "display_label": "Infestation type"},
 {"order": 2, "field_name": "severity_level", "display_label": "Severity"},
 {"order": 3, "field_name": "observation_date", "display_label": "Observed on"}
]','[
 {
  "order": 1,
  "field_name": "infestation_type",
  "filter_type": "select",
  "display_label": "Infestation type",
  "allowed_operators": ["eq"]
 },
 {
  "order": 2,
  "field_name": "severity_level",
  "filter_type": "select",
  "display_label": "Severity",
  "allowed_operators": ["eq"]
 }
]'),
('62098187-a3f7-517a-be6d-b25da981153e','[
 {"weight": 0.6, "field_name": "cluster_name", "match_type": "fuzzy"},
 {"weight": 0.4, "field_name": "season", "match_type": "exact"}
]','[
 {"order": 1, "field_name": "cluster_name", "display_label": "Cluster name"},
 {"order": 2, "field_name": "season", "display_label": "Season"},
 {"order": 3, "field_name": "cluster_area_hectare", "display_label": "Cluster area (hectares)"},
 {"order": 4, "field_name": "cluster_status", "display_label": "Cluster status"}
]','[
 {
  "order": 1,
  "field_name": "cluster_status",
  "filter_type": "select",
  "display_label": "Cluster status",
  "allowed_operators": ["eq"]
 },
 {
  "order": 2,
  "field_name": "agro_ecological_zone",
  "filter_type": "select",
  "display_label": "Agro-ecological zone",
  "allowed_operators": ["eq"]
 }
]'),
('6b06a95a-9a6c-5a33-a33d-c1625716c59c','[
 {"weight": 0.25, "field_name": "fayda_fan_id", "match_type": "exact"},
 {"weight": 0.25, "field_name": "farmer_id", "match_type": "exact"},
 {"weight": 0.25, "field_name": "crop_year", "match_type": "exact"},
 {"weight": 0.25, "field_name": "production_season", "match_type": "exact"}
]','[
 {"order": 1, "field_name": "farmer_name", "display_label": "Farmer name"},
 {"order": 2, "field_name": "farmer_id", "display_label": "Farmer ID"},
 {"order": 3, "field_name": "region_name", "display_label": "Region"},
 {"order": 4, "field_name": "zone_name", "display_label": "Zone"},
 {"order": 5, "field_name": "woreda_name", "display_label": "Woreda"},
 {"order": 6, "field_name": "kebele_name", "display_label": "Kebele"},
 {"order": 7, "field_name": "fayda_fan_id", "display_label": "Fayda Alias Number (FAN)"},
 {"order": 8, "field_name": "crop_year", "display_label": "Crop year"},
 {"order": 9, "field_name": "status", "display_label": "Status"}
]','[
 {
  "order": 1,
  "field_name": "crop_year",
  "filter_type": "dropdown",
  "display_label": "Crop year",
  "options_source": [
   {"label": "2019 Ethiopian calendar (2026)", "value": "2026"},
   {"label": "2020 Ethiopian calendar (2027)", "value": "2027"}
  ],
  "allowed_operators": ["eq", "in"]
 },
 {
  "order": 2,
  "field_name": "production_season",
  "filter_type": "dropdown",
  "display_label": "Production season",
  "options_source": [
   {"label": "Meher (main rains)", "value": "SEASON_MEHER"},
   {"label": "Belg (short rains)", "value": "SEASON_BELG"},
   {"label": "Irrigation (dry season)", "value": "SEASON_IRRIGATION"}
  ],
  "allowed_operators": ["eq", "in"]
 },
 {
  "order": 3,
  "field_name": "record_status",
  "filter_type": "dropdown",
  "display_label": "Status",
  "options_source": [{"label": "Active", "value": "ACTIVE"}, {"label": "Inactive", "value": "INACTIVE"}],
  "allowed_operators": ["eq", "in"]
 },
 {
  "order": 4,
  "field_name": "region",
  "filter_type": "dropdown",
  "display_label": "Region",
  "options_source": [
   {"label": "Addis Ababa", "value": "ET14"},
   {"label": "Afar", "value": "ET02"},
   {"label": "Amhara", "value": "ET03"},
   {"label": "Benishangul-Gumuz", "value": "ET06"},
   {"label": "Central Ethiopia", "value": "ET07"},
   {"label": "Dire Dawa", "value": "ET15"},
   {"label": "Gambela", "value": "ET12"},
   {"label": "Harari", "value": "ET13"},
   {"label": "Oromia", "value": "ET04"},
   {"label": "Sidama", "value": "ET16"},
   {"label": "Somali", "value": "ET05"},
   {"label": "South Ethiopia People", "value": "ET08"},
   {"label": "South West Ethiopia People", "value": "ET11"},
   {"label": "Tigray", "value": "ET01"}
  ],
  "allowed_operators": ["eq", "in"]
 },
 {
  "order": 5,
  "field_name": "zone_name",
  "filter_type": "text",
  "display_label": "Zone",
  "allowed_operators": ["contains", "eq"]
 },
 {
  "order": 6,
  "field_name": "woreda_name",
  "filter_type": "text",
  "display_label": "Woreda",
  "allowed_operators": ["contains", "eq"]
 },
 {
  "order": 7,
  "field_name": "kebele_name",
  "filter_type": "text",
  "display_label": "Kebele",
  "allowed_operators": ["contains", "eq"]
 },
 {
  "order": 8,
  "field_name": "farmer_id",
  "filter_type": "text",
  "display_label": "Farmer ID",
  "allowed_operators": ["eq"]
 },
 {
  "order": 9,
  "field_name": "fayda_fan_id",
  "filter_type": "text",
  "display_label": "Fayda Alias Number (FAN)",
  "allowed_operators": ["eq"]
 }
]'),
('b9beb11f-45a7-5ad0-adde-eace5e1b6b27','[
 {"weight": 0.5, "field_name": "commodity", "match_type": "exact"},
 {"weight": 0.5, "field_name": "season", "match_type": "exact"}
]','[
 {"order": 1, "field_name": "commodity", "display_label": "Commodity"},
 {"order": 2, "field_name": "season", "display_label": "Season"},
 {"order": 3, "field_name": "actual_yield", "display_label": "Actual yield"},
 {"order": 4, "field_name": "yield_per_ha", "display_label": "Yield per hectare"}
]','[
 {
  "order": 1,
  "field_name": "commodity",
  "filter_type": "select",
  "display_label": "Commodity",
  "allowed_operators": ["eq"]
 },
 {
  "order": 2,
  "field_name": "growth_stage",
  "filter_type": "select",
  "display_label": "Growth stage",
  "allowed_operators": ["eq"]
 }
]'),
('c40d0a7c-9f31-5c89-9743-e83d6d6c7683','[
 {"weight": 0.5, "field_name": "harvest_date", "match_type": "exact"},
 {"weight": 0.5, "field_name": "qty_harvested", "match_type": "exact"}
]','[
 {"order": 1, "field_name": "commodity", "display_label": "Commodity"},
 {"order": 2, "field_name": "harvest_date", "display_label": "Harvest date"},
 {"order": 3, "field_name": "area_harvested", "display_label": "Area harvested"},
 {"order": 4, "field_name": "qty_harvested", "display_label": "Quantity harvested"}
]','[
 {
  "order": 1,
  "field_name": "crop_maturity_status",
  "filter_type": "select",
  "display_label": "Maturity status",
  "allowed_operators": ["eq"]
 }
]'),
('c9ee1d48-93b5-52d5-a8fc-280266a39c10','[
 {"weight": 0.5, "field_name": "commodity", "match_type": "exact"},
 {"weight": 0.5, "field_name": "actual_cultivation_date", "match_type": "exact"}
]','[
 {"order": 1, "field_name": "commodity", "display_label": "Commodity"},
 {"order": 2, "field_name": "land_prep_method", "display_label": "Land preparation"},
 {"order": 3, "field_name": "actual_crop_area", "display_label": "Actual crop area"}
]','[
 {
  "order": 1,
  "field_name": "commodity",
  "filter_type": "select",
  "display_label": "Commodity",
  "allowed_operators": ["eq"]
 },
 {
  "order": 2,
  "field_name": "land_prep_method",
  "filter_type": "select",
  "display_label": "Land preparation",
  "allowed_operators": ["eq"]
 }
]'),
('ee41a5f0-a5b6-5a9c-a853-f5c728e4d4b2','[
 {"weight": 0.4, "field_name": "commodity", "match_type": "exact"},
 {"weight": 0.3, "field_name": "season", "match_type": "exact"},
 {"weight": 0.3, "field_name": "sowing_date", "match_type": "exact"}
]','[
 {"order": 1, "field_name": "commodity", "display_label": "Commodity"},
 {"order": 2, "field_name": "season", "display_label": "Season"},
 {"order": 3, "field_name": "area_sown", "display_label": "Area sown"}
]','[
 {
  "order": 1,
  "field_name": "commodity",
  "filter_type": "select",
  "display_label": "Commodity",
  "allowed_operators": ["eq"]
 }
]'),
('fa120001-0000-4000-8000-000000000001','[]','[
 {"order": 1, "field_name": "farmer_id", "display_label": "Farmer ID"},
 {"order": 2, "field_name": "gender", "display_label": "Gender"}
]','[
 {
  "order": 1,
  "field_name": "record_status",
  "filter_type": "dropdown",
  "display_label": "Status",
  "options_source": [{"label": "Active", "value": "ACTIVE"}, {"label": "Inactive", "value": "INACTIVE"}],
  "allowed_operators": ["eq", "in"]
 },
 {
  "order": 2,
  "field_name": "region_id",
  "filter_type": "dropdown",
  "display_label": "Region",
  "options_source": [
   {"label": "Addis Ababa", "value": "ET14"},
   {"label": "Afar", "value": "ET02"},
   {"label": "Amhara", "value": "ET03"},
   {"label": "Benishangul-Gumuz", "value": "ET06"},
   {"label": "Central Ethiopia", "value": "ET07"},
   {"label": "Dire Dawa", "value": "ET15"},
   {"label": "Gambela", "value": "ET12"},
   {"label": "Harari", "value": "ET13"},
   {"label": "Oromia", "value": "ET04"},
   {"label": "Sidama", "value": "ET16"},
   {"label": "Somali", "value": "ET05"},
   {"label": "South Ethiopia People", "value": "ET08"},
   {"label": "South West Ethiopia People", "value": "ET11"},
   {"label": "Tigray", "value": "ET01"}
  ],
  "allowed_operators": ["eq", "in"]
 },
 {
  "order": 3,
  "field_name": "zone_name",
  "filter_type": "text",
  "display_label": "Zone",
  "allowed_operators": ["contains", "eq"]
 },
 {
  "order": 4,
  "field_name": "woreda_name",
  "filter_type": "text",
  "display_label": "Woreda",
  "allowed_operators": ["contains", "eq"]
 },
 {
  "order": 5,
  "field_name": "kebele_name",
  "filter_type": "text",
  "display_label": "Kebele",
  "allowed_operators": ["contains", "eq"]
 },
 {
  "order": 6,
  "field_name": "farmer_id",
  "filter_type": "text",
  "display_label": "Farmer ID",
  "allowed_operators": ["eq"]
 },
 {
  "order": 7,
  "field_name": "fayda_fan_id",
  "filter_type": "text",
  "display_label": "Fayda Alias Number (FAN)",
  "allowed_operators": ["eq"]
 }
]')
ON CONFLICT ("register_id") DO UPDATE SET "deduplicate_schema" = EXCLUDED."deduplicate_schema", "search_result_schema" = EXCLUDED."search_result_schema", "filter_schema" = EXCLUDED."filter_schema";
