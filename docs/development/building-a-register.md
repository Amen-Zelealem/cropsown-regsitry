# Building a register in this extension

How to extend `cropsown-extension`: add a register or table, build its screens, add rules and check the change. The
[extension README](../../cropsown-extension/README.md) describes the package. The generic OpenG2P pages
[building a registry](https://docs.openg2p.org/products/registry/registry/developer-zone/building-a-registry) and
[UI extendability](https://docs.openg2p.org/products/registry/registry/design/ui-engineering-design/ui-extendability)
give background; where they differ from the code here, follow the code.

## Order of choice

Make each change at the first level that can do it:

1. **Configuration and metadata**: section, field and layout in `section_ui_schema`, colour in the registry theme,
   labels and translations in the language pack.
2. **A registered widget** in `ui/staff-ui/overrides/src/oan/widgets/register.ts`.
3. **A file override** under `ui/staff-ui/overrides/`, as a last resort. It replaces a whole platform file, so check it
   again at every platform upgrade.
4. **Python** in the extension, only when nothing above works. Give the reason in the pull request. CI fails a pull
   request that adds or grows a Python file under `cropsown-extension/src/` unless it has the `python-justified` label.

Never change the platform itself.

## 1. Registers and tables

Every entry in `g2p_register_definitions` has a `register_purpose`:

| Kind | Meaning | Here |
|---|---|---|
| `REGISTER` | Top-level record that staff search and change. It can have a functional ID. | `CropSown` (with a functional ID), `Farmer` |
| `TABLE` | Repeating child rows of a register (`master_register_id`). | `Planning`, `Cultivation`, `Sowing`, `Production`, `Harvest`, `Infestation`, `Cluster`, `CultivationCluster`, all under `CropSown` |

The platform also defines `PROGRAM_REGISTER` and `CORE_TABLE`; this registry uses neither.

A child row points to its parent with `link_internal_record_id`, the parent's `internal_record_id`.

### Add a register or table

1. Choose a CamelCase mnemonic and a fixed UUID. The platform finds your classes by the mnemonic, so it is hard to
   change later.
2. In `register_domain/models/<name>.py` add the live, history and intake classes: `G2PRegister<Mnemonic>`,
   `G2PRegisterHistory<Mnemonic>` and `G2PIntakeForm<Mnemonic>`. Build all three from one column mixin: a column
   missing from one of them breaks approval.
3. In `register_domain/schemas/<name>.py` add `G2PRegisterSchema<Mnemonic>`, `G2PRegisterHistorySchema<Mnemonic>` and
   `G2PIntakeFormSchema<Mnemonic>`.
4. In `register_domain/services/g2p_register_domain_service_<name>.py` add `G2PRegisterDomainService<Mnemonic>`
   with `validate_domain_attributes`, `construct_record_name` and `construct_search_text`. The last two are
   synchronous and cannot query other registers.
5. Export every class from the `__init__.py` of `models`, `schemas` and `services`. The platform looks them up by name.
6. In `app.py`, add the three model names to `MODEL_NAMES` (tables are created from this list) and the service name to `SERVICE_NAMES`. Keep a parent before its children.
7. Add the seed rows in `meta_data/register-metadata/`: `g2p_register_definitions`, `g2p_register_sections`, `g2p_register_schemas`,
   `g2p_register_ui_tabs`, `g2p_register_ui_tab_sections`, then the `g2p_intake_form_*` rows.
8. If the register gets functional IDs, add its prefix in `register_domain/id_generator/g2p_id_generator_service.py`
   and its pool, under the lowercased mnemonic, in `helm/openg2p-cropsown-registry/values.yaml` (`idTypes`).

`__init__.py` installs `_PlatformAliasFinder`. The platform imports the package as `openg2p_registry_extensions`,
and without the finder a submodule runs twice and fails with `Table ... is already defined`. Do not remove it.

## 2. Forms: sections, tabs and widgets

The staff UI draws every form from the `section_ui_schema` JSON in `g2p_register_sections`: a section holds panels,
and panels hold widgets.

- A tab (`g2p_register_ui_tabs`) lists its sections in `g2p_register_ui_tab_sections`. Intake forms have their own
  `g2p_intake_form_ui_tabs` and `g2p_intake_form_ui_tab_sections`. One section can be used in several places: its
  content is shared, its order is not.
- A register tab's `tab_label` must match `^[a-z][a-z0-9_]*$` and have a translation. A label such as `Profile` seeds
  without an error and then breaks the record page. Intake tabs do not have this rule.
- `registry_languages.sql` replaces the whole translation set on every seed run. Add new keys in that file.
- Data paths are `<section_register_id>.<field>`.

### Widgets

`ui/staff-ui/deps.json` pins the platform staff UI to commit `29d2a239`. At that commit the widget library has these
22 widgets; read its source at that commit, not only the public docs:

`text`, `textarea`, `number`, `boolean`, `date`, `datetime`, `select`, `multi-select`, `radio`, `checkbox`, `file`,
`phone`, `geo-hierarchy`, `table`, `dialog-table`, `register-lookup`, `parent-lookup`, `display`, `profile`,
`header-section`, `scores-display`, `id-authentication`.

This repository adds `oan-geo-point` and replaces `select` (cascading lists) and `number` with its own versions.

- Common keys: `widget`, `widget-id`, `widget-type`, `widget-label`, `widget-data-path`, `widget-required`,
  `widget-readonly`, `widget-data-validation`, `widget-data-format`, `widget-data-source`, `widget-data-options`.
- Coded drop-downs read Master Data, not a list in this repository:

  ```json
  "widget-data-source": {"type": "api", "method": "POST", "service": "attributes", "endpoint": "values",
    "params": {"attribute_id": "CLUSTER_STATUS"}, "labelKey": "value_display", "valueKey": "value_code"}
  ```

  An `attribute_id` that is not in Master Data gives an empty list and no error. Use `"type": "static"` only for a
  fixed choice such as yes or no.
- `widget-data-options.actions` shows, hides, enables, disables or requires a field from a condition on another field.
- `"calendar": "ethiopic"` in `widget-data-format` changes only the picker. The stored value is Gregorian
  `YYYY-MM-DD`.

### Example to copy

Section `cs_sowing_details` in `meta_data/register-metadata/g2p_register_sections.sql`, table `cs_sowing_details_table`: columns from Master Data, columns shown and required from `cluster_status`, and Ethiopian calendar dates.

### Local staff UI

In `ui/staff-ui`, `npm run dev` builds the pinned platform UI into `.app/` and copies `overrides/` over it. Run
`npm run reset` after you change `deps.json` or delete an override.

## 3. Required fields and rules

`widget-required` and `widget-data-validation` are settings of the web form. The platform applies them on screen; a
rule that the data must always satisfy has to be applied by this repository's server code.

- Required fields: `required_intake.py` reads `widget-required` from the section metadata and checks intake saves
  and submissions from every channel (web, ODK, partner).
- Value rules (pattern, length, range): write them in the domain service. Shared checks are in
  `register_domain/services/field_rules.py`.
- Cross-field rules: `validate_domain_attributes`, which the platform calls on intake saves and change requests.

Database columns are mostly nullable, so do not rely on `NOT NULL` for a required field.

## 4. Check the change

- `bash ci/validate.sh`: lint and the tests in `test/`, including `test_metadata_consistency.py` (field names against
  model columns), `test_seed_on_conflict.py` and `test_consent_scopes.py`.
- `bash ci/validate.sh --native` also runs `cropsown-extension/tests`, which need the platform packages.
- Platform version: the image pins are in the `docker/*/Dockerfile` files and the pipeline files, and the staff UI
  pin is in `ui/staff-ui/deps.json`. `test/test_rp_pin_lockstep.py` checks that the image pins agree.
- The seed job runs `psql` with `ON_ERROR_STOP=0`. A failing statement is skipped, with all its rows, the rest of the
  file runs, and the job still succeeds. Every `INSERT` needs `ON CONFLICT`, because the seed runs on every upgrade.
- Removing a metadata row from a file does not remove it from an existing database. That needs SQL that deletes it, in
  `meta_data/zz-upgrades/`.

### Changes to an existing database

The same approach as OpenG2P's farmer registry (1.4.2). Check a change on a database made by the previous release, not
only on an empty one; `cropsown-extension/tests/test_existing_database_upgrade.py` does this for the columns.

| Change | What to do |
|---|---|
| New table | Nothing more: `create_migrate` creates it when the staff API starts. |
| New column | Add it to the model, nullable. `add_missing_columns` (`app.py`) adds it to existing tables at start-up. |
| Text field becomes a multi-select | Call `convert_text_to_list` in `migrate_database` (`app.py`). |
| Other column type change | Write a function for it next to `convert_text_to_list`. Drop any reporting view that reads the column first. |
| Stored values, removed rows, dropped columns | An SQL file in `meta_data/zz-upgrades/`. The seed job runs these after the other `meta_data`, on every upgrade, so each must be safe to run again. |

## 5. Where things are

| Path under `cropsown-extension/src/openg2p_registry_cropsown_extension/` | Holds |
|---|---|
| `__init__.py` | Version and `_PlatformAliasFinder` |
| `app.py` | Model and service lists, start-up |
| `register_domain/` | Models, schemas, domain services and ID generator |
| `meta_data/` | Seed SQL: `register-metadata/`, `registry-configurations/` (languages, themes), message rules and templates |
| `awe_meta_data/` | Approval policy and approver seed, applied to the approval (AWE) database |
| `templates/` | Jinja templates for partner messages and file import |
| `ingestion_pipeline/` | Enricher services for incoming records |
| `required_fields.py, required_intake.py` | Required-field checks |
| `pipeline_change_request.py, awe_proxy.py, ...` | Platform extensions, installed from `app.py` |
| `intake_worker.py` | Loaded by the Celery worker (`CELERY_IMPORTS`); installs there what ingested records need |

## 6. Mistakes that give no error

Check these for every change to metadata, templates or models.

- [ ] A field has the same name in the model, `widget-data-path` or `column-key`, the Jinja template and
      `docker/db-seed/reporting_views.sql`. A difference gives an empty field.
- [ ] In a `dialog-table`, columns are named by `column-key`, and their conditions read the same row.
- [ ] Child records in outgoing data are keyed by the mnemonic in `snake_case`, never a plural.
- [ ] In an incoming template for an update, the keys are `section_mnemonic` values. Other keys are dropped.
- [ ] A consent scope name is a top-level key of `templates/openg2p_cropsown_to_dci.json.j2`. Another name releases nothing
      (`test/test_consent_scopes.py`).
- [ ] Every `attribute_id` exists in the Master Data of that environment.
- [ ] Rows written by raw SQL have no `record_name`, `search_text` or place hierarchy unless the SQL sets them, so
      search does not find them.
- [ ] Partner API answers can be HTTP 200 for a business error. Read the response body.
