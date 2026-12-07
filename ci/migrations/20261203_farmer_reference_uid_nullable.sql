-- Explicit existing-database migration: run only on a restored copy first.
-- A Farmer reference may have no Fayda ID (Farmer-ID-only lookup), so uid becomes
-- nullable. No row is rewritten; the (source_system, uid) unique constraint stays
-- (PostgreSQL treats NULLs as distinct). The extension also applies this on start
-- (native_schema_compat.sql).
BEGIN;
ALTER TABLE IF EXISTS g2p_farmer_references ALTER COLUMN uid DROP NOT NULL;
COMMIT;
