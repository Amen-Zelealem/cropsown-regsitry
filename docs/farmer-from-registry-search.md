# Farmer from the Farmer Registry (asynchronous search)

Describes how a Farmer reaches this registry from the Farmer Registry (`farmer-enrichment.md` covers the lookup identity and secrets). Almost all of it is OpenG2P's own pipeline and configuration.

```
Submit (Crop)            Farmer Registry                 Crop connector / pipeline
 Farmer not here? ──signed DCI search──▶ /dci/async/search (ACK)
                                          answer, signed, to topic
                                          farmer-registry.search-response.crop.v1 ──▶ WebSub receiver
                                                                          ──▶ /partner/ingest_data (signature checked
                                                                              against PARTNER_FARMER_REGISTRY)
                                                         classify ─ no Farmer row ─▶ ADD    ─▶ Farmer intake form ─▶ approval ─▶ Farmer register
                                                                  └ Farmer row ────▶ UPDATE ─▶ change request (identity) ─▶ approval ─▶ Farmer register
```

* **New farmer: an intake (form submission).** The pipeline's ADD fills the Farmer sections from
  `templates/crop_farmer_search_response_intake.j2` (seed `meta_data/register-metadata`).
* **Farmer already here: a change request.** An UPDATE of a known record is always a change request in the OpenG2P
  pipeline; one request per message, for the identity section (seed `97w_farmer_update_from_registry.sql`).
  The platform classifies an update to one section per message, so the profile fields an update must carry sit in the
  identity section: marital status is there as a read-only choice that holds the Farmer Registry's code (SINGLE, MARRIED,
  WIDOWED, DIVORCED, SEPARATED, UNKNOWN) and shows its word.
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
* **Submit, then approval.** A Crop record whose Farmer is not in the Farmer register is submitted as usual. With
  `REGISTRY_FARMER_REFERENCE_ASYNC_SEARCH_URL` set, Submit asks the Farmer Registry for the Farmer
  (`farmer_reference/request.py`, `farmer_gate`). The approval is refused until the answer has added the Farmer: the
  decision call is stopped before the workflow engine records it (`awe_proxy.py`), and each attempt asks again.
  Rejecting never waits. With the setting unset, such a record can be submitted but not approved. A Fayda Alias Number that
  is not the Farmer's own is refused at Submit, or at approval when the Farmer arrives later. A Farmer ID the
  Farmer Registry does not know never arrives, so the approver rejects it.
* **Intake auto-approve (accepted tradeoff).** The pipeline-only Farmer intake form is bound to a policy that
  approves without a task. What guards it is the signature on the message (PARTNER_FARMER_REGISTRY's key) and
  that no human can use that form; an unsolicited but validly signed answer from the Farmer Registry would still
  add that Farmer, which the Farmer Registry vouches for anyway. Matching answers to outstanding requests is not
  built. To require people, point the form's binding at the default intake policy.

## The Farmer's own change notice

The platform sends one notice to one section, the identity section, which holds no status. After the Celery worker
creates the identity change request for a profile notice whose `record_status` is ACTIVE or INACTIVE and differs from
the stored Farmer, it also raises one change request on the record status section (`farmer_reference/status.py`,
invoked via `pipeline_change_request.py` where AWE is configured). It names the notice's sender partner and uses the
same approval policy as the identity section. Approving the status change marks active Crop Sown records for that
farmer with `Farmer inactive in the Farmer Registry` (and clears that reason on reactivation).

On every approved farmer change the Farmer Registry also publishes `farmer-registry.farmer-profile.v1`: the farmer
id and the same `farmer_reference` block as the search answer (without the photo and the land list). The Crop
connector receiver wraps and signs it, and the pipeline treats it exactly like the search answer (seed `97x`):
a new Farmer becomes an intake, a known one an identity change request, both under the same approval bindings.
So an approved change in the Farmer Registry reaches Crop without anyone searching. The notice that names the
farmer only (`farmer-registry.farmer-profile.changed.v1`) is unchanged, for Livestock.

The profile notice is not consent-checked per request (the search is); it goes to whoever subscribes to the topic
at the WebSub hub. The topic is therefore seeded inactive in the Farmer Registry: enable it (`is_active`) only after hub subscriptions are
limited to the Crop connector and the ministry has accepted the exposure.

Origin: the notice is not signed by the Farmer Registry. The hub-to-connector call is authenticated (HMAC), but
the connector then signs the notice as the Crop partner, so the platform cannot tell who published it. A second
condition for enabling the topic is therefore that only the Farmer Registry may publish to it at the hub; the
better fix is for the Farmer Registry to sign the notice, so the receiver can use `sign_registry_payload: false`
and verify it against `PARTNER_FARMER_REGISTRY`, as for the search answer.

## Deployed by

| What | Where |
|---|---|
| Farmer topics `farmer-registry.search-response.crop.v1` (PARTNER) and `farmer-registry.farmer-profile.v1` | farmer-registry `50_outgestion.sql` |
| Partner `PARTNER_FARMER_REGISTRY` and its key | oan-helm `environments/*/values/commons-partners.yaml` |
| WebSub receivers: search answer (`sign_registry_payload: false`, the Farmer signed it) and profile notice (`true`) | `ci/deploy/definitions.{newdev,staging}.yaml` |
| `REGISTRY_FARMER_REFERENCE_ASYNC_SEARCH_URL` | oan-helm `environments/*/values/cropsown.yaml` |
| Seeds, template, policies | this package |

Consent: the Crop partner's Consent Manager policy must allow the subject type `farmer_id` (the sync lookup needs it too).

## Platform gaps worked around (registry-platform 1.2.2-rc.625)

* `pipeline_change_request.py`: the Celery worker lacks the section payload validator and never starts the approval
  workflow of a pipeline change request. Both are added for the Celery worker only; remove when the platform does them.
* The Farmer register's `post_ingest` no longer refuses writes: a Farmer can now be added by an approved intake.

## Python removed

`farmer_reference/validate.py` (the synchronous "does this Farmer exist" check) and the Fayda-to-Farmer-ID
resolver (`controllers/farmer_resolve.py`, `farmer_reference/resolve.py`, `POST /oan/farmer-reference/resolve`).
The iFarm integration now holds an event that has no Farmer ID until one is supplied (it no longer fills it from
the Fayda Alias Number), and the sample-data loader reads the Farmer ID from this registry's Farmer register (a person
not there yet waits for the next run). Kept: `farmer_reference/lookup.py`, which the reactivation check uses.
