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
| `CropIntakeService`: required fields, single crop record, farmer name, direct approval block, Fayda ID view, service token | Enforced or filled on save, submit and approve | No hook on submit or approve. Stays |
| `CropChangeRequestService` | Approval only through the workflow | Stays |
| `ScopedAweProxyControllerService` | Each registry sees its own approval tasks | Not checked whether approval configuration can scope tasks |
| `ApprovalFactsAweIntegrationService` | Marks a change as signed by the Farmer Registry | Yes, with the farmer search |
| `PipelineChangeRequestWorkerService` | The platform never starts approval for an ingested update | No. Not fixed in 1.3.2 either |
| `OANRegistrantAuthenticationService`, identity verification controller | Fayda verification during intake | Not assessed |
| History patches (`history_*`) | Record history fails to load without them | Platform bug. Stays until fixed upstream |
| `AttributeValueValidator` | Readable messages for invalid coded values | Only the wording is lost if removed |

## The farmer search

The extension searches the Farmer Registry at submit and asks it for farmers it does not
hold (`farmer_reference/`). OpenG2P's own way is for the Farmer Registry to publish
approved farmers and this registry to ingest them.

Removing the search depends on, in this order:

1. The ministry accepts the farmer profile notice, and publishing and subscriptions on the
   hub are limited. The notice is not consent-checked or signed by the Farmer Registry.
2. The notice is switched on in the Farmer Registry and received here.
3. Existing farmers are loaded once with file import.

Removing it before that leaves no way for a new farmer to arrive.

## To ask OpenG2P for

- Start approval for a change request raised by ingestion, and create the section payload
  validator in the Celery worker.
- A validation hook on intake submit and approval.
- A database session in `validate_domain_attributes`.
