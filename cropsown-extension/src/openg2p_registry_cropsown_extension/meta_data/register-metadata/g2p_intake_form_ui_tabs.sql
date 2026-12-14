-- g2p_intake_form_ui_tabs: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."g2p_intake_form_ui_tabs" ("tab_id","form_id","tab_label","tab_order") VALUES
('56ce9d3d-eb8d-44b5-b175-ff9189ac1c3a','4a7c2c98-0ffb-41d8-8fea-f22349823675','cropsown_sowing_intake_tab',10),
('01d306ec-d50e-4d73-9bc4-7199b6654eb4','52150a37-153d-496d-9cd9-2a3815d6e13b','cropsown_harvesting_intake_tab',10),
('8bd9fe3b-bb8c-4d5d-9f57-f7b5542050b8','5bf0068c-ce19-46f8-874c-7147997f793b','cropsown_planning_intake_tab',10),
('29ec34f5-24f7-4007-b8f0-32acc1bc1952','6be15ab9-0f1b-4c38-995f-395d52a1b17a','cropsown_cultivation_intake_tab',10),
('farmer_registry_search_response_tab','farmer_registry_search_response_form','Farmer',10)
ON CONFLICT ("tab_id") DO UPDATE SET "form_id" = EXCLUDED."form_id", "tab_label" = EXCLUDED."tab_label", "tab_order" = EXCLUDED."tab_order";
