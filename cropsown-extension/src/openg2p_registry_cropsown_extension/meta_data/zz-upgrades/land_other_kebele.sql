-- Upgrade: Kebele (other) on the planning, cultivation, sowing and harvest rows.
--
-- The staff API adds the column on start-up (add_missing_columns in app.py); this
-- repeats it for a database whose API has not migrated yet. Nullable, no default,
-- so existing rows stay valid. IF EXISTS: a table the API has not created yet is
-- created whole, with the column, by its first migration.
--
-- Rules for the files in this directory, as in OpenG2P's farmer registry: they
-- sort after every other meta_data directory, so they run after the definitions
-- are seeded, and each is idempotent (on a new database, or on a second run,
-- every statement changes nothing).

ALTER TABLE IF EXISTS "public"."g2p_register_plannings" ADD COLUMN IF NOT EXISTS other_kebele VARCHAR;
ALTER TABLE IF EXISTS "public"."g2p_register_history_plannings" ADD COLUMN IF NOT EXISTS other_kebele VARCHAR;
ALTER TABLE IF EXISTS "public"."g2p_intake_form_plannings" ADD COLUMN IF NOT EXISTS other_kebele VARCHAR;
ALTER TABLE IF EXISTS "public"."g2p_register_cultivations" ADD COLUMN IF NOT EXISTS other_kebele VARCHAR;
ALTER TABLE IF EXISTS "public"."g2p_register_history_cultivations" ADD COLUMN IF NOT EXISTS other_kebele VARCHAR;
ALTER TABLE IF EXISTS "public"."g2p_intake_form_cultivations" ADD COLUMN IF NOT EXISTS other_kebele VARCHAR;
ALTER TABLE IF EXISTS "public"."g2p_register_sowings" ADD COLUMN IF NOT EXISTS other_kebele VARCHAR;
ALTER TABLE IF EXISTS "public"."g2p_register_history_sowings" ADD COLUMN IF NOT EXISTS other_kebele VARCHAR;
ALTER TABLE IF EXISTS "public"."g2p_intake_form_sowings" ADD COLUMN IF NOT EXISTS other_kebele VARCHAR;
ALTER TABLE IF EXISTS "public"."g2p_register_harvests" ADD COLUMN IF NOT EXISTS other_kebele VARCHAR;
ALTER TABLE IF EXISTS "public"."g2p_register_history_harvests" ADD COLUMN IF NOT EXISTS other_kebele VARCHAR;
ALTER TABLE IF EXISTS "public"."g2p_intake_form_harvests" ADD COLUMN IF NOT EXISTS other_kebele VARCHAR;
