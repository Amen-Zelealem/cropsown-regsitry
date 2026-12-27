-- incoming_model_register_semantic_patterns: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."incoming_model_register_semantic_patterns" ("register_semantic_pattern_id","data_model_id","register_id","pattern_for_register","key_path_for_record_identifier") VALUES
('462f1806-e86c-59f3-affc-ef3d1b809fac','609e3d74-6701-5051-915e-c4a9b3c65b5b','fa120001-0000-4000-8000-000000000001','$.body.header.action=>^on-search$','$.body.message.search_response[0].data.reg_records[0].farmer_reference.farmer_id'),
('495e04c3-6a8f-52a9-9d9f-e888cbf4faf4','ff2f9803-5f2a-51e2-ab70-225cb58c01e6','fa120001-0000-4000-8000-000000000001','$.body.message.payload.event_type=>^farmer-registry[.]farmer-profile[.]v1$','$.body.message.payload.farmer_reference.farmer_id'),
('a6729883-f732-5605-8800-326b5854a698','928b3db6-2d0a-5bda-b123-d527c77e05f8','fa120001-0000-4000-8000-000000000001','$.body.message.payload.event_type=>^farmer-registry[.]farmer-profile[.]changed[.]v1$','$.body.message.payload.farmer_id')
ON CONFLICT ("register_semantic_pattern_id") DO UPDATE SET "data_model_id" = EXCLUDED."data_model_id", "register_id" = EXCLUDED."register_id", "pattern_for_register" = EXCLUDED."pattern_for_register", "key_path_for_record_identifier" = EXCLUDED."key_path_for_record_identifier";
