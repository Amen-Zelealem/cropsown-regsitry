-- Staff roles approve, as the OpenG2P registry roles describe: the validator of a
-- record verifies it (stage 1) and the Data Supervisor approves the verified
-- record (stage 2). A Keycloak client role grants nothing in the approval
-- workflow engine by itself: AWE assigns a stage's tasks only to the users its
-- approver rules resolve. These `role` rules make AWE assign each stage to the
-- users who hold the role on this registry's staff portal client, looked up when
-- the stage starts (the engine's awe-admin-resolver service account reads them).
--
--   change requests (record and Farmer reference): Data Validator, then Data Supervisor
--   intake submissions:                           Intake Validator, then Data Supervisor
--
-- The named officer and admin rules stay; a stage still completes on one decision
-- (any-n, 1). Insert-only: stages, policies and other rules are not changed, and
-- tasks already open keep the approvers they were given when their stage started.
INSERT INTO public.approver_rule (id,stage_id,rule_type,rule_value,kind,required,created_at,updated_at)
SELECT v.id,s.id,'role',v.rule_value::json,'approver',FALSE,NOW(),NOW()
FROM (VALUES
('2d3ceea5-a6a8-5f06-994f-4365527defd7','registry.change_request.cropsown.default',1,'{"role": "Data Validator", "client": "cropsown-registry-staff-portal"}'),
('6cf2e222-893b-58d3-a9f1-28f910370d24','registry.change_request.cropsown.default',2,'{"role": "Data Supervisor", "client": "cropsown-registry-staff-portal"}'),
('10a32496-2f4f-52de-b728-7025eb563178','registry.change_request.cropsown-farmer.default',1,'{"role": "Data Validator", "client": "cropsown-registry-staff-portal"}'),
('f625a274-54e8-58f4-aa23-58badce6628c','registry.change_request.cropsown-farmer.default',2,'{"role": "Data Supervisor", "client": "cropsown-registry-staff-portal"}'),
('2721afba-a5a5-5087-b02e-f8ad5e37baac','registry.intake_form.cropsown.default',1,'{"role": "Intake Validator", "client": "cropsown-registry-staff-portal"}'),
('740fd4cc-5d4a-5727-bcaa-8a19448028a4','registry.intake_form.cropsown.default',2,'{"role": "Data Supervisor", "client": "cropsown-registry-staff-portal"}'),
('ae3f0bb8-9206-53f5-8bb3-44a169a2c250','registry.change_request.cropsown-farmer.verified-update-skips-review',1,'{"role": "Data Validator", "client": "cropsown-registry-staff-portal"}'),
('e47d47a5-2c73-538b-b058-1465b697e70a','registry.change_request.cropsown-farmer.verified-update-skips-review',2,'{"role": "Data Supervisor", "client": "cropsown-registry-staff-portal"}')) AS v(id,policy_key,stage_order,rule_value)
JOIN public.approval_policy p ON p.policy_key=v.policy_key AND p.version=1
JOIN public.approval_stage s ON s.policy_id=p.id AND s.stage_order=v.stage_order
WHERE NOT EXISTS (SELECT 1 FROM public.approver_rule r WHERE r.stage_id=s.id AND r.rule_type='role' AND r.rule_value::text=v.rule_value)
ON CONFLICT (id) DO NOTHING;
