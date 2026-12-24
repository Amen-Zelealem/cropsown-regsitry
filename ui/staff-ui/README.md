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

The five overrides below compensate for gaps in the pinned OpenG2P platform staff UI (`deps.json`: `29d2a23`, `@openg2p/registry-widgets` `1.1.9-dev.17`). Each is kept as technical debt until OpenG2P ships the upstream fix.

1. **Intake form Cancel returns to the registry (#332, G2R-259)**
   - **Why it exists:** Cancelling a new Planning, Cultivation, Sowing, or Harvesting intake form navigated to the submissions list (`/intake-form/<type>`) and ran `window.location.reload()`, leaving staff on the form instead of returning to `/<locale>/register/<type>`.
   - **Files:** `ui/staff-ui/overrides/src/app/[locale]/intake-form/[type]/new/[intakeFormId]/page.tsx`, `ui/staff-ui/overrides/src/oan/intakeCancel.ts` (test: `test/intake-cancel.test.mjs`).
   - **Change vs. `29d2a23`:** Copies the platform `new/[intakeFormId]/page.tsx` and replaces `onCancel` (`router.push` to `/intake-form/${registerType}`) with `leaveIntakeFormToRegistry(window, locale, registerType)`, which rewrites history to `/<locale>/register/<type>` (so the platform's trailing `window.location.reload()` in `MultiSectionAccordionForms.tsx` stays on the registry) and calls `location.assign`.
   - **Upstream change to delete it:** Remove `window.location.reload()` from `handleCancel` in `MultiSectionAccordionForms.tsx` and make the intake Cancel destination configurable (or route to `/register/<type>`) without copying the page.

2. **Row-dialog cross-column numeric limit (#382, G2R-238)**
   - **Why it exists:** In the Add crop planning dialog, entering a `Planned crop area` (`planned_area`) greater than `Total land area` (`land_area`) gave no immediate message until Next hit the server.
   - **Files:** `ui/staff-ui/overrides/src/oan/widgets/OanNumberWidget.tsx`, `ui/staff-ui/overrides/src/oan/widgets/rowLimit.ts`, `ui/staff-ui/overrides/src/oan/widgets/register.ts` (metadata in `cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data/register-metadata/g2p_register_sections.sql`; test: `test/row-limit.test.mjs`).
   - **Change vs. `29d2a23`:** Wraps `NumberInputWidget` globally for `widget: 'number'`. Upstream `validateWidget` supports only static numeric `min`/`max`, and `DialogTableWidget` clears `widget-data-path` inside row dialogs (`DialogTableField`), so a `{path}` limit cannot be read. For columns with `oan-max-column`, `OanNumberWidget` reads the sibling dialog cell (`<table>-dlg-<n>-<column>`) from Redux and dispatches `setError` with `oan-max-message` when either value changes. Clicking Save in the dialog still closes and saves the row because `DialogTableWidget` validates only static `widget-data-validation` and clears cell errors on Save.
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

## Docker

The image has no `.app/`, so `npm install` clones once. `npm run build` then skips the clone and applies `overrides/` before the Next build.

```bash
cd farmer-registry
docker build -f docker/staff-ui/Dockerfile \
  -t openg2p/openg2p-farmer-registry-staff-ui:local .
```
