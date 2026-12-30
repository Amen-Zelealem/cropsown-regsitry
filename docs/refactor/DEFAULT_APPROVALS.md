# OpenG2P default approval configuration

The native AWE integration is used, without registering the geographic service
(geographic approval was deferred on 27 October 2026). The policy pattern is the
upstream Farmer 1.2 example under this registry's own `.default` keys: two
sequential stages, `on_empty=block`. Since 28 October 2026 each stage completes
on one decision (`mode=any-n`, `mode_value=1`) from either the named officer or
`admin`: Stage 1 officers lists `alex.carter` and `admin`, Stage 2 officers
lists `nina.patel` and `admin`. Self/repeat approval restrictions stay `false`,
so `admin` may decide both stages. The Farmer registry seeds the same shape, so
every registry approves the same way. These are example reviewer IDs; this
change creates no users or IAM grants.

Databases seeded before 28 October hold the six `.default` stages with
`mode=all`. `50_either_officer_or_admin.sql` moves exactly those stages, by id,
to `any-n`/1 in place; the insert-only rule file adds the `admin` rules. Policy
keys, stage ids, rule ids and the register bindings do not change, so open
tasks keep their policy and the Farmer-reference receiver keeps one binding.

Domain intake and Farmer-reference change requests remain separate. Identity
verification, durable onboarding, target approval, stale-update checks and
activation dependencies are unchanged; this does not add automatic approval.
Reference workflow delivery uses the effective native policy without resolving
geographic candidates unless a policy explicitly requests geographic context.

New `.default` policy keys isolate these definitions from old geographic policy
versions. Only the extension-owned future-request bindings are reset, retaining
their IDs. Existing policies, stages, tasks, decisions, assignments and IAM/DP
grants are neither edited nor deleted. Existing open tasks retain their policy.

Farmer itself already inherits the native two-stage defaults. No upstream
OpenG2P source or chart dependency was changed. Chart/seed promotion gates are
separate and remain closed; this source change does not claim a live reset.

Restored databases also contain competing legacy bindings. The native resolver
uses a single result per scope, so these must be reconciled during the reset.
Seeding resets future routing and retains the canonical binding ID for duplicate scopes. (The
`g2p_approval_binding_archive` snapshot table was removed with the Farmer-reference tables.) Existing AWE policy/task rows are unchanged. No geographic IAM
or data-policy assignment is removed.

## No approval outside a task

Core also exposes two staff calls that apply a change on one user's say-so,
without an approval task: `/intake-form-data/approve_intake_form_submission`
(`intakeSubmission:approve`, held by Intake Validator and Technical
Administrator) and `/change-requests/approve_change_request` plus
`/change-requests/approve_change_request_for_core_data`
(`changeRequest:approve`, held by Technical Administrator). The role catalog
is registered by the platform chart and is not changed here, so
`direct_approval.py` refuses both service calls for every caller, `admin`
included. Decisions made in an approval task are unaffected: the workflow
engine's signed decision reaches `approve_submission_with_session` and
`approve_change_request_from_awe_webhook`, which the guard does not touch.
`reject` calls and the verification calls stay available.

## Farmer changes from other registries go through review

The Farmer register's identity and record status section bindings name
`registry.change_request.cropsown-farmer.default`. This policy has two officer stages
with no skip condition, so changes from other registries wait for both stages. The
binding rows retain their IDs so seed upserts apply the setting to existing databases.
The Farmer-reference intake form keeps its separate auto-approve binding for new farmers.

Existing requests keep the policy they started with. The policy definition is
mirrored in `configuration/farmer-reference-awe-policy.json`.
