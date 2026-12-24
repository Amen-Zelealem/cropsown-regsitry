# Farmer lookup: identity and keys

How a Farmer is searched for in the Farmer Registry, and what happens with the answer, is in
[Farmer from the Farmer Registry](farmer-from-registry-search.md). This page covers who signs the search and with which
key.

* The sender is the Partner Management identity `Crop_sown_partner_internal` (`REGISTRY_FARMER_REFERENCE_SENDER_ID`).
  The Consent Manager looks up the signing key under this ID; the Farmer Registry's partner API uses its twin,
  `PARTNER_CROP_SOWN_PARTNER_INTERNAL`. The public key is approved under both, so rotate or disable both together.
* The private Ed25519 key is in Secret `crop-farmer-lookup-signing-ed25519` (namespace `crop`), key `private-key.pem`,
  and is read from a mounted file (`REGISTRY_FARMER_REFERENCE_SIGNING_KEY_FILE`). Each environment has its own key ID
  (`REGISTRY_FARMER_REFERENCE_SIGNING_KID`). The staging connector signs Farmer notices with the same key
  (`ci/deploy/cropsown-connector.staging.values.yaml`).
* The settings are in oan-helm `environments/*/values/cropsown.yaml`. Do not put lookup identities, environment URLs or
  private keys into shared chart defaults.
* The consent sent with a search has audience `crop-registry`, controller `farmer-registry`, purpose `registry_intake`
  and scopes `farmer_personal_details,farmer_reference`. Its subject type is `farmer_id`, or `fayda_fan_id` when only
  a FAN was given.

The Dev deployment run by Jenkins (`ci/deploy-crop-dev.sh`) runs `ci/refactor/deployment_guard.py` before the upgrade
and again after the rollout. It checks that the staff API, the Celery worker and Celery beat have the
`REGISTRY_FARMER_REFERENCE_*` settings, that the private key files are mounted read-only and that their Secret keys are
not empty.
