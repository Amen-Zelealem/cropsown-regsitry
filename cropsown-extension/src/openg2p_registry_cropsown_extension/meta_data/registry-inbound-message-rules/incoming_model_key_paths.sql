-- incoming_model_key_paths: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."incoming_model_key_paths" ("key_path_id","data_model_id","key_path_for_message_id","key_path_for_sender","key_path_for_signature","key_path_for_signature_payload","is_list","key_path_for_list_elements") VALUES
('2d3155e7-3d92-5ec5-9ffb-795140c3f499','ff2f9803-5f2a-51e2-ab70-225cb58c01e6','$.body.message.payload.event_id','$.body.header.sender_id','$.body.header.signature','$.body.message.payload',FALSE,''),
('32184c82-a591-5a10-bf97-b1cf7efb089d','609e3d74-6701-5051-915e-c4a9b3c65b5b','$.body.header.message_id','$.body.header.sender_id','$.body.signature','$.body[''header'',''message'']',FALSE,''),
('4a5d9a8e-ffef-466a-9d00-d8bd39b0337c','c331ba96-ac35-4014-9d13-4ef327f6b79b','$.body.header.message_id','$.body.header.sender_id','$.body.signature','$.body[''header'',''message'']',FALSE,''),
('file_import_to_crop_cultivation_intake_key_path','file_import_to_crop_cultivation_intake','$.headers.message_id','$.headers.sender_id','$.headers.signature','$.body',FALSE,''),
('file_import_to_crop_harvesting_intake_key_path','file_import_to_crop_harvesting_intake','$.headers.message_id','$.headers.sender_id','$.headers.signature','$.body',FALSE,''),
('file_import_to_crop_planning_intake_key_path','file_import_to_crop_planning_intake','$.headers.message_id','$.headers.sender_id','$.headers.signature','$.body',FALSE,''),
('file_import_to_crop_sowing_intake_key_path','file_import_to_crop_sowing_intake','$.headers.message_id','$.headers.sender_id','$.headers.signature','$.body',FALSE,''),
('ifarm_to_crop_intake_key_path','ifarm_to_crop_intake','$.body.header.message_id','$.body.header.sender_id','$.body.header.signature','$.body.message.payload',FALSE,''),
('odk_to_crop_intake_key_path','odk_to_crop_intake','$.body.header.message_id','$.body.header.sender_id','$.body.header.signature','$.body.message.payload',FALSE,''),
('59d7e844-8958-5482-8834-11937b88a650','928b3db6-2d0a-5bda-b123-d527c77e05f8','$.body.message.payload.event_id','$.body.header.sender_id','$.body.header.signature','$.body.message.payload',FALSE,'')
ON CONFLICT ("key_path_id") DO UPDATE SET "data_model_id" = EXCLUDED."data_model_id", "key_path_for_message_id" = EXCLUDED."key_path_for_message_id", "key_path_for_sender" = EXCLUDED."key_path_for_sender", "key_path_for_signature" = EXCLUDED."key_path_for_signature", "key_path_for_signature_payload" = EXCLUDED."key_path_for_signature_payload", "is_list" = EXCLUDED."is_list", "key_path_for_list_elements" = EXCLUDED."key_path_for_list_elements";
