# Production rollback

Production is release `cropsown-registry` in namespace `crop` on ATI's oan-cluster, deployed by the operator actions
on `main` ([deployment](deployment.md#production)). This page is what to do before `prod-deploy`, and when a release
has to go back.

## What a Helm rollback does and does not undo

| Changed by an upgrade | Undone by `--atomic` or `helm rollback` |
| --- | --- |
| Kubernetes objects, images, values | Yes |
| Tables and columns added at staff API startup (`create_migrate`, `add_missing_mapped_columns`) | No. Additive; older images ignore them. |
| Column type changes at startup (`native_schema_compat.sql`, e.g. `disease_type` text → jsonb) | **No.** Older images may fail on the new type. |
| Seed and data changes of the db-seed hook (`meta_data/`, `awe_meta_data/`, e.g. code recodes) | **No.** Rows are rewritten in place. |
| Keycloak clients and IAM registration (hooks) | No |

So when an upgrade's startup or hooks changed the database, going back needs the database backup as well.

## Before `prod-deploy`

1. Record the revision to return to: `helm -n crop history cropsown-registry --max 3`. Use the last revision with
   status `deployed`. A `failed` revision cannot be a rollback target.
2. Back up the crop registry database and its id-generator database (`pg_dump -Fc` on the registry database host),
   with a checksum, copied off the host. Note the reference.
3. Review the migrations between the running chart's source commit and the pinned one (`sourceCommit` in
   `ci/deploy/oan-chart-prod.json`; the running one is `oan.org/source-commit` of its chart): `git log` and
   `git diff --stat` of `cropsown-extension/src/openg2p_registry_cropsown_extension/{app.py,native_schema_compat.sql,meta_data,awe_meta_data}`.
   Mark each change as additive or one-way.
4. Run `prod-dry-run`, then `prod-deploy` with `PROD_BACKUP_REF` set to the reference from step 2.

## Going back

| Situation | What to do |
| --- | --- |
| `prod-deploy` failed | `--atomic` already restored the previous revision. Check `helm -n crop history cropsown-registry` and the pods. If the new staff API had started, check the one-way changes from step 3; if any ran, continue as in the last row. |
| Deployed, bad, no one-way change | Pin the previous version again in `oan-chart-prod.json` (add the running one to `upgradeFrom`) through a pull request to `main`, then `prod-dry-run` and `prod-deploy`. In an emergency the `admin` operator may run `helm -n crop rollback cropsown-registry <revision> --wait --timeout 15m` first, then revert the pin in git the same day. |
| Deployed, bad, a one-way change ran | Close intake. Restore the backup from step 2, then `helm -n crop rollback cropsown-registry <revision> --wait --timeout 15m`, then revert the pin in git. |

Do not use the "Return to this version" commands of oan-helm `releases/history/staging/`: they apply the staging
values and `--reset-values`, which would replace ATI's settings.

## After any rollback

- The running image digests equal those of the previous chart (`kubectl -n crop get pods -o jsonpath=...imageID`).
- The sanity hook passed (`kubectl -n crop logs job/cropsown-registry-sanity`), and a staff user can sign in at
  `https://crop-registry-oan.ati.gov.et`.
- Record the rollback, the backup reference and the revisions in the release ticket.
