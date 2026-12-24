# Changelog

Notable changes to the Crop Sown Registry, newest first, in the format of [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versions are the repository version in `init.yaml` (see [release](docs/release.md)). Before this file, the history is
the git log and the pull requests.

## [Unreleased]

### Removed

- Staff-role approver rules: approvals name `alex.carter` then `nina.patel`, plus `admin`, as OpenG2P's reference setup names users.
- The read-only Latitude and Longitude under Kebele in Crop location: the map's own Latitude and Longitude set the
  same values, so the section showed them twice.

### Changed

- Crop by category (G2R-921): in Add crop planning and Add cultivation the Crop list shows only the crops of the
  chosen Crop category in Master Data. Choosing a crop fills Scientific name (and Local name and, in Planning, Growth
  duration once Master Data has them) and clears those Master Data has none for; Cropping system is filled only when
  Master Data defines one. A new category clears a crop that is not in it. Planned date and area stay as typed.
  Where Master Data gives no crop a category, the full list stays and nothing is filled or cleared.
  Crop's own field part; no core change.
- Season fills Start date and End date on the screen (G2R-923): picking the Season in Add crop planning, Add
  cultivation and both cluster tables sets Start and End from the season's start and end month and day in Master Data
  (CROP_SEASON) and the crop year; a season that runs past the year end ends in the next year. Start and End can still be
  typed: a season without dates in Master Data fills nothing. A changed Season with no dates empties the ones the
  previous season gave, a row opened after the crop year changed moves the season's dates to it, and typed dates of
  an unchanged season are kept. Crop's own field part; no core change.
- New intake lists the forms in crop stage order (G2R-917): Planning, Cultivation, Sowing, Harvesting. OpenG2P sorts
  them by their key, so the keys are now `Crop 1 planning intake` to `Crop 4 harvesting intake`; the names people see
  stay the same in every language. Approval tasks raised before the change show the form's English name.
- Farmer look-up on screen (G2R-922): a complete Farmer ID or FAN finds the farmer among the records already in Crop,
  fills the other identifier and shows the farmer's name, gender and place under the field. A farmer not in Crop yet
  is still fetched from the Farmer Registry at Next.
- Pick one of the farmer's plans (G2R-924): in Add cultivation, with "Is planning record created?" Yes, the farmer's
  plans for the intake's crop year and season are listed by plot, season and crop; picking one fills Land ID, crop,
  land, season, dates, crop details and location at once. The actual date, growth duration and crop area stay the
  user's. Both use OpenG2P's own register search through the staff portal's routes; no core change, no server code.
- Staff pick dates in the Gregorian calendar, in place of the Ethiopian one. Stored values do not change.
- Crop maps take any place on Earth (latitude -90..90, longitude -180..180) instead of Ethiopia only.
- Submissions open in List view for everyone (a view chosen earlier on the old setting is reset once).
- Map location: Latitude and Longitude are read-only and filled only by Use my location, which sits beside them; clicking or dragging the map no longer moves the pin; the device's coordinates are kept whole instead of rounded to 7 places; a refused, timed-out or unavailable location says how to try again.

### Fixed

- A Farmer Registry update that changes a farmer's name now changes the Farmer name and the record title too.
- A farmer who is Inactive in the Farmer Registry and new to Crop is added as Inactive, with the reason if the message
  has one.
- Submissions ID column (G2R-913): a Planning file import row with only the FAN, and a DCI submission, now show the
  Farmer ID, or the FAN when there is no Farmer ID. They showed a blank ID and the farmer's name with the year.
- File import accepts negative latitude and longitude and refuses values outside -90..90 and -180..180 in plain words; it used to refuse every negative coordinate. Coordinates are kept exactly as written.
- A Cultivation row that names its Planning row by Land ID now keeps what the Planning row fills in when the staff
  portal saves it (the fill was made on a copy of the row and lost): Season, Crop, Total land area, location and the
  crop's details. Season and Crop are asked for only when there is no Planning row to fill them. The crop's own
  details come only from a Planning row of the same crop, and a land planned with several crops does not get a Crop
  chosen for it, so a Cultivation row may differ from Planning.
- When an earlier stage holds a Land ID more than once, the Total land area compared is that of the most
  recently approved record. A change request that names only the row it edits is now compared too.
- Cultivation, Sowing and Harvest rows (web, ODK, file import, change requests) are refused when their Total land
  area differs from the one an earlier stage holds for the same Land ID, farmer, crop year and season.
- Portal language: the Form Submissions and Tasks pages, the Farmer and cultivation cluster section headers, field
  labels and master data options follow Amharic, Afaan Oromoo and Tigrinya. Pesticide and variety names stay in
  Latin script. Wording that was not already used in the registry needs a native speaker's confirmation.
- A Farmer deactivated (or reactivated) in the Farmer Registry now changes the Farmer's status here: the Farmer profile notice asks for a change on the Farmer record status section, which follows the same approval policy as the identity update from the notice.

### Added

- A production release from `main`: `ci/deploy/oan-chart-prod.json` pins the staging rc UAT ran with ATI's values from
  oan-helm `environments/ati`, and the operator actions `prod-dry-run` and `prod-deploy` on `main` deploy it to ATI
  (`ci/pipelines/prod.groovy`, `ci/deploy/deploy-prod.sh`): `--atomic`, a database backup reference required, and only
  from the pinned version or one listed in `upgradeFrom`. Rollback runbook: `docs/prod-rollback.md`. Guard:
  `test/test_prod_pin.py`.
- An infestation row can name several diseases: Disease type is a list of CROP_DISEASE codes (a jsonb column, a multi-select on the
  form, a select_multiple question on the Sowing ODK form, semicolon separated in file import).
- Staff portal roles approve through the workflow engine: Data Validator (change requests) or Intake Validator
  (intake) at stage 1 and Data Supervisor at stage 2, as AWE role rules on the staff portal client
  (`awe_meta_data/70_staff_role_approvers.sql`). Before, only the named officers and `admin` were ever assigned an
  approval task, so a Data Supervisor saw no Approve or Reject buttons.
- `ci/validate.sh` runs every test in `test/`, and GitHub runs the staff UI widget tests on Node 22 (#318).
- Guard tests for contracts between files that nothing checks at runtime (#319):
  - base model columns match the platform pin, and the models match the register definitions;
  - every seed INSERT has ON CONFLICT;
  - consent scope ids are releasable by the DCI search response;
  - `search_text` is built from real columns;
  - AWE policy keys join across the registry and AWE seeds.
- Coverage reports of `cropsown-extension/src`, with no minimum yet, and a lint over every Python file with the
  rules in `ruff.toml`. `ci/README.md`: where each check runs (#320).
- `docs/deployment.md`, `docs/release.md` and this changelog.

### Changed

- Amharic translations for every field label on the registers, intake forms and popups (about 250 labels, plus Harvest, Sowing
  and Other that stayed English). With the portal in Amharic, Planning and Submission no longer show English labels.
  Afaan Oromoo and Tigrinya still need translated labels from native speakers.
- Land ID and Land ID (cluster) are plain text with no enforced format; only a value of spaces alone is refused
  (#317).
- Sowing date and Date of observation may be future dates (#317).
- ODK forms 2026.11.20.2: land area row checks, Crop Year required in all four forms, and text answers that keep
  a new line, quote or backslash from breaking ingestion (#317).
- A change request on the Crop record's status section changes only the status and its reason (other values it
  carries must be the record's current ones). Closing a record runs none of the whole-record data checks, so its
  final approval no longer fails and leaves it Pending with the record Active. Reopening a record is refused while
  the farmer has another active record for the crop year or the linked Farmer is not active.
- A farmer deactivated (or reactivated) in the Farmer Registry gets a change request here that sets the Farmer's
  status, approved through the Farmer register's approval policy; the Crop records that name the farmer then say
  "Farmer inactive in the Farmer Registry".

### Fixed

- Bulk upload: a file made for another form (for example a Planning file in the Cultivation import) is no longer imported with its extra columns ignored. Its rows fail in Incoming Messages naming the unexpected columns and the sample file to use. The column check used a macro that raises only in the plain Jinja environment, not in the chainable one the import worker can run. The platform still accepts the file at upload; refusing it there needs a platform change.
- Bulk upload: a file that is not a CSV or Excel sheet of the form (an image, a document) fails its row with "This file is not a CSV or Excel file of the <form> template" and says which sample file to use. The platform still accepts the file at upload; refusing it there needs a platform change.
- A field's validation message shows its sentence in the registry's language instead of its key: a wrong Farmer
  ID said `validation_farmer_id`, an early date `validation_sowing_date_min`. The pinned widget package shows a
  schema's `patternMessage` / `minDateMessage` as it is, so the staff UI override translates `validation_*` keys in
  every widget error (`ui/staff-ui/overrides/src/oan/validationMessages.ts`). Platform code is unchanged.

### Known issues

- A farmer who is Active again keeps the old inactive reason text.
- A Farmer Registry notice that changes a farmer's details is not applied, status included, while another identity
  change for that farmer is waiting for approval. This includes a reactivation of a farmer whose saved full name is
  out of date against the name parts ([farmer search](docs/farmer-from-registry-search.md)).
- 13 search fields of the Harvest, Infestation, Planning, Production and Sowing registers are not columns, so they
  never reach `search_text` and a record cannot be found by them. They are listed in `test/test_search_text.py`.
- `scripts/bump-rp-version.sh` moves only the Dockerfiles and the `Jenkinsfile`. The platform version in
  `ci/pipelines/dev.groovy`, the test image and `ci/refactor/` is moved by hand ([release](docs/release.md)).
