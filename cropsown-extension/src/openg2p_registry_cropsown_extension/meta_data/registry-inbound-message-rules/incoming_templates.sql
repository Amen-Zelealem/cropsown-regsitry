-- incoming_templates: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."incoming_templates" ("template_id","register_id","data_model_id","template_document_id","jsonld_expansion_required","created_at") VALUES
('IN-TMPL-1','6b06a95a-9a6c-5a33-a33d-c1625716c59c','c331ba96-ac35-4014-9d13-4ef327f6b79b','3b7c1d20-5c0e-4c1b-9f2e-8a1c6d5e4f30',FALSE,now()),
('file_import_to_crop_cultivation_intake_template','6b06a95a-9a6c-5a33-a33d-c1625716c59c','file_import_to_crop_cultivation_intake','file_import_to_crop_cultivation_intake_document',FALSE,now()),
('file_import_to_crop_harvesting_intake_template','6b06a95a-9a6c-5a33-a33d-c1625716c59c','file_import_to_crop_harvesting_intake','file_import_to_crop_harvesting_intake_document',FALSE,now()),
('file_import_to_crop_planning_intake_template','6b06a95a-9a6c-5a33-a33d-c1625716c59c','file_import_to_crop_planning_intake','file_import_to_crop_planning_intake_document',FALSE,now()),
('file_import_to_crop_sowing_intake_template','6b06a95a-9a6c-5a33-a33d-c1625716c59c','file_import_to_crop_sowing_intake','file_import_to_crop_sowing_intake_document',FALSE,now()),
('ifarm_to_crop_intake_template','6b06a95a-9a6c-5a33-a33d-c1625716c59c','ifarm_to_crop_intake','ifarm_to_crop_intake_document',FALSE,now()),
('odk_to_crop_intake_template','6b06a95a-9a6c-5a33-a33d-c1625716c59c','odk_to_crop_intake','odk_to_crop_intake_document',FALSE,now()),
('1c0ac4d4-d900-5ffb-99ff-4d8c9e6cd2fd','fa120001-0000-4000-8000-000000000001','609e3d74-6701-5051-915e-c4a9b3c65b5b','crop_farmer_search_response_intake_document',FALSE,now()),
('705e21fb-9cc1-5f2c-8641-6e7d80478dc5','fa120001-0000-4000-8000-000000000001','ff2f9803-5f2a-51e2-ab70-225cb58c01e6','crop_farmer_search_response_intake_document',FALSE,now()),
('deda702b-369e-5a15-b4f2-fc78ba764009','fa120001-0000-4000-8000-000000000001','928b3db6-2d0a-5bda-b123-d527c77e05f8','crop_farmer_search_response_intake_document',FALSE,now())
ON CONFLICT ("template_id") DO UPDATE SET "register_id" = EXCLUDED."register_id", "data_model_id" = EXCLUDED."data_model_id", "template_document_id" = EXCLUDED."template_document_id", "jsonld_expansion_required" = EXCLUDED."jsonld_expansion_required";
