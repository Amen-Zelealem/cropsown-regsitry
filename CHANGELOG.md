# Changelog

Notable changes to the Crop Sown Registry, newest first, in the format of [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versions are the repository version in `init.yaml` (see [release](docs/release.md)). Before this file, the history is
the git log and the pull requests.

## [Unreleased]

- New Dev uses the pinned values that turn sample data off and enable Farmer ID search on the partner API.
- A date left unfinished brings back the date from before it was entered, never a mixture of both, and "Enter the full date" stays until the date is finished, cleared or saved.
- The row window no longer accepts a Planned crop area, Actual crop area, Area sown or Area harvested larger than the Total land area: the message stays at the field and Save waits.
- Independent Sowing and Harvest area fields show a message as soon as they exceed Total land area, and the refusal on saving writes large areas as plain numbers.
- Quantities and areas below 0, and post-harvest losses above 100 percent, are refused in the row form before it is saved.
- The first section of the four intake forms says in its heading that a Farmer ID or a FAN is required.
- The estimated age of a farmer shows read-only in the Farmer identity section, so an update from the Farmer Registry reaches it.
- Changes to an existing farmer from another registry now wait for both officer approval stages.
- The staff API hides part of names, Farmer ID, FAN, phone numbers and email in the register, submission, change request and task lists and in Excel and CSV exports (`Abebe ****`, `FR-90000*****`); opening a record shows them in full.
- Excel and CSV exports also hide disability and exact coordinates, and keep only the year of a birth date. Staff with the new permission `register:export_full` (and `register:export`) can export the full data after giving a reason; `cropsown_full_export_log` keeps who, when, which register and why.
- `personal_data_fields.json` lists the fields to mask, with a rule for lists and one for exports.
- Ethiopian calendar dates now appear beside season start and end dates in Planning, Cultivation, Cluster and Cultivation Cluster rows; Farmer registration dates also have a display-only Ethiopian twin.
- The Crop sown list and its cards show the farmer name first, then Farmer ID and the place; the FAN stands behind Kebele and is no longer among the six columns shown.
- Equal crop rows are allowed, and cross-stage date checks use the earliest available date.
- The Planning, Cultivation, Cluster and Cultivation Cluster tables show Start date and End date as columns.

### Fixed

- Kebele codes show in full in lists and exports. Before, they were partly hidden like a personal number (`100101******`).
- The DA app finds a farmer's crop records again: a list searched by a complete Farmer ID shows that ID in full. Names, phone numbers, FANs and other farmers' IDs stay hidden.
- The staff and partner APIs keep idle connections longer than the ingress and the screens do. Before, they closed them after 2 seconds, and a request sent at that moment failed.
- Areas keep and show six decimals, as in the Farmer Registry. Before, 0.025 hectares was saved as 0.03 when it was typed, and shown as 0.03 when it came with the land.
- The rules for unfinished and refused dates also hold in the date box of widget package 1.2.0, which has a field each for day, month and year.
- A stored date can be removed again by deleting all its parts in the date box.
- Crop Submit and approval refuse a Farmer ID paired with another farmer's FAN, including when the local farmer has no FAN.
- Crop location stays out of Planning intake steps after submission; submitted pages keep the saved place without saving it again.
- Image builds retry staff portal `next/font` failures and iFarm place-list command failures, regardless of the error text.
- A crop record now gets its place (or keeps the kebele name when no single match exists) when a picked land has only a kebele name or a kebele name under a woreda instead of a code. Row saves wait in order so a slow look-up cannot overwrite a newer place.

### Removed

- Harvest yield per hectare, yield performance, fertilizer efficiency, land utilization and seed productivity figures, and their calculation.
- The translated friendly message for an invalid code; the raw code-choice refusal remains.
- The check that refused different locations for one Land ID across web, file and ODK rows.
- Translated words in new crop record names; new names use stored crop, season and area codes.
- Staff-role approver rules: approvals name `alex.carter` then `nina.patel`, plus `admin`, as OpenG2P's reference setup names users.
- The read-only Latitude and Longitude under Kebele in Crop location: the map's own Latitude and Longitude set the
  same values, so the section showed them twice.
- The read-only map of the land in the Planning, Cultivation, Sowing and Harvest rows. The land's place, Latitude and
  Longitude stay and are filled with the land as before; the Crop location map in Planning and Cultivation stays too.
- Crop location as a step of the Planning form. The place of the record is filled from the land of the first row that
  has one when the rows are saved. The record page still shows it.

Database columns and stored values remain; no data is dropped or rewritten.

### Changed

- The land list of an infestation incident names the sowing dates when several Sowing rows have the same crop on one land.
- Region, Zone, Woreda, Kebele, Kebele (other), Latitude and Longitude (Plot latitude and Plot longitude in cluster
  rows) of the land in the row windows of Planning, Cultivation, Sowing and Harvest show only when the land has a value
  for them; total land area, Sub-kebele and the crop map point stay.
- Crop category is required on the screen in Planning and Cultivation crop rows (ODK and file import are unchanged).
  Crop and Variety stay closed with a prompt until a crop category or crop is chosen, unless Master Data has no
  categories or the row already holds a value.
- Approved cluster plans are listed directly below Land ID with their full cluster name and Cluster ID.
- Cluster ID is shown as a read-only column in the cluster tables of Planning and Cultivation, and not in Sowing.
- Sowing Pest / Disease Occurrence in crop and cluster rows is a Yes/No dropdown with an empty Select choice.
- Cluster rows no longer compare their Land ID with the first crop row when the intake contains multiple lands.
- The FAN field shows its 16-digit help text on hover.
- The staff portal shows the ARTI logo and tab icon: openg2p-data is pinned to `7c216d4` (its PR #119; was `3a632bb`).
- Intake form Previous and Next (G2R-919): a button that can be used has a filled, contrasting look with its label
  and arrow; one that cannot is muted and cannot be clicked, tapped or reached with the keyboard. The first section
  shows a muted Previous instead of none. Crop's own style on the platform's buttons; no core change.
- Submissions has a visible List | Card switch beside the page arrows (G2R-918), in place of the three-dot menu:
  List is the default, the active view is highlighted and one click switches; the search, sort and page stay.
  Other lists and the user menu are unchanged. Crop's own Submissions page; no core change.
- Several Crop services starting at the same time no longer fail while old text columns are converted to lists.
- The headers of the crop record and of the Crop farmer record no longer carry who created and who last approved the
  record, nor when: a change request could alter it there. The values stay in the database, and for the rows of a crop
  record they are in the read-only Enumeration tab. The header no longer prints their four labels with a dash; a label
  shows only when it has a value.
- Crop rows fill themselves on the screen: Land ID is picked from the farmer's lands in the Farmer Registry or, with Yes
  to the question about an earlier record, from the approved rows of the earlier stages; what comes from there is grey.
  A land without a Land ID is listed but cannot be picked: add it in the Farmer Registry first.
  Varieties are listed for the chosen crop only, the season comes from the top of the form, and changing the farmer,
  crop year or season asks before it empties the rows.
- Infestation incidents in Sowing name a land of the Sowing details: Land ID is picked from the lands and crops entered
  there (on the record page, from the approved ones), and cluster status, cluster name and crop come with it and are
  grey. Type of infestation, date of observation and severity are required when a row is entered on the screen. The form
  cannot be submitted while a land with Pest / Disease Occurrence Yes has no incident; the message names the land. If a
  Sowing row changes later, the section names the incidents that no longer agree. ODK, file import and iFarm deliver
  their rows as before; a draft from them is stopped in the same way when staff submit it.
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
- The four crop forms ask in one order: the same in Planning and Cultivation, and the same in Sowing and Harvest, with
  Variety next to Crop. Land details always show and are read-only; of the land only the Land ID is required. "Plot
  Category" is "Crop life cycle" and sits with the crop, the question reads "Is there an approved plan?" or "Is there an
  earlier record?", and Harvest shows the Season. The development agent and supervisor are no longer asked; what is
  stored stays, and ODK and file import still send them.
- Farmer look-up on screen (G2R-922): a complete Farmer ID or FAN finds the farmer among the records already in Crop,
  fills the other identifier and shows the farmer's name, gender and place under the field. A farmer not in Crop yet
  is still fetched from the Farmer Registry after Submit.
- Pick one of the farmer's plans (G2R-924): in Add cultivation, with "Is planning record created?" Yes, the farmer's
  plans for the intake's crop year and season are listed by plot, season and crop; picking one fills Land ID, crop,
  land, season, dates, crop details and location at once. The actual date, growth duration and crop area stay the
  user's. Both use OpenG2P's own register search through the staff portal's routes; no core change, no server code.
- Staff pick dates in the Gregorian calendar, in place of the Ethiopian one. Stored values do not change.
- Crop maps take any place on Earth (latitude -90..90, longitude -180..180) instead of Ethiopia only.
- Submissions open in List view for everyone (a view chosen earlier on the old setting is reset once).
- Map location: Latitude and Longitude are read-only and filled only by Use my location, which sits beside them; clicking or dragging the map no longer moves the pin; the device's coordinates are kept whole instead of rounded to 7 places; a refused, timed-out or unavailable location says how to try again.
- Crop forms in the staff portal accept land data as the Farmer Registry or an earlier record holds it: a total area or
  location that differs from an earlier stage, an empty total area, and plain words for soil and ownership. Harvest
  accepts a land and crop that only Sowing holds. A Land ID stays required and the limits on the planned, sown and
  harvested areas stay. Rows from ODK, files and other systems are checked as before: their templates mark them in
  `sync_id`, so the templates must be loaded before or together with the new code. A stored location that is only a
  kebele name no longer refuses a later row with location codes, whatever sends it.
- Hand-entered Gregorian dates in crop rows and the Farmer form show their Ethiopian date beside them as staff enter
  the date; the twin is read-only.

### Fixed

- A Farmer's coded details (marital status, education level, language, disability, sources of income,
  farming type) show the words of their Master Data lists, as in the Farmer Registry, instead of the stored codes.
- Planning and Cultivation accept every crop of the list. The scientific names of Triticale, Pearl millet, Pigeon pea,
  Okra, Enset, Lemongrass, Spanish mint and Korerima hold ×, brackets or an apostrophe, and the section could not be
  saved with them. Local name accepts the same characters.
- Infestation incidents of the types Nutrient deficiency and Climate shock show their own fields (nutrient type, shock
  type, control method and so on). The form tested for codes that Master Data does not have, so they never appeared.
- Add sowing and Add harvest: a row for clustered land only can be submitted, corrected, and added to an approved
  record. Actual crop name, the date and the area or quantity were asked for although they are hidden for such a row,
  and one such row also stopped the correction of every other row. They are now required only where they are shown.
- Add sowing and Add harvest: a row cannot be saved without Cluster / non cluster status; the field says so. It used to
  add an empty row, which was refused only later with "Land ID is required". A row stored without a status asks for one
  when its section is corrected; ODK, file and iFarm rows are read as before.
- Saving an intake on an existing database failed with SYS-ERR-001 ("column other_kebele does not exist"). The staff
  API again adds the columns a table lacks when it starts, and converts Land preparation method and Disease type
  from text to lists, as OpenG2P's farmer registry does (1.4.2). Upgrade SQL goes in `meta_data/zz-upgrades/`.
- Cluster / non cluster status in Add sowing and Add harvest, and every other multi-select: the list closes after
  a tick, Select all or Clear all, and while it is open it stays under its field. It used to stay open where the
  field had been when the tick showed the rest of the row and the dialog grew.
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
- Rows of an intake form keep their own fields when a section is saved more than once. A new row could be saved over
  another one, because the portal gave it an id by its place in the server's answer: a pest incident then held a weed's
  fields, a Sowing or Harvest row those of another kind of land, or a row was lost. A new row now has its own id from
  the start. After a change of infestation type or cluster status, the fields of the former one are emptied.
- The lists of lands, crops and plans in the four crop forms show an area as it was entered: 10.13, not
  10.1300000000000007815970093361102044582366943359375, which is how the database keeps it. Real decimals (0.125) stay.
- The Sowing form is not submitted while an infestation incident does not agree with the Sowing details, for example
  after the crop of the row was changed or the row was removed: the message names the land until it is chosen again
  or the incident is deleted, on a new form and on a reopened draft, whatever sent it. A cluster name written with
  other capitals, a crop on a clustered land and values left empty are no disagreement.

### Added

- Kebele (other) in Add crop planning, cultivation, sowing and harvest, under Kebele: grey, filled from the
  land's Kebele (other) in the Farmer Registry (`other_land_kebele`), and carried from the plan or the earlier record.
  `POST /api/farmer-registry/lands` returns it as `other_kebele`.
- Infestation incidents in the Enumeration tab, read-only: for each incident its Land ID, crop and type of infestation,
  who entered it and when, and who approved it and when.
- Enumeration tab on the crop record, read-only: for each row of each stage and cluster table its land and
  crop, who entered it and when, who approved it and when, and who collected it. An ODK form's sender becomes the surveyor when none was typed and the
  account name is a name (letters only).
- Staff portal route `POST /api/farmer-registry/lands`: the active lands of a farmer, found by Farmer ID or exact FAN and read from the Farmer Registry with
  the user's own sign-in; land fields only, nothing personal. Its address is `FARMER_STAFF_API_URL` in the chart.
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
