# Farmer link

The Crop registry does not hold farmers. It does two things with a Farmer ID, and nothing else:

1. **Validates** that the farmer exists in the Farmer Registry.
2. **Links** to that farmer by storing the Farmer ID on the crop record.

The earlier Farmer-reference onboarding (local Farmer copies, held and pending intakes, a Farmer change
request and approval of its own, projection of names, address and profile onto crop records, a Farmer
change-notice receiver) was removed. Nothing about the farmer is copied here.

## Identifiers

- **Farmer ID** (`farmer_id`, the Farmer Registry's `functional_record_id`): `FR-` followed by exactly 10 or 12
  digits. Mandatory; it is the link key.
- **Fayda ID** (the Farmer Registry's `foundational_id`): optional. A FIN is exactly 12 digits (`fayda_fin`),
  a FAN exactly 16 (`fayda_fan_id`); neither is padded or converted. When entered, it must belong to the same
  farmer as the Farmer ID.

## How the check works

`farmer_reference/lookup.py` sends a signed, consent-carrying DCI search to the Farmer Registry Partner API
(`POST /dci/registry/sync/search`). A Farmer ID is searched with an `idtype-value` query of type `FID`; a Fayda ID
entered with it is checked against the signed answer. The answer must be signed by the pinned Farmer Registry key,
echo the request, hold exactly one ACTIVE record and carry the declared IDs. A Fayda ID alone (no Farmer ID, for the
`/oan/farmer-reference/resolve` endpoint used by the iFarm integration) is searched with an expression query on the
Fayda ID and returns the Farmer ID.

`farmer_reference/validate.py` applies the check, read only, on Validate and on Submit of a Crop Sown intake
(`CropIntakeService`) and before a closed record is reopened. A missing or malformed ID is reported by the field
checks; an unknown farmer, IDs of different farmers, an unapproved farmer and an unreachable registry each get their
own plain sentence (`farmer_reference/messages.py`) and issue code (`FARMER_NOT_FOUND`, `FARMER_IDENTITY_MISMATCH`,
`LOOKUP_UNAVAILABLE`).

## Configuration

All settings carry the `REGISTRY_FARMER_REFERENCE_` prefix: `DCI_URL`, `SENDER_ID`, `SOURCE_ID`, `SIGNING_KID`,
`SOURCE_KID`, `CONSENT_AUDIENCE`, `CONSENT_CONTROLLER`, `CONSENT_PURPOSE`, `CONSENT_SCOPES`, `SIGNING_KEY_FILE` (private
key, read-only Secret mount), `SOURCE_PUBLIC_KEY` (PEM) or `SOURCE_PUBLIC_KEY_FILE`, optional `SIGNING_ALGORITHM`
and `SOURCE_ALGORITHM` (`RS256` default, or `EdDSA`). `AWE_TOKEN_URL`, `AWE_CLIENT_ID` and `AWE_CLIENT_SECRET_FILE` let
an ingestion worker start the approval workflow for what it submits. `ci/refactor/deployment_guard.py` checks the
rendered workloads.

Approvals of crop records use the default fixed-reviewer pattern (see DEFAULT_APPROVALS.md).
