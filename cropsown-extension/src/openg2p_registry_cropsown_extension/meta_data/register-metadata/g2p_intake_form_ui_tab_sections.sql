-- g2p_intake_form_ui_tab_sections: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."g2p_intake_form_ui_tab_sections" ("tab_section_id","tab_id","section_id","section_order") VALUES
('01d306ec-d50e-4d73-9bc4-7199b6654eb4__crop_farmer_lookup','01d306ec-d50e-4d73-9bc4-7199b6654eb4','crop_farmer_lookup',1),
('26a6923f-6ec2-7eb0-3586-f1e69e3c3006','01d306ec-d50e-4d73-9bc4-7199b6654eb4','cropsown_common_intake_season_section_01',2),
('0b498f51-5484-415c-9880-99275f59b2bf','01d306ec-d50e-4d73-9bc4-7199b6654eb4','cropsown_harvest_details_section_01',3),
('29ec34f5-24f7-4007-b8f0-32acc1bc1952__crop_farmer_lookup','29ec34f5-24f7-4007-b8f0-32acc1bc1952','crop_farmer_lookup',1),
('10ad58b8-9854-2ec0-0b67-a41f41c031d7','29ec34f5-24f7-4007-b8f0-32acc1bc1952','cropsown_common_intake_season_section_01',2),
('e2edd22e-8524-4f21-b66d-2a9d6bfde692','29ec34f5-24f7-4007-b8f0-32acc1bc1952','cropsown_cultivation_details_section_01',3),
('d6358182-3adf-432d-b9b6-348adfd40b83','29ec34f5-24f7-4007-b8f0-32acc1bc1952','cropsown_cultivation_cluster_details_section_01',4),
('56ce9d3d-eb8d-44b5-b175-ff9189ac1c3a__crop_farmer_lookup','56ce9d3d-eb8d-44b5-b175-ff9189ac1c3a','crop_farmer_lookup',1),
('2a759d6d-a9d5-61bd-bec7-84cf7cad848c','56ce9d3d-eb8d-44b5-b175-ff9189ac1c3a','cropsown_common_intake_season_section_01',2),
('a46fe041-df47-40c6-b799-85797f1b22be','56ce9d3d-eb8d-44b5-b175-ff9189ac1c3a','cropsown_sowing_details_section_01',3),
('fda09d66-1658-442e-a71a-c465217b1eb9','56ce9d3d-eb8d-44b5-b175-ff9189ac1c3a','cropsown_infestation_details_section_01',4),
('8bd9fe3b-bb8c-4d5d-9f57-f7b5542050b8__crop_farmer_lookup','8bd9fe3b-bb8c-4d5d-9f57-f7b5542050b8','crop_farmer_lookup',1),
('dc71368b-ef86-1a8d-861a-40e8d00843e6','8bd9fe3b-bb8c-4d5d-9f57-f7b5542050b8','cropsown_intake_season_section_01',2),
('29b7c313-8c83-48e5-831c-2128265a6f1a','8bd9fe3b-bb8c-4d5d-9f57-f7b5542050b8','cropsown_cropsown_location_section_03',3),
('c3ec085a-57b3-4598-b60f-1aa5364108c6','8bd9fe3b-bb8c-4d5d-9f57-f7b5542050b8','cropsown_planning_details_section_01',4),
('6798d81c-5319-4137-892e-b00d7e1e6f38','8bd9fe3b-bb8c-4d5d-9f57-f7b5542050b8','cropsown_cluster_details_section_01',5),
('farmer_registry_search_response_tab_identity','farmer_registry_search_response_tab','cropsown_farmer_identity_section_01',10),
('farmer_registry_search_response_tab_status','farmer_registry_search_response_tab','cropsown_farmer_intake_status_section',15),
('farmer_registry_search_response_tab_personal','farmer_registry_search_response_tab','cropsown_farmer_personal_section_01',20),
('farmer_registry_search_response_tab_socio_economic','farmer_registry_search_response_tab','cropsown_farmer_socio_economic_section_01',30),
('farmer_registry_search_response_tab_contact','farmer_registry_search_response_tab','cropsown_farmer_contact_section_01',40),
('farmer_registry_search_response_tab_location','farmer_registry_search_response_tab','cropsown_farmer_location_section_02',50)
ON CONFLICT ("tab_section_id") DO UPDATE SET "tab_id" = EXCLUDED."tab_id", "section_id" = EXCLUDED."section_id", "section_order" = EXCLUDED."section_order";
