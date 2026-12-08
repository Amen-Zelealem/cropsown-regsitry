-- The Farmer register is the master register of Crop Sown.
--
-- Each Crop Sown record belongs to one farmer (farmer_uuid). Setting the master
-- tells the platform about that link: Configuration -> Registers shows Master
-- Register "Farmer", and a Crop Sown record loads its Farmer record with it
-- (search, DCI answers, exports). The platform follows link_internal_record_id,
-- which a Crop Sown record gets from farmer_uuid when its Farmer reference is
-- approved (farmer_reference/projection.py); the second statement fills it for
-- records approved earlier.
--
-- g2p_register_definitions.sql seeds the same value, but its insert skips rows
-- that already exist, so databases seeded before this change need this update.
-- Both statements are idempotent: fixed ids, and a second run changes nothing.

UPDATE "public"."g2p_register_definitions"
   SET "master_register_id" = 'fa120001-0000-4000-8000-000000000001'
 WHERE "register_id" = '6b06a95a-9a6c-5a33-a33d-c1625716c59c'
   AND "register_mnemonic" = 'CropSown'
   AND "master_register_id" IS DISTINCT FROM 'fa120001-0000-4000-8000-000000000001'
   AND EXISTS (SELECT 1 FROM "public"."g2p_register_definitions"
                WHERE "register_id" = 'fa120001-0000-4000-8000-000000000001'
                  AND "register_mnemonic" = 'Farmer');

DO $link$
BEGIN
  IF to_regclass('public.g2p_register_crop_sowns') IS NOT NULL
     AND to_regclass('public.g2p_register_farmers') IS NOT NULL THEN
    UPDATE "public"."g2p_register_crop_sowns" c
       SET link_internal_record_id = c.farmer_uuid
      FROM "public"."g2p_register_farmers" f
     WHERE f.internal_record_id = c.farmer_uuid
       AND c.link_internal_record_id IS DISTINCT FROM c.farmer_uuid;
  END IF;
END
$link$;
