-- g2p_register_ui_tabs: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
ALTER TABLE IF EXISTS "public"."g2p_register_ui_tabs"
    ADD COLUMN IF NOT EXISTS "used_for_new_intake_form" boolean NOT NULL DEFAULT true,
    ADD COLUMN IF NOT EXISTS "no_of_verifications_required" integer NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS "intake_form_name" varchar,
    ADD COLUMN IF NOT EXISTS "intake_form_description" varchar,
    ADD COLUMN IF NOT EXISTS "intake_form_auto_approve" boolean NOT NULL DEFAULT false;
ALTER TABLE public.g2p_register_ui_tabs
  ALTER COLUMN used_for_new_intake_form SET DEFAULT true,
  ALTER COLUMN no_of_verifications_required SET DEFAULT 0,
  ALTER COLUMN intake_form_auto_approve SET DEFAULT false;
INSERT INTO "public"."g2p_register_ui_tabs" ("tab_id","register_id","tab_label","tab_order","is_active","used_for_new_intake_form","no_of_verifications_required","intake_form_auto_approve") VALUES
('cropsown_cropsown_tab','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_record_tab',0,TRUE,TRUE,0,FALSE),
('cropsown_cultivation_tab','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_cultivation_tab',20,TRUE,TRUE,0,FALSE),
('cropsown_harvest_tab','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_harvest_tab',40,TRUE,TRUE,0,FALSE),
('cropsown_planning_tab','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_planning_tab',10,TRUE,TRUE,0,FALSE),
('cropsown_production_tab','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_production_tab',50,TRUE,TRUE,0,FALSE),
('cropsown_sowing_tab','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_sowing_tab',30,TRUE,TRUE,0,FALSE),
('cropsown_enumeration_tab','6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_enumeration_tab',60,TRUE,FALSE,0,FALSE),
('cropsown_farmer_tab','fa120001-0000-4000-8000-000000000001','cropsown_farmer_tab',10,TRUE,TRUE,0,FALSE),
('cropsown_farmer_crop_records_tab','fa120001-0000-4000-8000-000000000001','cropsown_farmer_crop_records_tab',20,TRUE,FALSE,0,FALSE)
ON CONFLICT ("tab_id") DO UPDATE SET "register_id" = EXCLUDED."register_id", "tab_label" = EXCLUDED."tab_label", "tab_order" = EXCLUDED."tab_order", "is_active" = EXCLUDED."is_active", "used_for_new_intake_form" = EXCLUDED."used_for_new_intake_form", "no_of_verifications_required" = EXCLUDED."no_of_verifications_required", "intake_form_auto_approve" = EXCLUDED."intake_form_auto_approve";
