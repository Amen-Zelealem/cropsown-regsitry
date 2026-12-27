-- g2p_registry_documents: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."g2p_registry_documents" ("document_id","document_store_id","bucket","source_filename","created_by","created_at") VALUES
('1f0953d4-f0fb-4336-a126-4d0519a74ffc','dci_commons_response.json.j2','templates','dci_commons_response.json.j2','seeder',now()),
('3b7c1d20-5c0e-4c1b-9f2e-8a1c6d5e4f30','dci_to_openg2p_cropsown.json.j2','templates','dci_to_openg2p_cropsown.json.j2','seeder',now()),
('4c8d2e31-6d1f-4d2c-a03f-9b2d7e6f5041','openg2p_cropsown_to_dci.json.j2','templates','openg2p_cropsown_to_dci.json.j2','seeder',now()),
('crop_farmer_changed_v1_response_document','crop_farmer_changed_v1_response.j2','templates','crop_farmer_changed_v1_response.j2','seeder',now()),
('crop_farmer_search_response_intake_document','crop_farmer_search_response_intake.j2','templates','crop_farmer_search_response_intake.j2','seeder',now()),
('file_import_to_crop_cultivation_intake_document','crop_file_import_cultivation_intake.j2','templates','crop_file_import_cultivation_intake.j2','seeder',now()),
('file_import_to_crop_harvesting_intake_document','crop_file_import_harvesting_intake.j2','templates','crop_file_import_harvesting_intake.j2','seeder',now()),
('file_import_to_crop_planning_intake_document','crop_file_import_planning_intake.j2','templates','crop_file_import_planning_intake.j2','seeder',now()),
('file_import_to_crop_sowing_intake_document','crop_file_import_sowing_intake.j2','templates','crop_file_import_sowing_intake.j2','seeder',now()),
('ifarm_to_crop_intake_document','ifarm_to_crop_intake.j2','templates','ifarm_to_crop_intake.j2','seeder',now()),
('odk_to_crop_intake_document','odk_to_crop_intake.j2','templates','odk_to_crop_intake.j2','seeder',now())
ON CONFLICT ("document_id") DO UPDATE SET "document_store_id" = EXCLUDED."document_store_id", "bucket" = EXCLUDED."bucket", "source_filename" = EXCLUDED."source_filename", "created_by" = EXCLUDED."created_by";
