# Farmer Staff UI

Extended staff-ui app for the farmer registry. The upstream staff-ui is cloned into `.app/` from `deps.json`. `overrides/` is copied on top.

The clone runs only when `.app/` is missing. `npm run dev`, `npm run build`, and `npm start` still apply `overrides/` so the current overlay is what Next serves.

Notes:

- Do not change anything inside `.app/`. It is generated and replaced.
- Keep the same folder structure in `overrides/` as staff-ui has inside `.app/`.

For example, these overrides replace the same paths inside `.app/`:

| `overrides/` | replaces |
|---|---|
| `src/components/ui/StatsCard.tsx` | `.app/src/components/ui/StatsCard.tsx` |
| `src/app/[locale]/register/[type]/page.tsx` | `.app/src/app/[locale]/register/[type]/page.tsx` |

| Path | Role |
|------|------|
| `deps.json` | Git pin (`repo` / `ref` / `path`) |
| `overrides/` | Farmer files copied onto the same paths in `.app/` |
| `scripts/` | Clone if needed, apply overrides, install `.app` dependencies |
| `.app/` | Generated app (gitignored; do not edit) |
| `.npmrc` | `package-lock=false` — wrapper has no lockfile; app lock is `.app/package-lock.json` |

## Commands

```bash
cd farmer-registry/ui/staff-ui
npm install            # clone only if .app/ is missing, apply overrides, install deps
npm run dev            # apply overrides, skip clone, start Next
npm run build          # apply overrides, skip clone, build Next
npm start              # apply overrides, skip clone, start the production server
npm run reset          # delete .app/ and clone again
```

## OAN dashboard background

`overrides/src/app/[locale]/page.tsx` shows the active theme's **Dashboard Image** as one
centered, cover-sized background on the home page. The upstream pattern and the illustration
below the cards are removed. db-seed sets the image from the shared `oan_theme` in
openg2p-data. To change it, edit a custom theme's Dashboard Image in the configurator, save,
select that theme in Registry Details if it is not already active, and reload the home page.
Removing the image leaves the theme's primary background color. Factory themes remain
read-only.

## Staff UI overrides kept as debt

The twelve overrides below compensate for gaps in the pinned OpenG2P platform staff UI (`deps.json`: `29d2a23`, `@openg2p/registry-widgets` `1.1.9-dev.17`). Each is kept as technical debt until OpenG2P ships the upstream fix.

1. **Intake form Cancel returns to the registry (#332, G2R-259)**
   - **Why it exists:** Cancelling a new Planning, Cultivation, Sowing, or Harvesting intake form navigated to the submissions list (`/intake-form/<type>`) and ran `window.location.reload()`, leaving staff on the form instead of returning to `/<locale>/register/<type>`.
   - **Files:** `ui/staff-ui/overrides/src/app/[locale]/intake-form/[type]/new/[intakeFormId]/page.tsx`, `ui/staff-ui/overrides/src/oan/intakeCancel.ts` (test: `test/intake-cancel.test.mjs`).
   - **Change vs. `29d2a23`:** Copies the platform `new/[intakeFormId]/page.tsx` and replaces `onCancel` (`router.push` to `/intake-form/${registerType}`) with `leaveIntakeFormToRegistry(window, locale, registerType)`, which rewrites history to `/<locale>/register/<type>` (so the platform's trailing `window.location.reload()` in `MultiSectionAccordionForms.tsx` stays on the registry) and calls `location.assign`.
   - **Upstream change to delete it:** Remove `window.location.reload()` from `handleCancel` in `MultiSectionAccordionForms.tsx` and make the intake Cancel destination configurable (or route to `/register/<type>`) without copying the page.

2. **Row-dialog cross-column numeric limit (#382, G2R-238)**
   - **Why it exists:** In the Add crop planning dialog, entering a `Planned crop area` (`planned_area`) greater than `Total land area` (`land_area`) gave no immediate message until Next hit the server.
   - **Files:** `ui/staff-ui/overrides/src/oan/widgets/OanNumberWidget.tsx`, `ui/staff-ui/overrides/src/oan/widgets/rowLimit.ts`, `ui/staff-ui/overrides/src/oan/widgets/rowRules.ts`, `ui/staff-ui/overrides/src/oan/widgets/register.ts` (metadata in `cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data/register-metadata/g2p_register_sections.sql`; tests: `test/row-limit.test.mjs`, `ui/staff-ui/tests/areaLimit.test.tsx`).
   - **Change vs. `29d2a23`:** Wraps `NumberInputWidget` globally for `widget: 'number'`. Upstream `validateWidget` supports only static numeric `min`/`max`, and `DialogTableWidget` clears `widget-data-path` inside row dialogs (`DialogTableField`), so a `{path}` limit cannot be read. For columns with `oan-max-column`, `OanNumberWidget` reads the sibling dialog cell (`<table>-dlg-<n>-<column>`) from Redux and dispatches `setError` with `oan-max-message` when either value changes. `rowWindowColumns` (`rowRules.ts`) also gives the sibling cell's value to the column as its static `max`, so that `DialogTableWidget`'s own check holds Save; `OanNumberWidget` shows `oan-max-message` in place of the platform's "Maximum value is ...". Used by Planned crop area, Actual crop area, Area sown and Area harvested against Total land area; a land without an area sets no limit.
   - **Upstream change to delete it:** Support sibling-field numeric limits (such as `maxField` / `minField` with custom messages, matching `minDateField` / `maxDateField`) in `@openg2p/registry-widgets` (`NumberInputWidget`, `useBaseWidget`, `validateWidget`, `TableWidget`) including inside `DialogTableWidget`, and enforce those bounds in `DialogTableWidget`'s `saveDialog` before closing.

3. **Ethiopian calendar popup placement (#385, G2R-821)**
   - **Why it exists:** The Ethiopian-calendar picker in `Edit Crop Planning` (and other dialogs or scrollable tables) opened clipped by overflow-scrolling ancestors.
   - **Files:** `ui/staff-ui/overrides/src/oan/widgets/calendarPopup.ts`, `ui/staff-ui/overrides/src/oan/widgets/register.ts`.
   - **Change vs. `29d2a23`:** Upstream `MultiCalendarDatePicker` renders `[role="dialog"][aria-label="Calendar"]` inline as an `absolute` child inside the field wrapper, which dialog bodies (`overflow-auto`) and table scrollers (`overflow-x-auto`) clip. `calendarPopup.ts` installs a `MutationObserver` on `document.body` that promotes the open popup to the browser top layer (`popover="manual"` + `showPopover()`, with a fixed-position fallback) and places it below or above its field anchor on open, scroll, and resize.
   - **Upstream change to delete it:** Render `MultiCalendarDatePicker`'s calendar popup in a portal (on `document.body` or top-layer `popover`) with viewport-aware positioning and portal-safe outside-click handling.

4. **Bulk upload sample file download in Import dialog (#386, G2R-803)**
   - **Why it exists:** Staff had to obtain the four crop import CSV templates from repository documentation instead of the **Import from file** dialog.
   - **Files:** `ui/staff-ui/overrides/src/features/intake-form/components/ImportModal.tsx`, `ui/staff-ui/overrides/src/oan/sampleFiles.ts`, `docker/staff-ui/Dockerfile` (test: `test/test_import_sample_files.py`).
   - **Change vs. `29d2a23`:** Copies upstream `ImportModal.tsx` to add a **Download sample file** link above `FileUploadField` keyed by `importFileConfig?.data_model_id` in `sampleFiles.ts`, while `docker/staff-ui/Dockerfile` copies the four CSVs from `import-templates/` into `.app/public/import-templates/`. Upstream `ImportModal.tsx` has no sample-file link or template download support on import configurations.
   - **Upstream change to delete it:** Add an optional sample/template file or download endpoint to import configurations (`g2p_registry_import_file_configurations` / `importFileConfig`) and render the download link in upstream `ImportModal.tsx`.

5. **Record number link on the farmer's page**
   - **Why it exists:** The platform's table widgets have no link setting, and a read-only cell shows any custom widget as plain text; only `parent-lookup` is looked up in the widget registry.
   - **Files:** `ui/staff-ui/overrides/src/oan/widgets/RecordLinkWidget.tsx`, `recordLink.ts`, `register.ts` (column settings `oan-record-register` and `oan-record-rows`; tests: `test/record-link.test.mjs`, `ci/widgets/check-record-link.sh`, which no pipeline runs: run it by hand whenever the pinned widget library changes).
   - **Change vs. `29d2a23`:** Registers `parent-lookup` as a pass-through: a marked column shows a link to the one row with that record number, every other column renders the platform's lookup.
   - **Upstream change to delete it:** A link setting on table columns.

6. **Crop rows that fill themselves**
   - **Why it exists:** `DialogTableWidget` drops enable and disable conditions inside its row window and gives a widget no way to fill or lock the other cells of the row.
   - **Files:** `ui/staff-ui/overrides/src/oan/widgets/`: `rowRules.ts` (the rules and the column marks), `farmRows.ts` (what is read), `RowFill.tsx`, `RowFields.tsx`, `useRowsGuard.tsx`, `varietyFilter.ts`, `useVarietyFilter.ts`, `useOptions.ts`, `OanDateWidget.tsx`, `useRecordContext.ts`; `overrides/src/shared/widgets/RegistryWidgetProvider.tsx` hands the rows the season of their crop record (tests: `test/row-rules.test.mjs`, `test/farm-rows.test.mjs`, `test/variety-filter.test.mjs`).
   - **Change vs. `29d2a23`:** Registers `dialog-table` and `date` as pass-throughs. In a table whose columns carry `oan-fill` marks, the row window reads the farmer's lands and earlier records, writes what is picked into the row and shows it grey. The window's Save checks static settings only, so these rules inform; the server decides.
   - **Upstream change to delete it:** Enable and disable conditions, and filling from a picked record, inside `DialogTableWidget`.

7. **Multi-select list closes after a tick and stays under its field**
   - **Why it exists:** In Add sowing and Add harvest a tick on Cluster / non cluster status shows the rest of the row; the centred dialog grows, the field moves up, and the list stayed open where the field had been, over other fields. Land preparation method used the same list.
   - **Files:** `ui/staff-ui/overrides/src/oan/widgets/OanMultiSelectWidget.tsx`, `ui/staff-ui/overrides/src/oan/widgets/multiSelectPopup.ts`, `ui/staff-ui/overrides/src/oan/widgets/register.ts` (test: `test/multi-select-popup.test.mjs`).
   - **Change vs. `29d2a23`:** Registers `multi-select` as a pass-through around `MultiSelectWidget`. Upstream portals the list to `document.body` with fixed coordinates taken when it opens, recomputes them only on a window resize, and closes only on an outside mousedown or a scroll outside the list. The wrapper sends a `scroll` event from the field when the value changes, which closes the list, and while the list is open it checks the field's place each frame and sends a window `resize` when the field has moved.
   - **Upstream change to delete it:** In `MultiSelectWidget`, close the list after a toggle (or make it configurable) and place it again when its trigger moves (`ResizeObserver` or anchored positioning).

8. **Infestation incidents that belong to a Sowing row**
   - **Why it exists:** A table cannot offer the rows of another section, and the intake form keeps its values in a store of its own, so nothing checks one section against another at Submit.
   - **Files:** `ui/staff-ui/overrides/src/oan/widgets/`: `incidentRules.ts` (the rules and the marks), `IncidentTable.tsx`, `useIncidentStop.ts`, `register.ts`; `overrides/src/features/intake-form/components/IntakeFormSections.tsx`, the platform's component that holds the Submit of the new form and of a reopened draft (test: `test/incident-rules.test.mjs`).
   - **Change vs. `29d2a23`:** A table with `oan-sowing-register` offers the lands of that register's rows; columns with `oan-sowing` take their value from the picked one. Several rows with the same crop on one land are one choice, which names their sowing dates: an incident stores the land and crop, not the row. `oan-row-validation` on a column adds checks to the row window only: `widget-data-validation` is checked again at Submit for every row, which would hold drafts from ODK, files and iFarm. Submit stops, on both pages, while a land with Pest / Disease Occurrence Yes has no incident or an incident names a land, crop or cluster no Sowing row has. What either side leaves empty is no contradiction. The server does not check these rules.
   - **Upstream change to delete it:** Options from another section's rows, checks across sections at Submit, and checks for typed rows only.

9. **A section filled from the lands of the rows**
   - **Why it exists:** The place of a crop record is the place of its land; a form section cannot take its values from the rows of another section.
   - **Files:** `ui/staff-ui/overrides/src/oan/widgets/landLocation.ts`, `useLandPlace.ts`; `overrides/src/features/intake-form/components/IntakeFormSections.tsx` (tests: `test/land-location.test.mjs`, `cropsown-extension/tests/test_place_from_land.py`).
   - **Change vs. `29d2a23`:** A form section with `"oan-from-land": [section ids]` is not shown as a step while the form is filled in or reviewed after submission. Only while filling in, after a save of one of the named sections it is saved with the place of the first row that has one, crop rows before cluster rows. Submitted pages use the plain section save. When a kebele is a name instead of a code, it is matched under its woreda when a level above is given or across the country (cached for the page, rejecting cut-off lists, 10-second limit) when only the kebele is given; an unmatched or repeated name is kept in `kebele_name` with `kebele` null. Row saves are queued in order so an earlier slow look-up cannot overwrite a newer place. Without a place, or when Master Data fails or does not answer in time, no chain is written (except a matching saved chain on failure or timeout) and the form can still be saved and submitted.
   - **Upstream change to delete it:** Values of a section taken from the rows of another section.

10. **Submissions page: intake ID label, List view first, List/Card switch (#248, #481, G2R-918)**
   - **Why it exists:** The Submissions list needed its own ID label and List as the first view, and staff could change the view only through the three-dot menu. OpenG2P has no setting or extension point for any of the three.
   - **Files:** `ui/staff-ui/overrides/src/app/[locale]/intake-form/[type]/page.tsx`, `ui/staff-ui/overrides/src/oan/SwitchedListPage.tsx`, `ListCardToggle.tsx`, `viewToggle.ts` (test: `test/list-card-toggle.test.mjs`).
   - **Change vs. `29d2a23`:** Copies the platform page. For the switch the page differs only in where it imports the list from: `EntityListPage` comes from `@/oan/SwitchedListPage` (two import lines and a comment), which wraps the platform's list, passes `ListCardToggle` in `actions` and re-keys the list so it opens in the chosen view (search, sort and page are the page's state and stay). The switch's style moves it after `PaginationBar` and hides the following `MoreMenu`, whose only items on this page are the two views; other pages keep `MoreMenu`.
   - **At the next OpenG2P upgrade:** Take the platform's page again, then import `EntityListPage` from `@/oan/SwitchedListPage` in it. Check on screen that only the switch shows: it relies on the platform list reading `viewStorageKey` when it mounts and on the menu button's `lucide-ellipsis-vertical` icon.
   - **Upstream change to delete it:** A visible view switch in `EntityListPage` (or a controlled `view`/`onViewChange` with `showViewToggle` on `MoreMenu`).

11. **Widget provider: Crop widgets, translated messages (#356), and section Previous/Next (G2R-919)**
   - **Why it exists:** Crop's own field types must be registered wherever registry widgets render; validation messages showed their key instead of their sentence; and the intake form's Previous/Next looked the same whether usable or not.
   - **Files:** `ui/staff-ui/overrides/src/shared/widgets/RegistryWidgetProvider.tsx`, `ui/staff-ui/overrides/src/oan/widgets/register.ts`, `ui/staff-ui/overrides/src/oan/validationMessages.ts`, `ui/staff-ui/overrides/src/oan/widgets/sectionNav.ts` (test: `test/section-nav.test.mjs`).
   - **Change vs. `29d2a23`:** Copies upstream `RegistryWidgetProvider.tsx`; imports `register.ts` (which registers the Crop widgets) and wraps the store so `validation_*` keys are translated. Previous/Next adds no line to the copy: `register.ts` adds the `sectionNav.ts` style sheet, and `validationMessages.ts` hands it the translated `common.previous`. `sectionNav.ts` styles the library's `.intake-form-prev-btn` / `.intake-form-save-btn` (contrasting fill when available, muted when disabled) and draws the first section's muted Previous as a CSS pseudo-element, which nothing can click or focus.
   - **At the next OpenG2P or widget library upgrade:** Check on the first, a middle and the last section that the classes `intake-form-edit-controls`, `intake-form-prev-btn` and `intake-form-save-btn` are still there and the label of Previous can be read.
   - **Upstream change to delete it:** A registration hook for extension widgets, translated validation messages in `@openg2p/registry-widgets`, and in `IntakeFormLayout` a disabled (not missing) Previous on the first section with distinct available/disabled button styles.

12. **Full export with a reason**
   - **Why it exists:** Exports hide part of the personal data. Staff with `register:export` and `register:export_full` may ask for the full data, with a reason that the staff API logs. The platform's export dialog has no place for the choice.
   - **Files:** `ui/staff-ui/overrides/src/app/[locale]/register/[type]/page.tsx`, `ui/staff-ui/overrides/src/features/export/register/components/ExportRecordsModal.tsx`, `ui/staff-ui/overrides/src/app/api/register/export-full-register-records/route.ts`, `ui/staff-ui/overrides/src/oan/fullExport.ts` (tests: `test/full-export.test.mjs`, `cropsown-extension/tests/test_full_export.py`).
   - **Change vs. `29d2a23`:** Copies the register page and the export dialog. The dialog gets a Partly hidden / Full data choice and a reason, shown only with both permissions; the page sends a full export to its own route. "Export again" in the history always asks for a partly hidden file.
   - **Upstream change to delete it:** Masked exports with a permission and a logged reason for full ones.

## Lands from the Farmer Registry

`overrides/src/app/api/farmer-registry/lands/route.ts` adds `POST /api/farmer-registry/lands` with
`{"farmer_id": "<10 digits>"}` or `{"fan": "<16 digits>"}`. Farmer ID takes precedence when supplied; FAN lookup compares the exact stored FAN in active Farmer search results. It asks the Farmer Registry's staff API (`FARMER_STAFF_API_URL`, set in the chart's
`staffUi.envVars`) with the signed-in user's own token, so the user needs `register:view` there. The answer holds the
active lands and only the fields the crop forms use. Test: `test/farmer-lands-route.test.mjs`.

## Docker

The image has no `.app/`, so `npm install` clones once. `npm run build` then skips the clone and applies `overrides/` before the Next build.

```bash
cd farmer-registry
docker build -f docker/staff-ui/Dockerfile \
  -t openg2p/openg2p-farmer-registry-staff-ui:local .
```
