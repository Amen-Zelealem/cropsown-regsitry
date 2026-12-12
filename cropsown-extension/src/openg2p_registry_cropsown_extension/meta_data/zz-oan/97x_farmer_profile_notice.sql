-- A Farmer the Farmer Registry reports with its profile on the notice topic farmer-registry.farmer-profile.v1.
--
-- The notice (farmer-registry: farmer_registry_farmer_profile_v1.j2) carries the farmer_reference block the DCI
-- answer carries, so it goes through the same two paths as the answer to Crop's asynchronous search
-- (97v_farmer_from_registry_search.sql and 97w_farmer_update_from_registry.sql), with the same template, the
-- same intake form and the same approval bindings: a Farmer not in this registry becomes an intake (ADD), a
-- known one a change request for the identity section (UPDATE). Only the message shape differs: the Crop
-- connector wraps the notice in its own signed envelope, so the notice is at $.body.message.payload and the
-- signature is the connector's (the receiver in ci/deploy/definitions.*.yaml signs it).
-- The record is identified by farmer_reference.farmer_id, the same field the template renders, so the record
-- targeted and the data written cannot name different farmers.
-- Ids are uuid5 over the URL namespace of
-- https://oan.invalid/seed/inbound/farmer-registry.farmer-profile.v1/<row kind>.

INSERT INTO public.data_models ("data_model_id","data_model_mnemonic","pattern_for_data_model","response_template_document_id","is_active") VALUES
('ff2f9803-5f2a-51e2-ab70-225cb58c01e6','FARMER_REGISTRY_FARMER_PROFILE_V1','$.body.message.payload.event_type=>^farmer-registry[.]farmer-profile[.]v1$','crop_farmer_changed_v1_response_document',TRUE)
ON CONFLICT ("data_model_id") DO UPDATE SET "pattern_for_data_model" = EXCLUDED."pattern_for_data_model", "is_active" = EXCLUDED."is_active";

INSERT INTO public.incoming_model_key_paths ("key_path_id","data_model_id","key_path_for_message_id","key_path_for_sender","key_path_for_signature","key_path_for_signature_payload","is_list","key_path_for_list_elements") VALUES
('2d3155e7-3d92-5ec5-9ffb-795140c3f499','ff2f9803-5f2a-51e2-ab70-225cb58c01e6','$.body.header.message_id','$.body.header.sender_id','$.body.header.signature','$.body.message.payload',FALSE,'')
ON CONFLICT ("key_path_id") DO NOTHING;

INSERT INTO public.incoming_model_register_semantic_patterns ("register_semantic_pattern_id","data_model_id","register_id","pattern_for_register","key_path_for_record_identifier") VALUES
('495e04c3-6a8f-52a9-9d9f-e888cbf4faf4','ff2f9803-5f2a-51e2-ab70-225cb58c01e6','fa120001-0000-4000-8000-000000000001','$.body.message.payload.event_type=>^farmer-registry[.]farmer-profile[.]v1$','$.body.message.payload.farmer_reference.farmer_id')
ON CONFLICT ("register_semantic_pattern_id") DO UPDATE SET "pattern_for_register" = EXCLUDED."pattern_for_register", "key_path_for_record_identifier" = EXCLUDED."key_path_for_record_identifier";

INSERT INTO public.incoming_model_semantic_patterns ("semantic_pattern_id","data_model_id","register_id","intake_form_id","section_id","pattern_for_register","pattern_for_intake_form","pattern_for_section","key_path_for_business_payload","raw_payload_enricher_class") VALUES
('a521db20-27b2-52d4-bdaf-fdf0ae7165ae','ff2f9803-5f2a-51e2-ab70-225cb58c01e6','fa120001-0000-4000-8000-000000000001','farmer_registry_search_response_form',NULL,'$.body.message.payload.event_type=>^farmer-registry[.]farmer-profile[.]v1$','$.body.message.payload.event_type=>^farmer-registry[.]farmer-profile[.]v1$','$.body.message.payload.event_type=>^NEVER_CLASSIFY$','$.body.message.payload','G2PPassThroughEnricherService'),
('101b8fd7-549c-50bf-94a5-37a4e965dfac','ff2f9803-5f2a-51e2-ab70-225cb58c01e6','fa120001-0000-4000-8000-000000000001',NULL,'cropsown_farmer_identity_section_01','$.body.message.payload.event_type=>^farmer-registry[.]farmer-profile[.]v1$','$.body.message.payload.event_type=>^NEVER_CLASSIFY$','$.body.message.payload.event_type=>^farmer-registry[.]farmer-profile[.]v1$','$.body.message.payload','G2PPassThroughEnricherService')
ON CONFLICT ("semantic_pattern_id") DO UPDATE SET "pattern_for_register" = EXCLUDED."pattern_for_register", "pattern_for_intake_form" = EXCLUDED."pattern_for_intake_form", "pattern_for_section" = EXCLUDED."pattern_for_section", "key_path_for_business_payload" = EXCLUDED."key_path_for_business_payload", "raw_payload_enricher_class" = EXCLUDED."raw_payload_enricher_class";

INSERT INTO public.incoming_templates ("template_id","register_id","data_model_id","template_document_id","jsonld_expansion_required","created_at") VALUES
('705e21fb-9cc1-5f2c-8641-6e7d80478dc5','fa120001-0000-4000-8000-000000000001','ff2f9803-5f2a-51e2-ab70-225cb58c01e6','crop_farmer_search_response_intake_document',FALSE,'2026-12-10 00:00:00')
ON CONFLICT ("template_id") DO NOTHING;
