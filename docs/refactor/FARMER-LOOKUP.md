# Farmer lookup: the first intake section

Every intake form of the Crop Sown registry starts with one section, **Farmer lookup**
(section id and mnemonic `crop_farmer_lookup`), on the four intake forms (Planning, Cultivation, Sowing, Harvesting). It holds exactly two fields, and the section is titled "Enter Farmer ID or FAN (one of the two is required)":

| Field | Rule |
| --- | --- |
| Farmer ID | FR- followed by 10 digits. Optional on screen; submit is refused if both identity fields are empty. |
| Fayda Alias Number (FAN) | Placeholder "16-digit FAN". Help: "The 16-digit Fayda Alias Number, not the 12-digit Fayda ID." 16 digits, spaces allowed. Optional on screen; submit is refused if both identity fields are empty. A 12-digit number is refused. |

There is no FIN anywhere on the form, no Verify with Fayda button and no Farmer reference status on the
intake (decision of 2026-10-28: Crop Sown and Livestock do not use eSignet). Production Season stays the second section.

## How it works

- `cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data/register-metadata/g2p_register_sections.sql` defines the section. `g2p_intake_form_ui_tab_sections.sql` places it first on every intake form.
- The old intake identity section (cropsown_intake_record_section_01 and cropsown_common_intake_record_section_01) stays in the database but is no longer bound to an
  intake tab. Its bindings are removed by their explicit ids each deploy, because the base
  binding file re-adds them.
- The FAN field writes the stored column `fayda_fan_id` directly. Either identity field is enough. The empty section can be saved as a draft; on submit `CropIntakeService.finalize_submission_with_session` refuses a form where both are empty with `Enter either the Farmer ID (FR- followed by 10 digits) or the 16-digit FAN`. A submission with a FAN and no Farmer ID takes the Farmer ID from the Farmer Registry when submitted and stores it as the link.
- The ODK and DCI templates put the farmer identity block under `crop_farmer_lookup`; their ODK questions keep their existing conditional required rules.
