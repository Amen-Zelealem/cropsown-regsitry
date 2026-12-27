-- g2p_register_ui_tab_sections: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."g2p_register_ui_tab_sections" ("tab_section_id","register_id","tab_id","section_id","section_order") VALUES
('01c06663-4a5f-5ac4-bc47-b77d8a3d57d9','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_cropsown_tab','cropsown_record_header',5),
('866dd164-be7f-5e67-85ce-f59e6d61d8c4','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_cropsown_tab','cropsown_cropsown_record_section_01',10),
('91229230-9885-4111-93df-12df479872e3','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_cropsown_tab','cropsown_cropsown_location_section_03',30),
('11050292-9286-5495-89fa-fc7203127780','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_cultivation_tab','cropsown_cultivation_details_section_01',10),
('d9971b0e-dd36-4992-b5d3-f7b7f15cd52f','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_cultivation_tab','cropsown_cultivation_cluster_details_section_01',20),
('1fc08d1a-7ea1-5865-b2aa-0a121aff3b33','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_harvest_tab','cropsown_harvest_details_section_01',10),
('84c152b9-57d9-5a3e-9ec4-9425d6d4ebe1','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_planning_tab','cropsown_planning_details_section_01',10),
('ecfd4b34-8cb2-5bca-bf08-e791ce245f88','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_planning_tab','cropsown_cluster_details_section_01',20),
('ff943e7b-1977-545e-97f7-62414d634409','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_production_tab','cropsown_production_details_section_01',10),
('ca069622-4355-5fe7-8505-719275b6252a','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_sowing_tab','cropsown_sowing_details_section_01',10),
('83b9828d-f311-5c48-942e-7f12f389c70f','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_sowing_tab','cropsown_infestation_details_section_01',20),
('e71ad874-86b6-5089-b44d-abe64c56a6a6','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_enumeration_tab','cropsown_planning_enumeration_section_01',10),
('827e2a74-66c0-5937-aa0d-dbbad7a19bd3','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_enumeration_tab','cropsown_cluster_enumeration_section_01',20),
('7651fa6b-a6c2-5259-ba56-5fc079ff8bf1','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_enumeration_tab','cropsown_cultivation_enumeration_section_01',30),
('27fb300a-24dc-599c-8678-afaa8a00a6e3','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_enumeration_tab','cropsown_cultivation_cluster_enumeration_section_01',40),
('b34b1358-dba0-526f-8450-36b2ddd57825','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_enumeration_tab','cropsown_sowing_enumeration_section_01',50),
('b7a8b591-7822-5a29-9135-d49b5a08a5e5','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_enumeration_tab','cropsown_infestation_enumeration_section_01',55),
('58342f1e-8b6a-5131-a5d0-2c680423dd37','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_enumeration_tab','cropsown_harvest_enumeration_section_01',60),
('2ad4eefa-2e60-5c23-8944-278a38ac9a0b','fa120001-0000-4000-8000-000000000001','cropsown_farmer_tab','cropsown_farmer_record_header',5),
('fa120003-0000-4000-8000-000000000003','fa120001-0000-4000-8000-000000000001','cropsown_farmer_tab','cropsown_farmer_identity_section_01',10),
('324d838e-04c2-5dd5-835b-836419857c25','fa120001-0000-4000-8000-000000000001','cropsown_farmer_tab','cropsown_farmer_personal_section_01',12),
('b63fb643-ea23-5fc2-8b65-a5d20de1100b','fa120001-0000-4000-8000-000000000001','cropsown_farmer_tab','cropsown_farmer_socio_economic_section_01',14),
('b5ed7210-c748-57a1-b91c-5ad48e1de904','fa120001-0000-4000-8000-000000000001','cropsown_farmer_tab','cropsown_farmer_contact_section_01',16),
('984897ff-cc36-5c77-9694-e60fee385532','fa120001-0000-4000-8000-000000000001','cropsown_farmer_tab','cropsown_farmer_location_section_02',20),
('aca2bf5c-9d8e-555f-9442-985c0b824cbf','fa120001-0000-4000-8000-000000000001','cropsown_farmer_crop_records_tab','cropsown_farmer_crop_records_section_01',10)
ON CONFLICT ("tab_section_id") DO UPDATE SET "register_id" = EXCLUDED."register_id", "tab_id" = EXCLUDED."tab_id", "section_id" = EXCLUDED."section_id", "section_order" = EXCLUDED."section_order";
