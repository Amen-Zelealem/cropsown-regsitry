-- Farmer from a Farmer Registry search answer.
--
-- On Submit, Crop sends the Farmer Registry a signed asynchronous DCI search (POST /dci/async/search).
-- The registry answers on the PARTNER WebSub topic farmer-registry.search-response.crop.v1; the
-- connector's WebSub receiver hands the answer to the platform's ingestion pipeline, which
--   classifies it with the semantic pattern below (no Farmer row yet: ADD),
--   passes it through the enricher untouched,
--   renders crop_farmer_search_response_intake.j2 into the Farmer sections of this intake form, and
--   finalizes a Farmer intake that goes through the form's approval.
-- Approving it adds the Farmer to this registry's Farmer register, the master of every Crop record.
-- Ids are uuid5 over the URL namespace of
-- https://oan.invalid/seed/inbound/farmer-registry.search-response.crop.v1/<row kind>.

INSERT INTO "public"."g2p_registry_documents" ("document_id","document_store_id","bucket","source_filename","created_by","created_at") VALUES
('crop_farmer_search_response_intake_document','crop_farmer_search_response_intake.j2','templates','crop_farmer_search_response_intake.j2','seeder','2026-12-10 00:00:00')
ON CONFLICT ("document_id") DO UPDATE SET "document_store_id" = EXCLUDED."document_store_id", "source_filename" = EXCLUDED."source_filename";

INSERT INTO "public"."g2p_intake_form_definitions" ("form_id","register_id","form_mnemonic","form_description","number_of_verifications","used_only_in_ingestion_pipeline") VALUES
('farmer_registry_search_response_form','fa120001-0000-4000-8000-000000000001','Farmer from Farmer Registry','A Farmer the Farmer Registry answered a search for, added here for approval',1,TRUE)
ON CONFLICT ("form_id") DO UPDATE SET "register_id" = EXCLUDED."register_id", "form_mnemonic" = EXCLUDED."form_mnemonic", "form_description" = EXCLUDED."form_description", "number_of_verifications" = EXCLUDED."number_of_verifications", "used_only_in_ingestion_pipeline" = EXCLUDED."used_only_in_ingestion_pipeline";

INSERT INTO "public"."g2p_intake_form_ui_tabs" ("tab_id","form_id","tab_label","tab_order") VALUES
('farmer_registry_search_response_tab','farmer_registry_search_response_form','Farmer',10)
ON CONFLICT ("tab_id") DO UPDATE SET "form_id" = EXCLUDED."form_id", "tab_label" = EXCLUDED."tab_label", "tab_order" = EXCLUDED."tab_order";

INSERT INTO "public"."g2p_intake_form_ui_tab_sections" ("tab_section_id","tab_id","section_id","section_order") VALUES
('farmer_registry_search_response_tab_identity','farmer_registry_search_response_tab','cropsown_farmer_identity_section_01',10),
('farmer_registry_search_response_tab_personal','farmer_registry_search_response_tab','cropsown_farmer_personal_section_01',20),
('farmer_registry_search_response_tab_socio_economic','farmer_registry_search_response_tab','cropsown_farmer_socio_economic_section_01',30),
('farmer_registry_search_response_tab_contact','farmer_registry_search_response_tab','cropsown_farmer_contact_section_01',40),
('farmer_registry_search_response_tab_location','farmer_registry_search_response_tab','cropsown_farmer_location_section_02',50)
ON CONFLICT ("tab_section_id") DO UPDATE SET "tab_id" = EXCLUDED."tab_id", "section_id" = EXCLUDED."section_id", "section_order" = EXCLUDED."section_order";

INSERT INTO public.data_models ("data_model_id","data_model_mnemonic","pattern_for_data_model","response_template_document_id","is_active") VALUES
('609e3d74-6701-5051-915e-c4a9b3c65b5b','FARMER_REGISTRY_SEARCH_RESPONSE_V1','$.body.header.action=>^on-search$','crop_farmer_changed_v1_response_document',TRUE)
ON CONFLICT ("data_model_id") DO UPDATE SET "pattern_for_data_model" = EXCLUDED."pattern_for_data_model", "is_active" = EXCLUDED."is_active";

INSERT INTO public.incoming_model_key_paths ("key_path_id","data_model_id","key_path_for_message_id","key_path_for_sender","key_path_for_signature","key_path_for_signature_payload","is_list","key_path_for_list_elements") VALUES
('32184c82-a591-5a10-bf97-b1cf7efb089d','609e3d74-6701-5051-915e-c4a9b3c65b5b','$.body.header.message_id','$.body.header.sender_id','$.body.signature','$.body[''header'',''message'']',FALSE,'')
ON CONFLICT ("key_path_id") DO NOTHING;

INSERT INTO public.incoming_model_register_semantic_patterns ("register_semantic_pattern_id","data_model_id","register_id","pattern_for_register","key_path_for_record_identifier") VALUES
('462f1806-e86c-59f3-affc-ef3d1b809fac','609e3d74-6701-5051-915e-c4a9b3c65b5b','fa120001-0000-4000-8000-000000000001','$.body.header.action=>^on-search$','$.body.message.search_response[0].data.reg_records[0].farmer_reference.farmer_id')
ON CONFLICT ("register_semantic_pattern_id") DO UPDATE SET "pattern_for_register" = EXCLUDED."pattern_for_register", "key_path_for_record_identifier" = EXCLUDED."key_path_for_record_identifier";

INSERT INTO public.incoming_model_semantic_patterns ("semantic_pattern_id","data_model_id","register_id","intake_form_id","section_id","pattern_for_register","pattern_for_intake_form","pattern_for_section","key_path_for_business_payload","raw_payload_enricher_class") VALUES
('ef1139e0-fa9c-5d8f-99ae-8471ee6236bc','609e3d74-6701-5051-915e-c4a9b3c65b5b','fa120001-0000-4000-8000-000000000001','farmer_registry_search_response_form',NULL,'$.body.header.action=>^on-search$','$.body.header.action=>^on-search$','$.body.header.action=>^NEVER_CLASSIFY$','$.body.message.search_response[0].data.reg_records[0]','G2PPassThroughEnricherService')
ON CONFLICT ("semantic_pattern_id") DO UPDATE SET "pattern_for_register" = EXCLUDED."pattern_for_register", "pattern_for_intake_form" = EXCLUDED."pattern_for_intake_form", "key_path_for_business_payload" = EXCLUDED."key_path_for_business_payload", "raw_payload_enricher_class" = EXCLUDED."raw_payload_enricher_class";

INSERT INTO public.incoming_templates ("template_id","register_id","data_model_id","template_document_id","jsonld_expansion_required","created_at") VALUES
('1c0ac4d4-d900-5ffb-99ff-4d8c9e6cd2fd','fa120001-0000-4000-8000-000000000001','609e3d74-6701-5051-915e-c4a9b3c65b5b','crop_farmer_search_response_intake_document',FALSE,'2026-12-10 00:00:00')
ON CONFLICT ("template_id") DO NOTHING;

-- The intake is approved by the workflow engine without review (awe_meta_data/60_farmer_from_registry_auto_approve.sql).
INSERT INTO "public"."g2p_registry_awe_policy_configurations" ("awe_policy_config_id","policy_scope","register_id","intake_form_id","section_id","policy_type","policy_key") VALUES
('d15e4f21-838b-58d4-92b4-59de4bcd7a4e','INTAKE_FORM','fa120001-0000-4000-8000-000000000001','farmer_registry_search_response_form',NULL,'registry.intake_form','registry.intake_form.cropsown-farmer.auto-approve')
ON CONFLICT ("awe_policy_config_id") DO UPDATE SET "policy_key" = EXCLUDED."policy_key";
