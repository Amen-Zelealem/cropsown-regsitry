-- g2p_intake_form_definitions: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."g2p_intake_form_definitions" ("form_id","register_id","form_mnemonic","form_description","number_of_verifications","used_only_in_ingestion_pipeline") VALUES
('4a7c2c98-0ffb-41d8-8fea-f22349823675','6b06a95a-9a6c-5a33-a33d-c1625716c59c','Crop 3 sowing intake','Sowing intake form',0,FALSE),
('52150a37-153d-496d-9cd9-2a3815d6e13b','6b06a95a-9a6c-5a33-a33d-c1625716c59c','Crop 4 harvesting intake','Harvesting intake form',0,FALSE),
('5bf0068c-ce19-46f8-874c-7147997f793b','6b06a95a-9a6c-5a33-a33d-c1625716c59c','Crop 1 planning intake','Planning intake form',0,FALSE),
('6be15ab9-0f1b-4c38-995f-395d52a1b17a','6b06a95a-9a6c-5a33-a33d-c1625716c59c','Crop 2 cultivation intake','Cultivation intake form',0,FALSE),
('farmer_registry_search_response_form','fa120001-0000-4000-8000-000000000001','Farmer from Farmer Registry','A Farmer the Farmer Registry answered a search for, added here for approval',1,TRUE)
ON CONFLICT ("form_id") DO UPDATE SET "register_id" = EXCLUDED."register_id", "form_mnemonic" = EXCLUDED."form_mnemonic", "form_description" = EXCLUDED."form_description", "number_of_verifications" = EXCLUDED."number_of_verifications", "used_only_in_ingestion_pipeline" = EXCLUDED."used_only_in_ingestion_pipeline";
