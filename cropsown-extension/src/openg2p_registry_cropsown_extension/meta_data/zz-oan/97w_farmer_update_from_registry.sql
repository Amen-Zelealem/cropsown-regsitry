-- A Farmer the Farmer registry reports about that is already in this registry: a change request.
--
-- The answer to Crop's asynchronous search (and a change notice carrying the same farmer_reference block)
-- reaches the pipeline as in 97v_farmer_from_registry_search.sql. When a Farmer row with that Farmer ID
-- exists the platform classifies it as UPDATE and raises one Farmer change request, for the one section
-- whose pattern matches (the platform raises one request per message), from the same template (that
-- section's part of crop_farmer_search_response_intake.j2). The identity section is the one kept in step.
-- Approval follows the binding below: an UPDATE signed by the Farmer Registry skips the two officer stages
-- (awe_meta_data/60_farmer_from_registry_auto_approve.sql); a staff edit of the same section does not. To
-- change the levels, edit that policy's stages or point the binding at another policy; nothing in code
-- decides it.
-- Ids are uuid5 over the URL namespace of
-- https://oan.invalid/seed/inbound/farmer-registry.search-response.crop.v1/<row kind>.

INSERT INTO public.incoming_model_semantic_patterns ("semantic_pattern_id","data_model_id","register_id","intake_form_id","section_id","pattern_for_register","pattern_for_intake_form","pattern_for_section","key_path_for_business_payload","raw_payload_enricher_class") VALUES
('10e105e8-1a13-5658-8567-3d299f9ce42e','609e3d74-6701-5051-915e-c4a9b3c65b5b','fa120001-0000-4000-8000-000000000001',NULL,'cropsown_farmer_identity_section_01','$.body.header.action=>^on-search$','$.body.header.action=>^NEVER_CLASSIFY$','$.body.header.action=>^on-search$','$.body.message.search_response[0].data.reg_records[0]','G2PPassThroughEnricherService')
ON CONFLICT ("semantic_pattern_id") DO UPDATE SET "pattern_for_register" = EXCLUDED."pattern_for_register", "pattern_for_section" = EXCLUDED."pattern_for_section", "key_path_for_business_payload" = EXCLUDED."key_path_for_business_payload", "raw_payload_enricher_class" = EXCLUDED."raw_payload_enricher_class";

-- The identity section already has its binding (register-metadata/zzz_farmer_reference_awe.sql); a second one
-- for the same scope would make the policy lookup fail ("Multiple rows were found"), so that row is repointed.
UPDATE "public"."g2p_registry_awe_policy_configurations"
SET "policy_key" = 'registry.change_request.cropsown-farmer.verified-update-skips-review'
WHERE "awe_policy_config_id" = 'd7114c08-d44a-5977-a6b7-e3ca91ad582d';
