# Where our rules go in the OpenG2P pipeline

Checked against the OpenG2P 1.2.1 packages running on New Dev, 2026-12-15.

## The flow

```
message -> partner ingest API
  classify    seed data: which register, new record or update
  transform   Jinja template, plus the named enricher class
    new:      intake form -> finalize -> approval -> register
    update:   change request -> approval -> register
  publish     topic configuration + template -> WebSub
```

## Hooks a register domain service gets

| Hook | When the platform calls it |
|---|---|
| `validate_domain_attributes` | Every section save and change request. No database session |
| `validate_intake_parent_link` | Every save of a child register's intake row. Has a session |
| `validate_intake_submission` | Only when someone presses Validate. Not on submit, approval or ingestion |
| `pre_approve`, `post_approve` | Around change request approval |
| `post_ingest` | After an approved intake is written to the register |

There is no hook on intake submit or approval.

## Platform services this extension replaces

| Replacement | Why | Can it go? |
|---|---|---|
| `CropIntakeService`: farmer check | Farmer ID must be a real farmer | Yes, to `validate_intake_parent_link` against the local Farmer register, once farmers arrive by notice |
| `CropIntakeService`: submission and session for season checks | `validate_domain_attributes` has no session | Likely, by moving the checks to `validate_intake_parent_link`. Not tried |
| `CropIntakeService`: required fields, single crop record, farmer name, direct approval block, FAN-only Farmer ID lookup, service token | Enforced or filled on save, submit and approve | No hook on submit or approve. Stays |
| `CropChangeRequestService` | Approval only through the workflow | Stays |
| `ScopedAweProxyControllerService` | Each registry sees its own approval tasks | Not checked whether approval configuration can scope tasks |
| `ApprovalFactsAweIntegrationService` | Marks a change as signed by the Farmer Registry | Yes, with the farmer search |
| `PipelineChangeRequestWorkerService` | The platform never starts approval for an ingested update | No. Not fixed in 1.3.2 either |
| `OANRegistrantAuthenticationService`, identity verification controller | Fayda verification during intake | Not assessed |
| History patches (`history_*`) | Record history fails to load without them | Platform bug. Stays until fixed upstream |
| `personal_data_masking`: the register, submission and change request searches, and the export worker's `write_rows` and `_process_export` | Lists and exports hide part of the personal data | When the platform masks lists and exports itself |
| `AttributeValueValidator` | Readable messages for invalid coded values | Only the wording is lost if removed |

## Masking another field

`personal_data_fields.json` lists only the fields to mask, with one rule for lists and one for exports:

| Rule | Shows |
| --- | --- |
| `show` | The value; a separate number of 9 to 16 digits in text is still partly hidden |
| `keep` | The value as it is, for places: a kebele code has 12 digits, like a personal number |
| `hide` | `****` |
| `id` | The first half of the digits: `FR-90000*****` |
| `name` | The first word: `Abebe ****` |
| `email` | `a****@example.com` |
| `year` | The year of a date |

To mask a field, add its exact column name and deploy the staff API (lists) and the Celery worker (exports). A field
that is not listed is shown, so a new column with personal data must be added here. A new column for a place code needs
`keep`. A name that no record has,
misspelled or not in the database, is ignored without an error. Of a field listed twice, the last entry counts. A rule
that does not exist hides the value. A missing file or one that is not JSON stops the service at start. The rules do not
apply to an opened record: staff edit it, and a masked value could be saved over the real one.

A list searched by a complete Farmer ID shows that Farmer ID in full, because the DA app (`oan_da_app_services`) matches
a farmer's crop records by it. Everything else in the rows stays hidden, and so do the IDs of other farmers.

## The farmer search

An enricher searches the Farmer Registry for a farmer this registry does not hold
(`ingestion_pipeline/enricher_services`), and Submit checks the FAN and status with the same search. OpenG2P's own way is for the Farmer Registry to publish
approved farmers and this registry to ingest them.

Removing the search depends on, in this order:

1. The ministry accepts the farmer profile notice, and publishing and subscriptions on the
   hub are limited. The notice is not consent-checked or signed by the Farmer Registry.
2. The notice is switched on in the Farmer Registry and received here.
3. Existing farmers are loaded once with file import.

Removing it before that leaves no way for a new farmer to arrive.

## Season checks when the database cannot answer

A section (Planning, Cultivation, Cluster, Cultivation cluster, Harvest) saved on "Next" compares its
Season with the Production season of the Crop record, which `resolve_production_season` looks up.
The platform gives `validate_domain_attributes` no session, so the lookup opens its own. The check
fails closed: a section is never saved without the comparison.

| Situation | Result |
| --- | --- |
| Production season found and different from the section's Season | Refused: "Season ... does not match the Production season ..." |
| Production season found and the same | Saved |
| Production season not found (no Crop record yet, or no pointer to it) | Refused: "The Production season could not be found. Enter the Production season in Farmer identity and save it first." |
| The lookup fails (database error, no session can be opened) | Refused: "The Production season could not be checked just now. Wait a minute and try again." |
| Any other cross-section check that cannot read (`run_record_cross_validation`, `run_previous_section_validation`) | Skipped; a refusal it does raise still stops the save |

The cases are pinned in `cropsown-extension/tests/test_season_check_fails_closed.py`.

## To ask OpenG2P for

- Start approval for a change request raised by ingestion, and create the section payload
  validator in the Celery worker.
- A validation hook on intake submit and approval.
- A database session in `validate_domain_attributes`.
