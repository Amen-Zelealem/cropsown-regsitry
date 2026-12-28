# Farmer from the Farmer Registry (signed search)

Describes how a Farmer reaches this registry from the Farmer Registry ([Farmer lookup: identity and keys](farmer-enrichment.md) covers who signs the search). Almost all of it is OpenG2P's own pipeline and configuration.

```
Submit (Crop)                  Crop pipeline                                              Farmer Registry
 Farmer not here? ──notice──▶  ingest service ─▶ classify (Farmer ID, ADD) ─▶ enricher ──signed DCI search──▶ /dci/registry/sync/search
   (Farmer ID only)                                                                   ◀──signed answer──
                               Farmer intake form ─▶ approval ─▶ Farmer register

Farmer Registry change ──profile notice──▶ WebSub receiver ─▶ ingest ─▶ no Farmer here: the same intake
                                                                        Farmer here: change request (identity) ─▶ approval
```

* **The notice Submit sends** is the Farmer Registry's own farmer-only shape
  (`farmer-registry.farmer-profile.changed.v1`: event id and Farmer ID), given to the platform's ingest service in
  process. Data model `FARMER_REGISTRY_FARMER_PROFILE_CHANGED_V1`; its enricher,
  `G2PFarmerRegistryEnricherService` in `ingestion_pipeline/enricher_services`, holds the signed, consented search and
  replaces whatever the message carried with the Farmer Registry's signed answer. A farmer the Farmer Registry does
  not have, or has as inactive, fails the message and no Farmer is added. The same class answers the FAN and status
  checks at Submit and reactivation.
* **New farmer: an intake (form submission).** The pipeline's ADD fills the Farmer sections from
  `templates/crop_farmer_search_response_intake.j2` (seed `meta_data/register-metadata`).
* **Farmer already here: a change request.** An UPDATE of a known record is always a change request in the OpenG2P
  pipeline; one request per message, for the identity section (seed `97w_farmer_update_from_registry.sql`).
  The platform classifies an update to one section per message, so the profile fields an update must carry sit in the
  identity section: marital status is there as a read-only choice that holds the Farmer Registry's code and shows the
  word of its Master Data list. Every coded Farmer field is shown this way, from the list the Farmer Registry uses;
  the answer carries codes, never labels.
* **Approval is configuration.**
  * A new farmer arrives through a form only the pipeline fills, so its intake binding is an auto-approve policy
    (one stage whose `skip_if` is always true; the workflow engine approves without a task).
  * An update of a farmer already here is a change request on the identity section, whose binding is shared with
    staff edits. Its policy (`registry.change_request.cropsown-farmer.verified-update-skips-review`) has the two
    officer stages, each skipped only when `change_type` is `UPDATE` and `source` is `farmer-registry`. The
    pipeline sets `source` to `farmer-registry` only when the message was signed by the Farmer Registry's own key
    (partner `PARTNER_FARMER_REGISTRY`); a staff edit, or a notice the connector signed itself, still goes to two
    people.
  * The levels are the ministry's: edit that policy's stages in the AWE editor (a stage without `skip_if` is
    always required), point the binding at `registry.change_request.cropsown-farmer.default`, or at any policy
    it builds.
* **What the screen checks.** The first step looks up each complete Farmer ID or FAN in Crop and fills only an empty
  paired field. When both are complete, it checks the pair against Crop and asks the Farmer Registry only when Crop
  cannot compare the pair. A clear difference shows a message under the Farmer ID and keeps the rows from showing
  lands; a failed, unanswered, or incomparable check shows no mismatch message. Submit runs the same check and waits
  up to 8 s: a clear difference stops Submit with the same message; a failed, unanswered, or incomparable check lets
  Submit continue. This screen message does not replace the server check.
* **Submit, then approval.** For a Farmer already in the local register, a FAN differing from the local FAN is
  refused. If the local farmer has no FAN, the gate first checks whether another active local farmer has the entered
  FAN, then searches the Farmer Registry by FAN and, if that answer does not identify this farmer, by Farmer ID.
  A FAN returned for another farmer, or a Farmer ID answer carrying a different FAN, is refused. A missing,
  inactive or not-approved search result does not establish a conflict; an unreachable or unverifiable answer stops
  the search, holds the approver's decision with its reason, and lets Submit continue. When the recorded approval is
  carried out, the pair is compared once more: a wrong pair is refused, an unreachable registry no longer holds it.
  These checks also normalize spaces in the FAN.
  A Crop record whose Farmer is not in the Farmer register is submitted as usual. With
  `REGISTRY_FARMER_REFERENCE_DCI_URL` set, Submit sends the notice above (`request_farmer`, `crop_intake_service.py`).
  The approval is refused until the Farmer has been added: the decision call is stopped before the workflow engine
  records it (`awe_proxy.py`), and each attempt searches the Farmer Registry and, if it accepts the Farmer, asks again
  (at most one message per farmer a minute). If it refuses (not found, inactive, not approved) or cannot be reached,
  the approver is told that reason. Rejecting never waits. With the setting unset, such a record can be submitted but
  not approved. Submit also asks the Farmer Registry about a Farmer not here yet, with or without a FAN, and waits up
  to 8 s: an inactive Farmer, or a FAN that is not theirs, is refused there. For any other answer, or none, the record
  is submitted and the reason is told at approval. A record entered with only a Farmer ID takes the Farmer's FAN at
  Submit, or at approval when the Farmer arrives later. Records approved before this keep an empty FAN, and a search
  by FAN does not find them.
* **Intake auto-approve (accepted tradeoff).** The pipeline-only Farmer intake form is bound to a policy that
  approves without a task. What guards it is that no human can use that form and that the details come from a signed
  Farmer Registry message: the search answer the enricher verified, or the profile notice. Anyone who may post to
  the partner ingest API with the farmer-only notice can make the registry fetch that farmer, never choose what is
  stored. To require people, point the form's binding at the default intake policy.

## The Farmer's own change notice

The platform sends one notice to one section, the identity section, which holds no status. After the Celery worker
creates the identity change request for a profile notice whose `record_status` is ACTIVE or INACTIVE and differs from
the stored Farmer, it also raises one change request on the record status section (`pipeline_change_request.py`,
where AWE is configured). It names the notice's sender partner and uses the
same approval policy as the identity section. Approving the status change marks active Crop Sown records for that
farmer with `Farmer inactive in the Farmer Registry` (and clears that reason on reactivation).

The same template (`crop_farmer_search_response_intake.j2`) handles the rest of the status in configuration:

* The identity section carries the full `farmer_name`, built from the name parts, so an approved update also renames
  the record.
* A reactivation raises one change request, the status one, when the identity details are unchanged. Known limit: the
  reactivated farmer keeps the old inactive reason text.
* A farmer who is `INACTIVE` and new to Crop gets `record_status` and the reason from a section that only this intake
  form has (`cropsown_farmer_intake_status_section`). An update reads the identity section only, so it never changes
  an existing farmer's status.

A notice that has to change a detail in the identity section fails as a whole, status included, while an identity change
for that farmer is waiting for approval. A notice that changes only the status goes through. Known limit: the full name
counts as a detail, so a farmer whose stored full name is out of date against the name parts is affected even when
only the status changed. The platform tries it six times, about 20 seconds apart, then shows it as FAILED
in Incoming Messages with no change request, and staff cannot process it again there. It is not taken up again: only a
later notice from the Farmer Registry for that farmer, after the waiting change is decided, brings the change in.

On every approved farmer change the Farmer Registry also publishes `farmer-registry.farmer-profile.v1`: the farmer
id and the same `farmer_reference` block as the search answer (without the photo and the land list). The Crop
connector receiver wraps and signs it, and the pipeline treats it exactly like the search answer (seed `97x`):
a new Farmer becomes an intake, a known one an identity change request, both under the same approval bindings.
So an approved change in the Farmer Registry reaches Crop without anyone searching. Crop does not subscribe to the
farmer-only notice (`farmer-registry.farmer-profile.changed.v1`); Submit sends one of that shape to itself.

The profile notice is not consent-checked per request (the search is); it goes to whoever subscribes to the topic
at the WebSub hub. The topic is therefore seeded inactive in the Farmer Registry: enable it (`is_active`) only after hub subscriptions are
limited to the Crop connector and the ministry has accepted the exposure.

Origin: the notice is not signed by the Farmer Registry. The hub-to-connector call is authenticated (HMAC), but
the connector then signs the notice as the Crop partner, so the platform cannot tell who published it. A second
condition for enabling the topic is therefore that only the Farmer Registry may publish to it at the hub.

## Deployed by

| What | Where |
|---|---|
| Farmer topic `farmer-registry.farmer-profile.v1` | farmer-registry `50_outgestion.sql` |
| Partners and their keys | oan-helm `environments/*/values/commons-partners.yaml` |
| WebSub receiver of the profile notice | `ci/deploy/definitions.{newdev,staging}.yaml` |
| `REGISTRY_FARMER_REFERENCE_*` search settings, on the staff API and the Celery worker | oan-helm `environments/*/values/cropsown.yaml` |
| Seeds, template, policies, enricher | this package |

`REGISTRY_FARMER_REFERENCE_ASYNC_SEARCH_URL` is no longer read. The seeds and the WebSub receiver of the answer to
the earlier asynchronous search (`FARMER_REGISTRY_SEARCH_RESPONSE_V1`) are still there but nothing asks for such an
answer now; removing them needs a data migration and is left for a later change.

Consent: the Crop partner's Consent Manager policy must allow the subject type `farmer_id`.

## Platform gaps worked around (registry-platform 1.2.2-rc.625)

* `pipeline_change_request.py`: the platform stores every repeated delivery, so a Farmer notice with an event ID
  already stored returns the first receipt; the Celery worker lacks the section payload validator and never starts the approval
  workflow of a pipeline change request. Both are added for the Celery worker only; remove when the platform does them.
* The Farmer register's `post_ingest` no longer refuses writes: a Farmer can now be added by an approved intake.

## Python removed

The `farmer_reference` package. The signed search is in the enricher; the status follow-up and the repeated-notice
guard are in `pipeline_change_request.py`; the Submit and approval checks are in `crop_intake_service.py`; the local
parent link is in the Crop Sown domain service. The asynchronous search request is gone.
