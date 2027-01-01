# Deployment

How the Crop Sown Registry reaches each environment, and where the detailed procedures are. Each change goes through
Jenkins. Never run `helm` or `psql` against an environment by hand.

## What is deployed

| Release | Namespace | What it is |
| --- | --- | --- |
| `cropsown-registry` | `crop` | The chart `helm/openg2p-cropsown-registry`, which wraps the OpenG2P `openg2p-registry` chart at the platform version in its `appVersion`. It runs the six platform images built here: staff-api, staff-ui, partner-api, celery (worker and beat), db-seed and sanity-tests. |
| `cropsown-connector` | `crop` | The connector API and UI images, with the chart in [`ci/deploy/connector-chart`](../ci/deploy/connector-chart). See [chart delivery](../ci/deploy/README.md#cropsown-connector-release-new-dev). |
| dashboard API and UI | `crop` | See [dashboard delivery](dashboard-delivery.md). |

Image names follow [`ci/image_names.py`](../ci/image_names.py). Farmer, Livestock and the shared Commons services
(Keycloak, AWE, ODK Central, MinIO, PostgreSQL) are separate releases with their own delivery.

On install and on every upgrade, the post-install hooks replay the seed (`meta_data/`, `awe_meta_data/`) and run the
sanity smoke tests (`test/sanity`). The seed is written to be replayed: every INSERT has ON CONFLICT.

On a first install against an empty database, with both API autoscalers off, set `registry.staffApi.replicaCount` to `1`
and `registry.partnerApi.replicaCount` to `0` (or vice versa): both APIs run the startup migrations, and simultaneous
table creation can fail. Scale the second API up as soon as the first is ready, while the install is still running: the
`db-seed` hook waits for both APIs, so the install cannot finish with one at zero.

## Environments

| | Dev (New Dev) | Staging | Production |
| --- | --- | --- | --- |
| Source branch | `develop` | `staging` | `main` |
| Pipeline | [`ci/pipelines/dev.groovy`](../ci/pipelines/dev.groovy) | [`ci/pipelines/staging.groovy`](../ci/pipelines/staging.groovy) | operator actions `prod-dry-run`, `prod-deploy` → [`ci/pipelines/prod.groovy`](../ci/pipelines/prod.groovy) |
| Namespace, release | `crop`, `cropsown-registry` | `crop`, `cropsown-registry` | `crop`, `cropsown-registry` (ATI's oan-cluster) |
| Registry UI | `https://crop-registry.development.oanstaging.com` | `https://crop-registry.qa.oanstaging.com` | `https://crop-registry-oan.ati.gov.et` |
| Values | oan-helm `environments/dev/values/cropsown.yaml` | oan-helm `environments/staging/values/cropsown.yaml` | oan-helm `environments/ati/values/{domain,hosts/crop,crop}.yaml` at the pinned commit |
| Chart installed | the chart the build packaged; [`oan-chart.json`](../ci/deploy/oan-chart.json) for a deploy run by hand | the rc of the chart develop built from the same tree | the staging rc pinned in [`oan-chart-prod.json`](../ci/deploy/oan-chart-prod.json) |

### Dev

A develop build validates, builds and pushes the images, packages the chart with them
([`ci/deploy/package-chart.sh`](../ci/deploy/package-chart.sh)) and upgrades the release with that chart
([`ci/deploy-crop-dev.sh`](../ci/deploy-crop-dev.sh)). It then deploys the dashboard UI and publishes the chart to
oan-helm `repository/develop/`. The build has no parameters, so there is no separate deploy button.

Other actions run from the operator job ([`Jenkinsfile.operator`](../Jenkinsfile.operator)), on `develop` only. A
person starts it, and the Jenkins `admin` user approves each run:

| `OPERATOR_ACTION` | Effect |
| --- | --- |
| `publish-only` | Builds and publishes the images, and deploys nothing. |
| `fresh-install` | Archives both databases to the New Dev box, uninstalls, drops them and installs again on empty databases ([`ci/deploy/fresh-install-crop-dev.sh`](../ci/deploy/fresh-install-crop-dev.sh)). |
| `connector-plan`, `connector-upgrade` | The connector release only. See [chart delivery](../ci/deploy/README.md#cropsown-connector-release-new-dev). |

### Staging

A merge into `staging` from `develop` builds nothing. It promotes the chart develop built from the same tree: the same
image digests under an rc version, deployed with oan-helm `scripts/ci/deliver_staging.sh` and the staging values. If
develop never built the tree, the build fails, so staging only runs what New Dev ran first. The connector release and
the dashboard UI follow in the same build. `LOAD_SAMPLE_DATA` (off by default) loads the sample records.

### Promote button

In Actions, run **Promote branch** and pick `develop to staging` or `staging to main`. It moves the target branch to the
newest commit of the source branch, without a pull request or a merge commit. It never forces.

- It refuses when a check of that commit is missing, running or red, and names it.
- It refuses when the target branch has commits that the source branch lacks, and lists them. Merge the target branch
  back into the source branch first, with a merge commit.
- With nothing to promote it says so and ends green. A new version number alone is nothing to promote.
- After `develop to staging` it raises the patch number in [`init.yaml`](../init.yaml) with one commit on `develop` and
  starts the checks for that commit that a push to `develop` starts (`PUSH_CHECKS` in `promote.yml`; add a new workflow
  there), because the New Dev build waits for them. A number that already differs from the one on `staging` stays.
  `staging to main` changes no number.
- It ends red when `staging` moved but the number could not be raised, and says so. Run it again: when `staging` has the
  same number as `develop`, it only raises the number. If there is newer content on `develop` by then, it asks for
  another run once the checks of the new commit are green.
- The move starts no GitHub workflow that runs on a push. The checks of the commit are the ones it already has.
- When all checks are green, and right before the move, it sets the commit status `promotion` on that commit. A rule on
  `staging` and `main` can require this status from GitHub Actions, and forbid force pushes and deletion. It cannot
  require the checks themselves: GitHub does not accept a check that was started by hand or by the button.
- The button uses the token of the workflow run, so no branch rule on `develop` may require a pull request or checks
  before a push.

### Production

Production is ATI's oan-cluster. Nothing reaches it on a merge: the operator job on `main` runs it, a person starts
it and the Jenkins `admin` user approves each run.

| `OPERATOR_ACTION` (on `main`) | Effect |
| --- | --- |
| `prod-dry-run` | `helm upgrade --dry-run=server` of the pinned chart with ATI's values. Changes nothing. |
| `prod-deploy` | Upgrades the release to the pinned chart, `--atomic --wait --timeout 30m`. Needs `PROD_BACKUP_REF`, the reference of the database backup taken for this deploy ([prod rollback](prod-rollback.md)). |

[`ci/deploy/oan-chart-prod.json`](../ci/deploy/oan-chart-prod.json) pins:

- the chart: a **staging rc**, so production runs only what UAT ran, from oan-helm `repository/main/` (older release candidates `repository/staging/`) at a full
  commit, with its SHA-256, source commit and platform version;
- the values: ATI's `environments/ati` files at one oan-helm commit, each with its SHA-256, and `hosts-check.sh`
  from the same commit. A change in oan-helm reaches production only through a new pin;
- `upgradeFrom`: the versions production may be upgraded from. Staging rcs are numbered by the staging Jenkins build,
  and that counter restarted (`1.0.0-staging.60` was published before `1.0.0-staging.1`), so version order cannot
  tell an upgrade from a downgrade. A deploy runs only when production runs the pinned version or one listed here;
- the kubeconfig credential (`prod-crop-kubeconfig`) and ATI's API server.

[`ci/deploy/deploy-prod.sh`](../ci/deploy/deploy-prod.sh) checks, before Helm changes anything: the kubeconfig,
the archive and values checksums, the running release against the pin, the Secrets, Service and database router
that oan-helm `environments/ati/install/crop.sh` checks, and every web address with `hosts-check.sh`. The first
install on ATI stays with `crop.sh` in oan-helm. [`test/test_prod_pin.py`](../test/test_prod_pin.py) guards the pin.

To move production to a new rc: pin it (with the oan-helm commit whose ATI values match it), list the version
production runs in `upgradeFrom`, review the migrations between the two source commits, and run `prod-dry-run`.

## Gates before a deploy

- Every GitHub check of the commit is green ([`ci/deploy/require-green-checks.sh`](../ci/deploy/require-green-checks.sh)).
  This includes `ci/validate.sh`, the native extension tests and the chart lint and render; what each check runs is
  in [ci/README.md](../ci/README.md).
- The rendered release passes the route and deployment guards (`ci/check-new-dev-routes.py`,
  `ci/refactor/deployment_guard.py`) before Helm runs.
- A deploy by hand installs only the chart archive and values pinned in `oan-chart.json`, checked by SHA-256
  (`ci/deploy/oan_chart.py`).

## Rollback and recovery

- Dev `deploy` is not `--atomic`. If the upgrade or a hook fails, the build prints the hook logs, pod logs and release
  history and fails, and the release stays `failed`. The next good build upgrades over it. A release left `pending-*`
  by an interrupted run blocks every upgrade, and the build prints the `helm rollback` that clears it.
- Staging: if the upgrade fails on a release that had a deployed revision, `deliver_staging.sh` rolls Helm back to
  it, and nothing is published. The connector and dashboard upgrades are `--atomic`.
- A Helm rollback restores the chart and values, not data that hooks or users wrote. Data is restored from a backup.
  On dev, that is the archive `fresh-install` writes before it drops the databases. Staging has no backup step in its
  pipeline yet.
- Production: `prod-deploy` is `--atomic`, so a failed upgrade returns to the previous revision's objects and images.
  Startup migrations and the db-seed hook are not undone. See [prod rollback](prod-rollback.md).
