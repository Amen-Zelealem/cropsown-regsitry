# Farmer lookup: the first intake section

Every intake form of the Crop Sown registry starts with one section, **Farmer lookup**
(section id and mnemonic `crop_farmer_lookup`), on the four intake forms (Planning, Cultivation, Sowing, Harvesting). It holds exactly two fields, and the section is titled "Enter either Farmer ID or FAN":

| Field | Rule |
| --- | --- |
| Farmer ID | FR- followed by 10 digits. Required while the FAN is empty. |
| Fayda Alias Number (FAN) | Placeholder "16-digit FAN". 16 digits, spaces allowed. Required while the Farmer ID is empty. A 12-digit number is refused. |

There is no FIN anywhere on the form, no Verify with Fayda button and no Farmer reference status on the
intake (decision of 2026-10-28: Crop Sown and Livestock do not use eSignet). Production Season stays the second section.

## How it works

- `cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data/zz-oan/10_farmer_lookup.sql` creates the section and binds it first on
  every intake tab. The folder sorts after `register-metadata/`, and the seed applies every
  file under `meta_data/` in sorted path order, so this file runs after the older identity
  overlays on every deploy and replaces what they re-apply. It is idempotent and safe on an
  upgrade; no fresh install is needed.
- The old intake identity section (cropsown_intake_record_section_01 and cropsown_common_intake_record_section_01) stays in the database but is no longer bound to an
  intake tab. Its bindings are removed by their explicit ids each deploy, because the base
  binding file re-adds them.
- The FAN field writes the stored column `fayda_fan_id` directly. Either one of the two fields is enough:
  each is required while the other is empty (a `require` rule in the section metadata, checked on save and
  submit by `required_fields.py`). A submission with a FAN and no Farmer
  ID takes the Farmer ID from the Farmer Registry's answer when it is submitted (`CropIntakeService`), and
  stores it as the link.
- The ODK and DCI templates put the farmer identity block under `crop_farmer_lookup`.
