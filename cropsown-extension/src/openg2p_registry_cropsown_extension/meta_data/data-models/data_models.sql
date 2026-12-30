-- data_models: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."data_models" ("data_model_id","data_model_mnemonic","pattern_for_data_model","response_template_document_id","is_active") VALUES
('609e3d74-6701-5051-915e-c4a9b3c65b5b','FARMER_REGISTRY_SEARCH_RESPONSE_V1','$.body.header.action=>^on-search$','crop_farmer_changed_v1_response_document',TRUE),
('c331ba96-ac35-4014-9d13-4ef327f6b79b','DCI','$.body.header.data_model=>^DCI$','1f0953d4-f0fb-4336-a126-4d0519a74ffc',TRUE),
('ff2f9803-5f2a-51e2-ab70-225cb58c01e6','FARMER_REGISTRY_FARMER_PROFILE_V1','$.body.message.payload.event_type=>^farmer-registry[.]farmer-profile[.]v1$','crop_farmer_changed_v1_response_document',TRUE),
('file_import_to_crop_cultivation_intake','FILE_IMPORT_TO_CROP_CULTIVATION_INTAKE','$.headers.sender_id=>^Staff Portal$',NULL,TRUE),
('file_import_to_crop_harvesting_intake','FILE_IMPORT_TO_CROP_HARVESTING_INTAKE','$.headers.sender_id=>^Staff Portal$',NULL,TRUE),
('file_import_to_crop_planning_intake','FILE_IMPORT_TO_CROP_PLANNING_INTAKE','$.headers.sender_id=>^Staff Portal$',NULL,TRUE),
('file_import_to_crop_sowing_intake','FILE_IMPORT_TO_CROP_SOWING_INTAKE','$.headers.sender_id=>^Staff Portal$',NULL,TRUE),
('ifarm_to_crop_intake','IFARM_TO_CROP_INTAKE','$.body.message.payload.schema=>^ifarm[.]datashare[.]farm-management[.]v1$','crop_farmer_changed_v1_response_document',TRUE),
('odk_to_crop_intake','ODK_TO_CROP_INTAKE','$.body.header.sender_id=>^Crop_sown_partner_internal$','1f0953d4-f0fb-4336-a126-4d0519a74ffc',TRUE),
('928b3db6-2d0a-5bda-b123-d527c77e05f8','FARMER_REGISTRY_FARMER_PROFILE_CHANGED_V1','$.body.message.payload.event_type=>^farmer-registry[.]farmer-profile[.]changed[.]v1$','crop_farmer_changed_v1_response_document',TRUE)
ON CONFLICT ("data_model_id") DO UPDATE SET "data_model_mnemonic" = EXCLUDED."data_model_mnemonic", "pattern_for_data_model" = EXCLUDED."pattern_for_data_model", "response_template_document_id" = EXCLUDED."response_template_document_id", "is_active" = EXCLUDED."is_active";
