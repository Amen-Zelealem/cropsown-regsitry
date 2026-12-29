# Crop Sown bulk import from a file

The Crop Sown registry takes intakes from a CSV or Excel file through the staff portal menu **Import from file**, one entry per intake form. This page is the column specification. The blank header files are in `import-templates/`; staff get the one of the form from **Download sample file** in the **Import from file** dialog.

## How an upload is handled

1. Staff with the intake-submission edit permission upload a `.csv` or `.xlsx` file for one form.
2. The platform import worker reads the first sheet and passes every row on as one flat record.
3. A Jinja incoming template (`templates/crop_file_import_<form>_intake.j2`) maps the columns to the sections of the form. There is no Python mapping.
4. Every row becomes an intake submission. It waits for its Farmer to be approved in the Farmer registry, then goes through the two-stage approval (an officer, then a second officer; an admin can act at either stage). Nothing is written to the register directly.

## Repeated crop rows and dates

Equal crop rows are allowed in Planning, Cultivation, Sowing and Harvest for the same Land ID and season. Where a Sowing date is checked against matching Cultivation or Planning rows, or a Harvest date against matching Sowing rows, the earliest available date counts, passing over equal rows without a date. One crop record per farmer, crop year and season still applies.

Known limit: the Sowing area check adds equal Cultivation crop areas, so one Sowing row covering two equal Cultivation rows together is refused; one Sowing row for each part passes.

## File rules

- One file per form. The first row holds the column names exactly as below (letter case is ignored). A column not listed for that form fails the row, naming the unexpected columns and the sample file to use, so a file made for another form (for example a Planning file in the Cultivation import) is not imported by mistake. A file with none of the form's columns (an image or any file that is not a CSV or Excel sheet of the template) fails the row saying so. The file itself is accepted at upload and the failure shows in Incoming Messages: refusing a file at upload time needs a change in the platform. Columns may be in any order.
- One row is one intake. A planning, cultivation or sowing row can also carry up to **three child rows** of its form (clusters, cultivation clusters or infestations) in numbered column groups, see each form below. More child rows: add them in the staff portal or by change request after the intake exists.
- A blank cell means "not given". A row with a blank value the web form requires is refused (see **Refused rows** below). In the column tables, **Required** `Yes` means the value is required on a new, Independent row; where that depends on another column, the last column says when.
- A blank or missing `cluster_status` (Sowing, Harvest) counts as `INDEPENDENT`. A blank `season` (Planning, Cultivation, Sowing) means the production season.
- Location columns (region, zone, woreda, kebele; land and cluster) take the Master Data code, for example `ET04`, `100106` or `03113151299_pula_new`. A name is refused.
- Numbers use a decimal point and no thousands separator. Dates are `YYYY-MM-DD` (a time after the date is dropped, as Excel writes it). Yes/no columns take `yes`, `no`, `true`, `false`, `1` or `0`.
- Dropdown columns take the Master Data **code**, never the label. Where a column takes several values, separate them with a semicolon.
- A row with a value the register cannot take (for example a letter in a number column) fails on its own, with the column named in the error; the other rows of the file continue. Check the row errors of the upload when the count of imported rows is lower than the count in the file.
- The farmer is named by the Farmer ID or the 16-digit Fayda Alias Number (FAN); either one is enough, and a row with neither fails. A 12-digit number is refused. A row with only a FAN takes its Farmer ID from the Farmer Registry when the intake is submitted. Nothing else about the farmer is imported; the Farmer registry owns it. The `fayda_alias_number` column holds the FAN. Older files may use `fayda_id`; if both columns are present, their values must match.
- Every latitude and longitude column (land, crop and cluster) takes decimal degrees, negative values included: latitude from -90 to 90, longitude from -180 to 180. The value is kept exactly as written. A value outside the range fails the row with, for example, `column latitude must be between -90 and 90 degrees, got 95`.

## Dates entered on screen

When you fill in a date in the staff portal, pick it from the calendar in the date box. Do not type it: a typed year is
saved wrongly (2026 becomes 1906) and no message appears.

## Refused rows

The message uses the label of the web form.

| Form | Refused when blank | Message |
|---|---|---|
| All | `crop_year` | `Crop year is required` |
| All | `production_season` | `Production season is required` |
| Planning | `land_id` | `Land ID is required` |
| Planning | `commodity` | `Crop is required` |
| Cultivation | `land_id` | `Land ID is required` |
| Cultivation | `commodity`, only when `is_planning_record_created` is no | `Crop is required` |
| Sowing, Harvest (Independent) | `land_id` | `Land ID is required` |
| Sowing, Harvest (Independent) | `commodity` | `Actual crop name is required` |
| Sowing (Independent) | `area_sown` | `Area sown (hectares) is required` |
| Sowing (Independent) | `sowing_date` | `Sowing date is required` |
| Harvest (Independent) | `harvest_date` | `Harvest Date is required` |
| Harvest (Independent) | `qty_harvested` | `Quantity Harvested (quintal) is required` |
| Sowing, Harvest (Clustered) | `cluster_land_id` | `Land ID (cluster) is required` |
| Sowing (Clustered) | `cluster_season` | `Season (cluster) is required` |
| Planning | `cluster_<n>_land_id`, when the group has any value | `Land ID is required for cluster <n>` |
| Cultivation | `cluster_<n>_land_id`, when the group has any value | `Land ID is required for cultivation cluster <n>` |
| Sowing | `infestation_<n>_land_id`, when the group has any value | `Land ID is required for infestation <n>` |

A row with both `CLUSTERED` and `INDEPENDENT` needs both sets; a `CLUSTERED` row needs none of the Independent values.

Two other messages:

- A crop year that is not four digits: `Crop year must be a four-digit year, got 26`.
- A location name instead of a code: `Region needs the location code, not the name: column region, got Tigray` (the same for Zone, Woreda and Kebele, and their cluster columns).

## Planning intake (`crop_planning_intake_import_template.csv`)

Import configuration: `file_import_to_crop_planning_intake`.

| Column | Maps to | Required | Format or allowed codes |
|---|---|---|---|
| `farmer_id` | Farmer lookup (`crop_farmer_lookup`) | No | Give this or `fayda_alias_number`. FR- followed by 10 digits, for example FR-0000000001 |
| `fayda_alias_number` | Farmer lookup (`crop_farmer_lookup`) | No | Give this or `farmer_id`. The 16-digit Fayda Alias Number (FAN), digits only (spaces are dropped); older files may call this column `fayda_id` |
| `crop_year` | Production Season (`cs_intake_season`) | Yes | Stored Gregorian year code on the Master Data list CROP_YEAR (2026 or 2027, shown as 2019 Ethiopian calendar (2026) or 2020 Ethiopian calendar (2027) in the UI; see Operating notes), for example 2026 |
| `production_season` | Production Season (`cs_intake_season`) | Yes | Code from the CROP_SEASON list below. |
| `region` | Location (`cs_cropsown_location`) and the plot row | No | Master Data geo unit id (Gen1 code), for example ET04. Location code; a name is refused. |
| `zone` | Location (`cs_cropsown_location`) and the plot row | No | Master Data geo unit id (Gen1 code), for example ET0404. Location code; a name is refused. |
| `woreda` | Location (`cs_cropsown_location`) and the plot row | No | Master Data geo unit id (Gen1 code), for example ET040404. Location code; a name is refused. |
| `kebele` | Location (`cs_cropsown_location`) and the plot row | No | Master Data geo unit id (Gen1 code), for example 40404888003. Location code; a name is refused. |
| `latitude` | Location (`cs_cropsown_location`) and the plot row | No | Decimal degrees; needs the longitude too |
| `longitude` | Location (`cs_cropsown_location`) and the plot row | No | Decimal degrees; needs the latitude too |
| `land_id` | `cs_planning_details` | Yes | Plain text, as on the land certificate; only spaces is refused. Refused when blank. |
| `plot_category` | `cs_planning_details` | No | Code from the PLOT_CATEGORY list below. |
| `ownership_type` | `cs_planning_details` | No | Code from the LAND_OWNERSHIP_TYPE list below. |
| `soil_fertility_type` | `cs_planning_details` | No | Code from the SOIL_FERTILITY list below. |
| `season` | `cs_planning_details` | No | Code from the CROP_SEASON list below. Blank means the production season. |
| `commodity` | `cs_planning_details` | Yes | Code from the CROP_COMMODITY list below. Refused when blank. |
| `crop_category` | `cs_planning_details` | No | Code from the CROP_CATEGORY list below. |
| `local_name` | `cs_planning_details` | No | Text |
| `scientific_name` | `cs_planning_details` | No | Text |
| `seed_variety` | `cs_planning_details` | No | The variety (shown as "Variety"): code from the SEED_VARIETY list below. |
| `planned_fertilizer_type` | `cs_planning_details` | No | Code from the FERTILIZER_TYPE list below. |
| `water_source` | `cs_planning_details` | No | Code from the WATER_SOURCE list below. Not `rainfall` when the season is `SEASON_IRRIGATION`. |
| `water_source_method` | `cs_planning_details` | No | Code from the WATER_SOURCE_METHOD list below. |
| `water_source_frequency` | `cs_planning_details` | No | Code from the WATER_SOURCE_FREQUENCY list below. |
| `da_name` | `cs_planning_details` | No | Text |
| `da_mobile_number` | `cs_planning_details` | No | Text |
| `supervisor_name` | `cs_planning_details` | No | Text |
| `supervisor_mobile_number` | `cs_planning_details` | No | Text |
| `land_area` | `cs_planning_details` | No | Number, digits and an optional decimal point. Required when `planned_area` is given. |
| `planned_area` | `cs_planning_details` | No | Number, digits and an optional decimal point |
| `expected_yield` | `cs_planning_details` | No | Number, digits and an optional decimal point |
| `crop_latitude` | `cs_planning_details` | No | The crop's latitude in decimal degrees. |
| `crop_longitude` | `cs_planning_details` | No | The crop's longitude in decimal degrees. |
| `planned_seed_qty` | `cs_planning_details` | No | Number, digits and an optional decimal point |
| `planned_fertilizer_qty` | `cs_planning_details` | No | Number, digits and an optional decimal point |
| `start_month` | `cs_planning_details` | No | Whole number |
| `start_day` | `cs_planning_details` | No | Whole number |
| `end_month` | `cs_planning_details` | No | Whole number |
| `end_day` | `cs_planning_details` | No | Whole number |
| `growth_duration_days` | `cs_planning_details` | No | Whole number |
| `planned_labor` | `cs_planning_details` | No | Whole number |
| `start_gc` | `cs_planning_details` | No | YYYY-MM-DD |
| `end_gc` | `cs_planning_details` | No | YYYY-MM-DD |
| `planned_date` | `cs_planning_details` | No | YYYY-MM-DD |
| `is_plot_not_registered` | `cs_planning_details` | No | yes or no (also true/false, 1/0) |
| `cropping_system` | `cs_planning_details` | No | Code from the CROPPING_SYSTEM list below. |
| `seed_class` | `cs_planning_details` | No | Code from the SEED_TYPE list below. |
| `seed_source` | `cs_planning_details` | No | Code from the SEED_SOURCE list below. |
| `cluster_<n>_land_id` | `cs_cluster_details` | No | Text. The Land ID; **required when the group has any value**. Plain text, as on the land certificate; only spaces is refused. |
| `cluster_<n>_name` | `cs_cluster_details` | No | Text (Farmer production cluster name) |
| `cluster_<n>_reference` | `cs_cluster_details` | No | Text |
| `cluster_<n>_fpc_type` | `cs_cluster_details` | No | `GREEN` |
| `cluster_<n>_season` | `cs_cluster_details` | No | Code from the CROP_SEASON list below. Blank means the production season; another season is refused. |
| `cluster_<n>_start_gc` | `cs_cluster_details` | No | YYYY-MM-DD |
| `cluster_<n>_end_gc` | `cs_cluster_details` | No | YYYY-MM-DD |
| `cluster_<n>_establishing_date` | `cs_cluster_details` | No | YYYY-MM-DD, between `cluster_<n>_start_gc` and `cluster_<n>_end_gc`. |
| `cluster_<n>_region` | `cs_cluster_details` | No | Master Data geo unit id (Gen1 code), for example ET04. Location code; a name is refused. |
| `cluster_<n>_zone` | `cs_cluster_details` | No | Gen1 code, for example ET0404. Location code; a name is refused. |
| `cluster_<n>_woreda` | `cs_cluster_details` | No | Gen1 code, for example ET040404. Location code; a name is refused. |
| `cluster_<n>_kebele` | `cs_cluster_details` | No | Gen1 code, for example 40404888003. Location code; a name is refused. |
| `cluster_<n>_sub_kebele` | `cs_cluster_details` | No | Text |
| `cluster_<n>_agro_ecological_zone` | `cs_cluster_details` | No | Code from the AGRO_ECOLOGICAL_ZONE list |
| `cluster_<n>_latitude` | `cs_cluster_details` | No | Latitude in decimal degrees |
| `cluster_<n>_longitude` | `cs_cluster_details` | No | Longitude in decimal degrees |
| `cluster_<n>_primary_commodity` | `cs_cluster_details` | No | Code from the CROP_COMMODITY list below. |
| `cluster_<n>_secondary_commodity` | `cs_cluster_details` | No | Code from the CROP_COMMODITY list below. |
| `cluster_<n>_area_timad` | `cs_cluster_details` | No | Number (timad, 0.25 hectares). The registry works out Total cultivated area (hectares) from it. |
| `cluster_<n>_plan` | `cs_cluster_details` | No | Number (planned area, hectares) |
| `cluster_<n>_collected_land` | `cs_cluster_details` | No | Number (hectares) |
| `cluster_<n>_collected_quintal` | `cs_cluster_details` | No | Number (quintal) |
| `cluster_<n>_collected_by_combiner` | `cs_cluster_details` | No | Number (hectares) |
| `cluster_<n>_number_of_smallholders` | `cs_cluster_details` | No | Whole number |
| `cluster_<n>_water_source` | `cs_cluster_details` | No | Code from the WATER_SOURCE list |
| `cluster_<n>_water_source_method` | `cs_cluster_details` | No | Code from the WATER_SOURCE_METHOD list |
| `cluster_<n>_water_source_frequency` | `cs_cluster_details` | No | Code from the WATER_SOURCE_FREQUENCY list |
| `cluster_<n>_leader` | `cs_cluster_details` | No | Text |
| `cluster_<n>_co_leader` | `cs_cluster_details` | No | Text |
| `cluster_<n>_coordinator` | `cs_cluster_details` | No | Text |
| `cluster_<n>_secretary` | `cs_cluster_details` | No | Text |
| `cluster_<n>_da_name` | `cs_cluster_details` | No | Text |
| `cluster_<n>_da_mobile_number` | `cs_cluster_details` | No | Text |
| `cluster_<n>_supervisor_name` | `cs_cluster_details` | No | Text |
| `cluster_<n>_supervisor_mobile_number` | `cs_cluster_details` | No | Text |

Each `cluster_<n>_*` column exists for n = 1, 2 and 3 (for example `cluster_1_land_id`, `cluster_2_land_id`, `cluster_3_land_id`): up to three Clusters (Cluster information details) in the same intake as the planning row. A group with any value becomes one row and needs its Land ID; leave a group blank to skip it. `cluster_<n>_land_id` is the cluster's Land ID; `cluster_name`, `cluster_area_timad` and `cluster_plan` become `cluster_<n>_name`, `cluster_<n>_area_timad` and `cluster_<n>_plan`. Cluster ID and Total cultivated area (hectares) are filled by the registry. More than three: add them in the staff portal or by change request.


## Cultivation intake (`crop_cultivation_intake_import_template.csv`)

Import configuration: `file_import_to_crop_cultivation_intake`.

| Column | Maps to | Required | Format or allowed codes |
|---|---|---|---|
| `farmer_id` | Farmer lookup (`crop_farmer_lookup`) | No | Give this or `fayda_alias_number`. FR- followed by 10 digits, for example FR-0000000001 |
| `fayda_alias_number` | Farmer lookup (`crop_farmer_lookup`) | No | Give this or `farmer_id`. The 16-digit Fayda Alias Number (FAN), digits only (spaces are dropped); older files may call this column `fayda_id` |
| `crop_year` | Production Season (`cs_common_intake_season`) | Yes | Stored Gregorian year code on the Master Data list CROP_YEAR (2026 or 2027, shown as 2019 Ethiopian calendar (2026) or 2020 Ethiopian calendar (2027) in the UI; see Operating notes), for example 2026 |
| `production_season` | Production Season (`cs_common_intake_season`) | Yes | Code from the CROP_SEASON list below. |
| `land_id` | `cs_cultivation_details` | Yes | Plain text, as on the land certificate; only spaces is refused. Refused when blank. |
| `season` | `cs_cultivation_details` | No | Code from the CROP_SEASON list below. Blank means the production season. |
| `commodity` | `cs_cultivation_details` | Yes | Code from the CROP_COMMODITY list below. Refused when blank only if `is_planning_record_created` is no; otherwise it can come from the Planning row. |
| `crop_category` | `cs_cultivation_details` | No | Code from the CROP_CATEGORY list below. |
| `local_name` | `cs_cultivation_details` | No | Text |
| `scientific_name` | `cs_cultivation_details` | No | Text |
| `cultivation_type` | `cs_cultivation_details` | No | Code from the FARM_MACHINERY list below. |
| `seed_variety` | `cs_cultivation_details` | No | The variety (shown as "Variety"): code from the SEED_VARIETY list below. |
| `actual_fertilizer_type` | `cs_cultivation_details` | No | Code from the FERTILIZER_TYPE list below. |
| `water_source` | `cs_cultivation_details` | No | Code from the WATER_SOURCE list below. Not `rainfall` when the season is `SEASON_IRRIGATION`. |
| `water_source_method` | `cs_cultivation_details` | No | Code from the WATER_SOURCE_METHOD list below. |
| `water_source_frequency` | `cs_cultivation_details` | No | Code from the WATER_SOURCE_FREQUENCY list below. |
| `da_name` | `cs_cultivation_details` | No | Text |
| `da_mobile_number` | `cs_cultivation_details` | No | Text |
| `supervisor_name` | `cs_cultivation_details` | No | Text |
| `supervisor_mobile_number` | `cs_cultivation_details` | No | Text |
| `land_area` | `cs_cultivation_details` | No | Number, digits and an optional decimal point. Required when `actual_crop_area` is given. Must equal the Total land area an earlier stage holds for the same Land ID. |
| `actual_crop_area` | `cs_cultivation_details` | No | Number, digits and an optional decimal point |
| `actual_yield` | `cs_cultivation_details` | No | Number, digits and an optional decimal point |
| `actual_seed_qty` | `cs_cultivation_details` | No | Number, digits and an optional decimal point |
| `actual_fertilizer_qty` | `cs_cultivation_details` | No | Number, digits and an optional decimal point |
| `start_month` | `cs_cultivation_details` | No | Whole number |
| `start_day` | `cs_cultivation_details` | No | Whole number |
| `end_month` | `cs_cultivation_details` | No | Whole number |
| `end_day` | `cs_cultivation_details` | No | Whole number |
| `actual_growth_duration_days` | `cs_cultivation_details` | No | Whole number |
| `start_gc` | `cs_cultivation_details` | No | YYYY-MM-DD |
| `end_gc` | `cs_cultivation_details` | No | YYYY-MM-DD |
| `actual_cultivation_date` | `cs_cultivation_details` | No | YYYY-MM-DD |
| `is_plot_not_registered` | `cs_cultivation_details` | No | yes or no (also true/false, 1/0) |
| `cropping_system` | `cs_cultivation_details` | No | Code from the CROPPING_SYSTEM list below. |
| `actual_seed_class` | `cs_cultivation_details` | No | Code from the SEED_TYPE list below. |
| `actual_seed_source` | `cs_cultivation_details` | No | Code from the SEED_SOURCE list below. |
| `land_prep_method` | `cs_cultivation_details` | No | Code from the LAND_PREPARATION_METHOD list below. Several values separated by a semicolon. |
| `is_planning_record_created` | `cs_cultivation_details` | No | yes or no (also true/false, 1/0). yes: the land is in Planning, so only `land_id` and `land_area` are kept and the Land ID must be in the farmer's Planning of the same crop year and season. no: the land columns below are kept. |
| `plot_category` | `cs_cultivation_details` | No | Code from the PLOT_CATEGORY list. Read when `is_planning_record_created` is not yes. |
| `ownership_type` | `cs_cultivation_details` | No | Code from the LAND_OWNERSHIP_TYPE list. Read when `is_planning_record_created` is not yes. |
| `soil_fertility_type` | `cs_cultivation_details` | No | Code from the SOIL_FERTILITY list. Read when `is_planning_record_created` is not yes. |
| `region` | `cs_cultivation_details` | No | The land's Region: Master Data geo unit id (Gen1 code), for example ET04. Read when `is_planning_record_created` is not yes. Location code; a name is refused. |
| `zone` | `cs_cultivation_details` | No | The land's Zone: Gen1 code, for example ET0404. Read when `is_planning_record_created` is not yes. Location code; a name is refused. |
| `woreda` | `cs_cultivation_details` | No | The land's Woreda: Gen1 code, for example ET040404. Read when `is_planning_record_created` is not yes. Location code; a name is refused. |
| `kebele` | `cs_cultivation_details` | No | The land's Kebele: Gen1 code, for example 40404888003. Read when `is_planning_record_created` is not yes. Location code; a name is refused. |
| `latitude` | `cs_cultivation_details` | No | The land's latitude in decimal degrees, for example 9.0301. Read when `is_planning_record_created` is not yes. |
| `longitude` | `cs_cultivation_details` | No | The land's longitude in decimal degrees, for example 38.7469. Read when `is_planning_record_created` is not yes. |
| `crop_latitude` | `cs_cultivation_details` | No | The crop's latitude in decimal degrees. |
| `crop_longitude` | `cs_cultivation_details` | No | The crop's longitude in decimal degrees. |
| `cluster_<n>_land_id` | `cs_cultivation_cluster_details` | No | Text. The Land ID; **required when the group has any value**. Plain text, as on the land certificate; only spaces is refused. |
| `cluster_<n>_name` | `cs_cultivation_cluster_details` | No | Text (Farmer production cluster name) |
| `cluster_<n>_reference` | `cs_cultivation_cluster_details` | No | Text |
| `cluster_<n>_fpc_type` | `cs_cultivation_cluster_details` | No | `GREEN` |
| `cluster_<n>_season` | `cs_cultivation_cluster_details` | No | Code from the CROP_SEASON list below. Blank means the production season; another season is refused. |
| `cluster_<n>_start_gc` | `cs_cultivation_cluster_details` | No | YYYY-MM-DD |
| `cluster_<n>_end_gc` | `cs_cultivation_cluster_details` | No | YYYY-MM-DD |
| `cluster_<n>_establishing_date` | `cs_cultivation_cluster_details` | No | YYYY-MM-DD, between `cluster_<n>_start_gc` and `cluster_<n>_end_gc`. |
| `cluster_<n>_region` | `cs_cultivation_cluster_details` | No | Master Data geo unit id (Gen1 code), for example ET04. Location code; a name is refused. |
| `cluster_<n>_zone` | `cs_cultivation_cluster_details` | No | Gen1 code, for example ET0404. Location code; a name is refused. |
| `cluster_<n>_woreda` | `cs_cultivation_cluster_details` | No | Gen1 code, for example ET040404. Location code; a name is refused. |
| `cluster_<n>_kebele` | `cs_cultivation_cluster_details` | No | Gen1 code, for example 40404888003. Location code; a name is refused. |
| `cluster_<n>_sub_kebele` | `cs_cultivation_cluster_details` | No | Text |
| `cluster_<n>_agro_ecological_zone` | `cs_cultivation_cluster_details` | No | Code from the AGRO_ECOLOGICAL_ZONE list |
| `cluster_<n>_latitude` | `cs_cultivation_cluster_details` | No | Latitude in decimal degrees |
| `cluster_<n>_longitude` | `cs_cultivation_cluster_details` | No | Longitude in decimal degrees |
| `cluster_<n>_primary_commodity` | `cs_cultivation_cluster_details` | No | Code from the CROP_COMMODITY list below. |
| `cluster_<n>_secondary_commodity` | `cs_cultivation_cluster_details` | No | Code from the CROP_COMMODITY list below. |
| `cluster_<n>_area_timad` | `cs_cultivation_cluster_details` | No | Number (timad, 0.25 hectares). The registry works out Total cultivated area (hectares) from it. |
| `cluster_<n>_plan` | `cs_cultivation_cluster_details` | No | Number (planned area, hectares) |
| `cluster_<n>_collected_land` | `cs_cultivation_cluster_details` | No | Number (hectares) |
| `cluster_<n>_collected_quintal` | `cs_cultivation_cluster_details` | No | Number (quintal) |
| `cluster_<n>_collected_by_combiner` | `cs_cultivation_cluster_details` | No | Number (hectares) |
| `cluster_<n>_number_of_smallholders` | `cs_cultivation_cluster_details` | No | Whole number |
| `cluster_<n>_water_source` | `cs_cultivation_cluster_details` | No | Code from the WATER_SOURCE list |
| `cluster_<n>_water_source_method` | `cs_cultivation_cluster_details` | No | Code from the WATER_SOURCE_METHOD list |
| `cluster_<n>_water_source_frequency` | `cs_cultivation_cluster_details` | No | Code from the WATER_SOURCE_FREQUENCY list |
| `cluster_<n>_leader` | `cs_cultivation_cluster_details` | No | Text |
| `cluster_<n>_co_leader` | `cs_cultivation_cluster_details` | No | Text |
| `cluster_<n>_coordinator` | `cs_cultivation_cluster_details` | No | Text |
| `cluster_<n>_secretary` | `cs_cultivation_cluster_details` | No | Text |
| `cluster_<n>_da_name` | `cs_cultivation_cluster_details` | No | Text |
| `cluster_<n>_da_mobile_number` | `cs_cultivation_cluster_details` | No | Text |
| `cluster_<n>_supervisor_name` | `cs_cultivation_cluster_details` | No | Text |
| `cluster_<n>_supervisor_mobile_number` | `cs_cultivation_cluster_details` | No | Text |

Each `cluster_<n>_*` column exists for n = 1, 2 and 3 (for example `cluster_1_land_id`, `cluster_2_land_id`, `cluster_3_land_id`): up to three Cultivation clusters (Cultivation cluster details) in the same intake as the cultivation row. A group with any value becomes one row and needs its Land ID; leave a group blank to skip it. Same columns as the Planning clusters. Cluster ID and Total cultivated area (hectares) are filled by the registry. More than three: add them in the staff portal or by change request.

## Sowing intake (`crop_sowing_intake_import_template.csv`)

Import configuration: `file_import_to_crop_sowing_intake`.

| Column | Maps to | Required | Format or allowed codes |
|---|---|---|---|
| `farmer_id` | Farmer lookup (`crop_farmer_lookup`) | No | Give this or `fayda_alias_number`. FR- followed by 10 digits, for example FR-0000000001 |
| `fayda_alias_number` | Farmer lookup (`crop_farmer_lookup`) | No | Give this or `farmer_id`. The 16-digit Fayda Alias Number (FAN), digits only (spaces are dropped); older files may call this column `fayda_id` |
| `crop_year` | Production Season (`cs_common_intake_season`) | Yes | Stored Gregorian year code on the Master Data list CROP_YEAR (2026 or 2027, shown as 2019 Ethiopian calendar (2026) or 2020 Ethiopian calendar (2027) in the UI; see Operating notes), for example 2026 |
| `production_season` | Production Season (`cs_common_intake_season`) | Yes | Code from the CROP_SEASON list below. |
| `land_id` | `cs_sowing_details` | Yes | Plain text, as on the land certificate; only spaces is refused. Required on an Independent row (`cluster_status` blank or with INDEPENDENT). |
| `season` | `cs_sowing_details` | No | Code from the CROP_SEASON list below. Blank means the production season. |
| `commodity` | `cs_sowing_details` | Yes | Code from the CROP_COMMODITY list below. Required on an Independent row (`cluster_status` blank or with INDEPENDENT). |
| `fertilizer_type` | `cs_sowing_details` | No | Code from the FERTILIZER_TYPE list below. |
| `cluster_name` | `cs_sowing_details` | No | Text |
| `cluster_season` | `cs_sowing_details` | No | Code from the CROP_SEASON list below. Required when `cluster_status` has CLUSTERED. |
| `da_name` | `cs_sowing_details` | No | Text |
| `da_mobile_number` | `cs_sowing_details` | No | Text |
| `supervisor_name` | `cs_sowing_details` | No | Text |
| `supervisor_mobile_number` | `cs_sowing_details` | No | Text |
| `area_sown` | `cs_sowing_details` | Yes | Number, digits and an optional decimal point. Not more than the land's Total land area; the rows of one Land ID together not more than it either. Required on an Independent row (`cluster_status` blank or with INDEPENDENT). |
| `fertilizer_qty` | `cs_sowing_details` | No | Number, digits and an optional decimal point |
| `cluster_area_hectare` | `cs_sowing_details` | No | Number, digits and an optional decimal point. Required when `cluster_area_sown` is given on a Clustered row. With `is_cluster_land_recorded` yes, not more than the Total cultivated area of the land's Cultivation cluster, else Planning cluster. |
| `cluster_area_sown` | `cs_sowing_details` | No | Number, digits and an optional decimal point. Not more than `cluster_area_hectare`, nor, with `is_cluster_land_recorded` yes, the earlier Total cultivated area. |
| `sowing_date` | `cs_sowing_details` | Yes | YYYY-MM-DD (a future date is allowed). Required on an Independent row (`cluster_status` blank or with INDEPENDENT). |
| `has_pest_disease` | `cs_sowing_details` | No | yes or no (also true/false, 1/0) |
| `cluster_has_pest_disease` | `cs_sowing_details` | No | yes or no (also true/false, 1/0) |
| `agro_ecological_zone` | `cs_sowing_details` | No | Code from the AGRO_ECOLOGICAL_ZONE list below. |
| `cluster_status` | `cs_sowing_details` | No | `CLUSTERED`, `INDEPENDENT`, or both separated by a semicolon (`CLUSTER` is read as `CLUSTERED`). Blank means `INDEPENDENT`. |
| `cluster_land_id` | `cs_sowing_details` | No | Land ID (cluster) of a Clustered row; **required for a Clustered row** (a blank one is refused). Plain text, as on the land certificate; only spaces is refused. |
| `is_land_recorded` | `cs_sowing_details` | No | "Is there an earlier record?" for the Independent Land ID: yes or no (also true/false, 1/0). yes keeps only the Land ID, which must be in the farmer's Planning or Cultivation of the same crop year and season; no keeps the land columns below. |
| `is_plot_not_registered` | `cs_sowing_details` | No | yes or no (also true/false, 1/0). Read when `is_land_recorded` is not yes. |
| `plot_category` | `cs_sowing_details` | No | Code from the PLOT_CATEGORY list. Read when `is_land_recorded` is not yes. |
| `ownership_type` | `cs_sowing_details` | No | Code from the LAND_OWNERSHIP_TYPE list. Read when `is_land_recorded` is not yes. |
| `land_area` | `cs_sowing_details` | No | Number, digits and an optional decimal point. Read when `is_land_recorded` is not yes. Must equal the Total land area an earlier stage holds for the same Land ID. |
| `soil_fertility_type` | `cs_sowing_details` | No | Code from the SOIL_FERTILITY list. Read when `is_land_recorded` is not yes. |
| `region` | `cs_sowing_details` | No | The land's Region: Master Data geo unit id (Gen1 code), for example ET04. Read when `is_land_recorded` is not yes. Location code; a name is refused. |
| `zone` | `cs_sowing_details` | No | The land's Zone: Gen1 code, for example ET0404. Read when `is_land_recorded` is not yes. Location code; a name is refused. |
| `woreda` | `cs_sowing_details` | No | The land's Woreda: Gen1 code, for example ET040404. Read when `is_land_recorded` is not yes. Location code; a name is refused. |
| `kebele` | `cs_sowing_details` | No | The land's Kebele: Gen1 code, for example 40404888003. Read when `is_land_recorded` is not yes. Location code; a name is refused. |
| `latitude` | `cs_sowing_details` | No | The land's latitude in decimal degrees. Read when `is_land_recorded` is not yes. |
| `longitude` | `cs_sowing_details` | No | The land's longitude in decimal degrees. Read when `is_land_recorded` is not yes. |
| `is_cluster_land_recorded` | `cs_sowing_details` | No | "Is there an earlier record?" for the Land ID (cluster): yes or no (also true/false, 1/0). yes keeps only the Land ID (cluster), which must be in the farmer's Cluster or Cultivation cluster records of the same crop year and season; no keeps the cluster location columns below. |
| `cluster_region` | `cs_sowing_details` | No | The cluster land's Region: P-code. Read when `is_cluster_land_recorded` is not yes. Location code; a name is refused. |
| `cluster_zone` | `cs_sowing_details` | No | The cluster land's Zone: P-code. Read when `is_cluster_land_recorded` is not yes. Location code; a name is refused. |
| `cluster_woreda` | `cs_sowing_details` | No | The cluster land's Woreda: P-code. Read when `is_cluster_land_recorded` is not yes. Location code; a name is refused. |
| `cluster_kebele` | `cs_sowing_details` | No | The cluster land's Kebele: P-code. Read when `is_cluster_land_recorded` is not yes. Location code; a name is refused. |
| `cluster_sub_kebele` | `cs_sowing_details` | No | Text. Read when `is_cluster_land_recorded` is not yes. |
| `cluster_latitude` | `cs_sowing_details` | No | The cluster land's latitude in decimal degrees. Read when `is_cluster_land_recorded` is not yes. |
| `cluster_longitude` | `cs_sowing_details` | No | The cluster land's longitude in decimal degrees. Read when `is_cluster_land_recorded` is not yes. |
| `infestation_<n>_land_id` | `cs_infestation_details` | No | Text. The Land ID; **required when the group has any value**. Plain text, as on the land certificate; only spaces is refused. |
| `infestation_<n>_cluster_status` | `cs_infestation_details` | No | `CLUSTERED` or `INDEPENDENT` (`CLUSTER` is read as `CLUSTERED`). Blank means `INDEPENDENT`. |
| `infestation_<n>_cluster_name` | `cs_infestation_details` | No | Text. Read for a Clustered row. |
| `infestation_<n>_commodity` | `cs_infestation_details` | No | Code from the CROP_COMMODITY list below. Read for an Independent row. |
| `infestation_<n>_type` | `cs_infestation_details` | No | Infestation type: `INFT_PEST`, `INFT_WEED` or `INFT_DISEASE` (INFESTATION_TYPE list) |
| `infestation_<n>_pest_type` | `cs_infestation_details` | No | Code from the PEST list. Pest rows. |
| `infestation_<n>_pest_name` | `cs_infestation_details` | No | Text. Pest rows. |
| `infestation_<n>_pesticide_method` | `cs_infestation_details` | No | Code from the PEST_CONTROL_ACTION list. Pest rows. |
| `infestation_<n>_pesticide_type` | `cs_infestation_details` | No | `insecticide`, `fungicide`, `herbicide`, `rodenticide`, `bactericide`, `nematicide`, `acaricide`, `molluscicide`, `termiticide`, `avicide`, `piscicide`, `algicide`, `virucide`. Pest rows. |
| `infestation_<n>_pesticide_name` | `cs_infestation_details` | No | Text. Pest rows. |
| `infestation_<n>_pesticide_frequency` | `cs_infestation_details` | No | Text. Pest rows. |
| `infestation_<n>_weed_type` | `cs_infestation_details` | No | Code from the WEED list. Weed rows. |
| `infestation_<n>_weed_name` | `cs_infestation_details` | No | Text. Weed rows. |
| `infestation_<n>_weed_control_method` | `cs_infestation_details` | No | `chemical_spray`, `hand_picking`, `early_harvesting`. Weed rows. |
| `infestation_<n>_weedicide_type` | `cs_infestation_details` | No | `pre_emergent`, `post_emergent`, `systemic`, `contact`, `graminicide`, `broadleaf`, `sedge`, `aquatic`, `foliar`, `soil`. Weed rows. |
| `infestation_<n>_weedicide_name` | `cs_infestation_details` | No | Text. Weed rows. |
| `infestation_<n>_weedicide_frequency` | `cs_infestation_details` | No | Text. Weed rows. |
| `infestation_<n>_disease_type` | `cs_infestation_details` | No | Codes from the CROP_DISEASE list; several separated by a semicolon. Disease rows. |
| `infestation_<n>_disease_name` | `cs_infestation_details` | No | Text. Disease rows. |
| `infestation_<n>_disease_control_method` | `cs_infestation_details` | No | `chemical_spray`, `hand_picking`, `early_harvesting`. Disease rows. |
| `infestation_<n>_fungicide_type` | `cs_infestation_details` | No | `fungicide`, `bactericide`. Disease rows. |
| `infestation_<n>_fungicide_name` | `cs_infestation_details` | No | Text. Disease rows. |
| `infestation_<n>_disease_frequency_of_application` | `cs_infestation_details` | No | Text. Disease rows. |
| `infestation_<n>_growth_stage` | `cs_infestation_details` | No | Code from the CROP_GROWTH_STAGE list |
| `infestation_<n>_observation_date` | `cs_infestation_details` | No | YYYY-MM-DD (a future date is allowed) |
| `infestation_<n>_severity_level` | `cs_infestation_details` | No | Code from the INFESTATION_SEVERITY list |
| `infestation_<n>_estimated_damage_pct` | `cs_infestation_details` | No | Estimated crop damage (%): a number from 0 to 100, without the `%` sign, for example `15` |

Each `infestation_<n>_*` column exists for n = 1, 2 and 3 (for example `infestation_1_land_id`, `infestation_2_land_id`, `infestation_3_land_id`): up to three Infestations (Infestation details) in the same intake as the sowing row. A group with any value becomes one row and needs its Land ID; leave a group blank to skip it. `infestation_type` becomes `infestation_<n>_type`. Fill the columns of the row's type (pest, weed or disease); the nutrient and climate fields are not on the form and not imported. More than three: add them in the staff portal or by change request.

## Harvesting intake (`crop_harvesting_intake_import_template.csv`)

Import configuration: `file_import_to_crop_harvesting_intake`.

| Column | Maps to | Required | Format or allowed codes |
|---|---|---|---|
| `farmer_id` | Farmer lookup (`crop_farmer_lookup`) | No | Give this or `fayda_alias_number`. FR- followed by 10 digits, for example FR-0000000001 |
| `fayda_alias_number` | Farmer lookup (`crop_farmer_lookup`) | No | Give this or `farmer_id`. The 16-digit Fayda Alias Number (FAN), digits only (spaces are dropped); older files may call this column `fayda_id` |
| `crop_year` | Production Season (`cs_common_intake_season`) | Yes | Stored Gregorian year code on the Master Data list CROP_YEAR (2026 or 2027, shown as 2019 Ethiopian calendar (2026) or 2020 Ethiopian calendar (2027) in the UI; see Operating notes), for example 2026 |
| `production_season` | Production Season (`cs_common_intake_season`) | Yes | Code from the CROP_SEASON list below. |
| `land_id` | `cs_harvest_details` | Yes | Plain text, as on the land certificate; only spaces is refused. Required on an Independent row (`cluster_status` blank or with INDEPENDENT). |
| `commodity` | `cs_harvest_details` | Yes | Code from the CROP_COMMODITY list below. When the farmer's Sowing (else Cultivation, else Planning) of the same crop year and season already holds the `land_id`, one of the crops recorded for that land there. Required on an Independent row (`cluster_status` blank or with INDEPENDENT). |
| `cluster_name` | `cs_harvest_details` | No | Text |
| `da_name` | `cs_harvest_details` | No | Text |
| `da_mobile_number` | `cs_harvest_details` | No | Text |
| `supervisor_name` | `cs_harvest_details` | No | Text |
| `supervisor_mobile_number` | `cs_harvest_details` | No | Text |
| `area_harvested` | `cs_harvest_details` | No | Number, digits and an optional decimal point |
| `qty_harvested` | `cs_harvest_details` | Yes | Number, digits and an optional decimal point. Required on an Independent row (`cluster_status` blank or with INDEPENDENT). |
| `post_harvest_loss_pct` | `cs_harvest_details` | No | Number, digits and an optional decimal point |
| `qty_stored` | `cs_harvest_details` | No | Number, digits and an optional decimal point |
| `qty_sold` | `cs_harvest_details` | No | Number, digits and an optional decimal point |
| `cluster_area_harvested` | `cs_harvest_details` | No | Number, digits and an optional decimal point |
| `cluster_qty_harvested` | `cs_harvest_details` | No | Number, digits and an optional decimal point |
| `cluster_post_harvest_loss_pct` | `cs_harvest_details` | No | Number, digits and an optional decimal point |
| `cluster_qty_stored` | `cs_harvest_details` | No | Number, digits and an optional decimal point |
| `cluster_qty_sold` | `cs_harvest_details` | No | Number, digits and an optional decimal point |
| `harvest_date` | `cs_harvest_details` | Yes | YYYY-MM-DD. Required on an Independent row (`cluster_status` blank or with INDEPENDENT). |
| `cluster_harvest_date` | `cs_harvest_details` | No | YYYY-MM-DD |
| `crop_maturity_status` | `cs_harvest_details` | No | `READY_FOR_HARVEST`, `NOT_YET_READY_FOR_HARVEST` |
| `cluster_crop_maturity_status` | `cs_harvest_details` | No | `READY_FOR_HARVEST`, `NOT_YET_READY_FOR_HARVEST` |
| `cluster_status` | `cs_harvest_details` | No | `CLUSTERED`, `INDEPENDENT`, or both separated by a semicolon (`CLUSTER` is read as `CLUSTERED`). Blank means `INDEPENDENT`. |
| `cluster_land_id` | `cs_harvest_details` | No | Land ID (cluster) of a Clustered row; **required for a Clustered row** (a blank one is refused). Plain text, as on the land certificate; only spaces is refused. |
| `is_land_recorded` | `cs_harvest_details` | No | "Is there an earlier record?" for the Independent Land ID: yes or no (also true/false, 1/0). yes keeps only the Land ID, which must be in the farmer's Planning or Cultivation of the same crop year and season; no keeps the land columns below. |
| `is_plot_not_registered` | `cs_harvest_details` | No | yes or no (also true/false, 1/0). Read when `is_land_recorded` is not yes. |
| `plot_category` | `cs_harvest_details` | No | Code from the PLOT_CATEGORY list. Read when `is_land_recorded` is not yes. |
| `ownership_type` | `cs_harvest_details` | No | Code from the LAND_OWNERSHIP_TYPE list. Read when `is_land_recorded` is not yes. |
| `land_area` | `cs_harvest_details` | No | Number, digits and an optional decimal point. Read when `is_land_recorded` is not yes. Must equal the Total land area an earlier stage holds for the same Land ID. |
| `soil_fertility_type` | `cs_harvest_details` | No | Code from the SOIL_FERTILITY list. Read when `is_land_recorded` is not yes. |
| `region` | `cs_harvest_details` | No | The land's Region: Master Data geo unit id (Gen1 code), for example ET04. Read when `is_land_recorded` is not yes. Location code; a name is refused. |
| `zone` | `cs_harvest_details` | No | The land's Zone: Gen1 code, for example ET0404. Read when `is_land_recorded` is not yes. Location code; a name is refused. |
| `woreda` | `cs_harvest_details` | No | The land's Woreda: Gen1 code, for example ET040404. Read when `is_land_recorded` is not yes. Location code; a name is refused. |
| `kebele` | `cs_harvest_details` | No | The land's Kebele: Gen1 code, for example 40404888003. Read when `is_land_recorded` is not yes. Location code; a name is refused. |
| `latitude` | `cs_harvest_details` | No | The land's latitude in decimal degrees. Read when `is_land_recorded` is not yes. |
| `longitude` | `cs_harvest_details` | No | The land's longitude in decimal degrees. Read when `is_land_recorded` is not yes. |
| `is_cluster_land_recorded` | `cs_harvest_details` | No | "Is there an earlier record?" for the Land ID (cluster): yes or no (also true/false, 1/0). yes keeps only the Land ID (cluster), which must be in the farmer's Cluster or Cultivation cluster records of the same crop year and season; no keeps the cluster location columns below. |
| `cluster_region` | `cs_harvest_details` | No | The cluster land's Region: P-code. Read when `is_cluster_land_recorded` is not yes. Location code; a name is refused. |
| `cluster_zone` | `cs_harvest_details` | No | The cluster land's Zone: P-code. Read when `is_cluster_land_recorded` is not yes. Location code; a name is refused. |
| `cluster_woreda` | `cs_harvest_details` | No | The cluster land's Woreda: P-code. Read when `is_cluster_land_recorded` is not yes. Location code; a name is refused. |
| `cluster_kebele` | `cs_harvest_details` | No | The cluster land's Kebele: P-code. Read when `is_cluster_land_recorded` is not yes. Location code; a name is refused. |
| `cluster_sub_kebele` | `cs_harvest_details` | No | Text. Read when `is_cluster_land_recorded` is not yes. |
| `cluster_latitude` | `cs_harvest_details` | No | The cluster land's latitude in decimal degrees. Read when `is_cluster_land_recorded` is not yes. |
| `cluster_longitude` | `cs_harvest_details` | No | The cluster land's longitude in decimal degrees. Read when `is_cluster_land_recorded` is not yes. |

## Code lists

The codes below are what Master Data serves (the `value_code` of each value, never the label). The template does not translate them; the registry checks every dropdown code against Master Data when the intake is saved (setting `validate_attribute_values`, on in the developer stack), so a code that Master Data does not hold fails the row with the column named. Only the yes/no columns, crop maturity status and the fixed infestation choices are listed in the tables above instead.

### CROP_SEASON

Master Data list `CROP_SEASON` as the ETH-OAN pack seeds it.

`SEASON_MEHER`, `SEASON_BELG`, `SEASON_IRRIGATION`

### CROP_CATEGORY

Master Data list `CROP_CATEGORY` as the ETH-OAN pack seeds it.

`CROPCAT_CEREAL`, `CROPCAT_FOOD_LEGUME`, `CROPCAT_OILSEED`, `CROPCAT_FRUIT_VEGETABLE`, `CROPCAT_ROOT_TUBER`, `CROPCAT_STIMULANT`, `CROPCAT_INDUSTRIAL`, `CROPCAT_SPICE_MEDICINAL_AROMATIC`, `CROPCAT_OTHER`

### CROP_COMMODITY

Master Data list `CROP_COMMODITY` as the ETH-OAN pack seeds it.

`CROP_TEFF`, `CROP_QUINOA`, `CROP_BREAD_WHEAT`, `CROP_DURUM_WHEAT`, `CROP_TRITICALE`, `CROP_EMMER_WHEAT`, `CROP_BUCKWHEAT`, `CROP_BARLEY`, `CROP_MALT_BARLEY`, `CROP_SORGHUM`, `CROP_FINGER_MILLET`, `CROP_PEARL_MILLET`, `CROP_FOXTAIL_MILLET`, `CROP_MAIZE`, `CROP_RICE`, `CROP_FABA_BEAN`, `CROP_CHICKPEA`, `CROP_LENTIL`, `CROP_FIELD_PEA`, `CROP_DEKOKO`, `CROP_COWPEA`, `CROP_HARICOT_BEAN`, `CROP_GRASS_PEA`, `CROP_MUNG_BEAN`, `CROP_ADZUKI_BEAN`, `CROP_LIMA_BEAN`, `CROP_COMMON_BEAN`, `CROP_NOUG`, `CROP_LINSEED`, `CROP_RAPESEED`, `CROP_ETHIOPIAN_MUSTARD`, `CROP_SUNFLOWER`, `CROP_SAFFLOWER`, `CROP_SOYBEAN`, `CROP_SESAME`, `CROP_GROUNDNUT`, `CROP_WINE_GRAPE`, `CROP_PEACH`, `CROP_BANANA`, `CROP_MANGO`, `CROP_PINEAPPLE`, `CROP_AVOCADO`, `CROP_ZIZIPHUS`, `CROP_FIG`, `CROP_PAPAYA`, `CROP_DATE_PALM`, `CROP_GARLIC`, `CROP_SHALLOT`, `CROP_CARROT`, `CROP_LETTUCE`, `CROP_SNAP_BEAN`, `CROP_CAULIFLOWER`, `CROP_SNOW_PEA`, `CROP_PEPPER`, `CROP_TOMATO`, `CROP_ONION`, `CROP_CABBAGE`, `CROP_WATERMELON`, `CROP_MUSKMELON`, `CROP_GREEN_COURGETTE`, `CROP_YELLOW_COURGETTE`, `CROP_BROCCOLI`, `CROP_SNAP_PEA`, `CROP_SWEET_CORN`, `CROP_FINE_BUSH_BEAN`, `CROP_OKRA`, `CROP_ANCHOTE`, `CROP_AMARANTH`, `CROP_PAK_CHOI`, `CROP_EGGPLANT`, `CROP_CUCUMBER`, `CROP_SUMMER_SQUASH`, `CROP_POTATO`, `CROP_SWEET_POTATO`, `CROP_RED_BEET`, `CROP_TARO`, `CROP_CASSAVA`, `CROP_ENSET`, `CROP_YAM`, `CROP_COFFEE`, `CROP_COTTON`, `CROP_KENAF`, `CROP_VERNONIA`, `CROP_CASTOR`, `CROP_CAMELINA`, `CROP_SUGARCANE`, `CROP_TOBACCO`, `CROP_CACAO`, `CROP_SWEET_ANNIE`, `CROP_PYRETHRUM`, `CROP_AFRICAN_MARIGOLD`, `CROP_CHAMOMILE`, `CROP_STEVIA`, `CROP_HIBISCUS`, `CROP_CITRONELLA_GRASS`, `CROP_LEMONGRASS`, `CROP_PEPPERMINT`, `CROP_SPEARMINT`, `CROP_JAPANESE_MINT`, `CROP_SPANISH_MINT`, `CROP_GERANIUM`, `CROP_LEMON_VERBENA`, `CROP_LAVENDER`, `CROP_MARJORAM_OREGANO`, `CROP_SAGE`, `CROP_ROSEMARY`, `CROP_LEMON_SCENTED_EUCALYPTUS`, `CROP_PALMAROSA`, `CROP_BLACK_PEPPER`, `CROP_GINGER`, `CROP_TURMERIC`, `CROP_CARDAMOM`, `CROP_VANILLA`, `CROP_CORIANDER`, `CROP_BLACK_CUMIN`, `CROP_WHITE_CUMIN`, `CROP_FENUGREEK`, `CROP_BASIL`, `CROP_KORARIMA`, `CROP_ROSE`, `CROP_OTHER`, `CROP_OAT`, `CROP_PIGEON_PEA`, `CROP_ALFALFA`, `CROP_BRACHIARIA`

### SEED_VARIETY

Master Data list `SEED_VARIETY`.

Too long to repeat here: use the `value_code` of each value in `packs/ETH-OAN/domains/agriculture/seed_variety.json` of the openg2p-data repository (for example `VAR_TEFF_QUNCHO`).

### SOIL_FERTILITY

Master Data list `SOIL_FERTILITY` as the ETH-OAN pack seeds it.

`SF_HIGH`, `SF_MEDIUM`, `SF_LOW`

### FERTILIZER_TYPE

Master Data list `FERTILIZER_TYPE` as the ETH-OAN pack seeds it.

`FERT_UREA`, `FERT_DAP`, `FERT_NPS`, `FERT_NPSB`, `FERT_NPSZNB`, `FERT_COMPOST`, `FERT_MANURE`, `FERT_BIO_RHIZO`, `FERT_ZINC_BORON`, `FERT_LIME`

### WATER_SOURCE

Master Data list `WATER_SOURCE` as the ETH-OAN pack seeds it.

`rainfall`, `irrigation_ground`, `irrigation_surface`, `well_water`, `water_harvesting`, `surface_water`

### PLOT_CATEGORY

Master Data list `PLOT_CATEGORY` as the ETH-OAN pack seeds it.

`ANNUAL_CROP`, `PERENNIAL_CROP`, `BIENNIAL_CROP`

### LAND_OWNERSHIP_TYPE

Master Data list `LAND_OWNERSHIP_TYPE` as the ETH-OAN pack seeds it.

`owner`, `tenant`, `crop_share`, `family_gift`, `hybrid`

### WATER_SOURCE_METHOD

Master Data list `WATER_SOURCE_METHOD` as the ETH-OAN pack seeds it.

`SURFACE`, `SPRINKLER`, `DRIP`, `MANUAL`, `OTHER`

### WATER_SOURCE_FREQUENCY

Master Data list `WATER_SOURCE_FREQUENCY` as the ETH-OAN pack seeds it.

`DAILY`, `WEEKLY`, `BIWEEKLY`, `MONTHLY`, `AS_NEEDED`, `OTHER`

### FARM_MACHINERY

Master Data list `FARM_MACHINERY` as the ETH-OAN pack seeds it.

`MACH_TRACTOR`, `MACH_ROW_PLANTER`, `MACH_THRESHER`, `MACH_COMBINE`, `MACH_SPRAYER`, `MACH_WATER_PUMP`

### LAND_PREPARATION_METHOD

Master Data list `LAND_PREPARATION_METHOD` as the ETH-OAN pack seeds it.

`LPM_OXEN`, `LPM_TRACTOR`, `LPM_MANUAL`, `LPM_ZERO_TILLAGE`

### CROPPING_SYSTEM

Master Data list `CROPPING_SYSTEM` as the ETH-OAN pack seeds it.

`CSYS_PURE`, `CSYS_MIXED`, `CSYS_INTERCROPPED`

### SEED_TYPE

Master Data list `SEED_TYPE` as the ETH-OAN pack seeds it.

`SEED_IMPROVED`, `SEED_LOCAL`, `SEED_HYBRID`

### SEED_SOURCE

Master Data list `SEED_SOURCE` as the ETH-OAN pack seeds it.

`SEEDSRC_COOPERATIVE`, `SEEDSRC_GOVERNMENT`, `SEEDSRC_MARKET`, `SEEDSRC_OWN_SAVED`, `SEEDSRC_NGO`, `SEEDSRC_NEIGHBOUR`

### AGRO_ECOLOGICAL_ZONE

Master Data list `AGRO_ECOLOGICAL_ZONE` as the ETH-OAN pack seeds it.

`AEZ_BEREHA`, `AEZ_KOLLA`, `AEZ_WEYNA_DEGA`, `AEZ_DEGA`, `AEZ_WURCH`

### CLUSTER_STATUS

Master Data list `CLUSTER_STATUS` as the ETH-OAN pack seeds it.

`CLUSTERED`, `INDEPENDENT`

### INFESTATION_TYPE

Master Data list `INFESTATION_TYPE` as the ETH-OAN pack seeds it.

`INFT_PEST`, `INFT_DISEASE`, `INFT_WEED`

### PEST

Master Data list `PEST` as the ETH-OAN pack seeds it.

`APHIDS`, `WHITEFLIES`, `THRIPS`, `STEM_BORER`, `LEAF_MINER`, `ARMYWORM`, `CUTWORM`, `BOLLWORM`, `BEETLES`, `MEALYBUGS`, `GRASSHOPPERS`, `LEAFHOPPER_JASSIDS`, `RATS`, `FIELD_MOUSE`, `SNAILS`, `SLUGS`, `LEAF_SPOT`, `POWDERY_MILDEW`, `DOWNY_MILDEW`, `RUST`, `BLIGHT`, `WILT`, `MOSAIC_VIRUS`

### PEST_CONTROL_ACTION

Master Data list `PEST_CONTROL_ACTION` as the ETH-OAN pack seeds it.

`CTRL_CHEMICAL`, `CTRL_BIOLOGICAL`, `CTRL_CULTURAL`, `CTRL_NONE`

### WEED

Master Data list `WEED` as the ETH-OAN pack seeds it.

`ANNUAL`, `BIENNIAL`, `PERENNIAL`, `KHARIF_SUMMER`, `RABI_WINTER`, `YEAR_ROUND`, `GRASSY`, `SEDGE`, `BROADLEAF`, `AQUATIC`, `TERRESTRIAL`, `PARASITIC`, `EPIPHYTIC`, `NOXIOUS`, `POISONOUS`, `ALLELOPATHIC`, `INVASIVE`, `CLIMBING`, `ROSETTE`, `CREEPING`, `ERECT`

### CROP_DISEASE

Master Data list `CROP_DISEASE` as the ETH-OAN pack seeds it.

`LEAF_SPOT`, `POWDERY_MILDEW`, `DOWNY_MILDEW`, `RUST`, `BLIGHT`, `WILT`, `MOSAIC_VIRUS`, `SMUT`, `ANTHRACNOSE`, `ROOT_ROT`

### CROP_GROWTH_STAGE

Master Data list `CROP_GROWTH_STAGE` as the ETH-OAN pack seeds it.

`GS_EMERGENCE`, `GS_VEGETATIVE`, `GS_FLOWERING`, `GS_GRAIN_FILLING`, `GS_MATURITY`

### INFESTATION_SEVERITY

Master Data list `INFESTATION_SEVERITY` as the ETH-OAN pack seeds it.

`SEV_LOW`, `SEV_MEDIUM`, `SEV_HIGH`

## Where the pieces live

| Piece | Where |
|---|---|
| Import configuration (one row per form) | `meta_data/registry-configurations/g2p_registry_import_file_configurations.sql` |
| Data models `file_import_to_crop_<form>_intake` | `meta_data/data-models/data_models.sql` |
| Key paths (`$.headers.*`, payload `$.body`) | `meta_data/registry-inbound-message-rules/incoming_model_key_paths.sql` |
| Semantic patterns (pass-through enricher) | `meta_data/registry-inbound-message-rules/incoming_model_semantic_patterns.sql` |
| Incoming templates and their documents | `incoming_templates.sql`, `meta_data/register-metadata/g2p_registry_documents.sql` |
| Jinja templates | `templates/crop_file_import_<form>_intake.j2` |
| Tests | `cropsown-extension/tests/test_file_import.py` |

The ODK connector keeps its own data model `odk_to_crop_intake`; file import does not touch it.

## Operating notes

- The import worker sends rows as the sender `Staff Portal`. That sender must exist as an active partner in Partner Management, or the first row aborts the whole file.
- The worker supplies the service token for the approval workflow itself (the Crop Sown extension requests one from the approval engine when a worker has no user token), so the worker needs the `REGISTRY_FARMER_REFERENCE_AWE_*` settings.
- Crop year: the years the registry accepts are the values of the Master Data list `CROP_YEAR` (stored codes 2026 and 2027 in the ETH-OAN pack, displayed as 2019 Ethiopian calendar (2026) and 2020 Ethiopian calendar (2027) — current and next year only, no past years), checked like the production season, on every channel. Imports always take the stored Gregorian year code, never the displayed label. Which years are open is controlled solely in Master Data (no code change), so rolling over on the Ethiopian New Year (11 September, or 12 September in leap years) versus 1 January Gregorian is decided when publishing the next `CROP_YEAR` version. The ODK forms and the static list filter in `g2p_register_schemas.sql` carry the same years copied in at build time (`odk/tools/build_mds_forms.py`), so rebuild and upload the forms and update the filter after the list changes.
- Sample rows are not kept here. Sample import files belong in the openg2p-data repository.
