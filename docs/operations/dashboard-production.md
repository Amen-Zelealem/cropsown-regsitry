# Crop dashboards on prod (ATI)

Two components, each from `main` of its own repository, each the exact digest UAT (staging) ran, copied and never
rebuilt. Prod gets them only through the gated operator job (`prod-dry-run`, `prod-deploy` on `main`), never from a
merge.

| | Dashboard API | Dashboard UI |
|---|---|---|
| Source | [cropsown-registry-dashboard-api](https://github.com/Centre-for-Open-Societal-Systems/cropsown-registry-dashboard-api) `main` | [oan_cropsown_dashboard](https://github.com/Centre-for-Open-Societal-Systems/oan_cropsown_dashboard) `main` |
| On prod | `dashboardApi` of the registry chart (release `cropsown-registry`), already enabled by ATI's values | its own release `cropsown-registry-dashboard`, chart `cropsown-registry-dashboard` 0.1.2 as staging runs it |
| Pin | `ci/deploy/dashboard-api-prod.json` | `ci/deploy/dashboard-ui-prod.json` (also pins the chart: oan-helm commit URL + sha256) |
| `promoted: false` (today) | prod keeps the image the pinned registry chart packages (`eoan/cropsown-registry/dashboard-api@sha256:b75b918c…` in `1.0.0-staging.60`) | nothing is delivered; no UI on prod |
| `promoted: true` | `eoan/cropsown-registry/dashboard-api:main-<commit12>@<digest>` | `eoan/cropsown-registry/dashboard-ui:main-<commit12>@<digest>`; needs the API promoted too |
| Promote action (on `main`) | `dashboard-api-promote-main` | `dashboard-ui-promote-main` |
| Verified after deploy | `/health` 200, anonymous chart 401 | smoke hook (authorized chart call) inside `--atomic`; `/api/health` 200, anonymous API 401, anonymous page → IAM login |

```
<repo> develop ──PR──▶ staging ──PR (merge commit)──▶ main      (<repo>'s ci/check_promotion.sh: main's tree = a staging tree)
                          │                             │
   staging (namespace crop) runs image D (label revision = R)
                                                        │
operator job, branch main: dashboard-<api|ui>-promote-main   (reads staging only; approval: admin)
   tree(R) == tree(main head)?  →  ECR eoan/cropsown-registry/dashboard-<api|ui>:main-<main12> = D (same digest)
   →  promotion/dashboard-<api|ui>-prod.json (archived)
                          │
cropsown-regsitry PRs to main: commit it as ci/deploy/dashboard-<api|ui>-prod.json
                          │
operator job, branch main: prod-dry-run, then prod-deploy (PROD_BACKUP_REF)
   pins checked → registry render (API layer last) checked → helm upgrade --atomic → verify-prod.sh api
   → UI: chart by sha256, render checked → helm upgrade --install --atomic (smoke hook) → verify-prod.sh ui
```

## Pieces

| File | Role |
|---|---|
| `ci/deploy/dashboard_prod.py` | Validates both pins (and that a promoted UI has a promoted API), writes the values layers, checks the renders (`check-render`) and the live pods (`check-live`), and writes promoted pins (`write-pin`). |
| `ci/dashboard/promote-main.sh <api\|ui>` | The promote actions: reads what staging runs (refusing a kubeconfig that reaches prod), proves `main` holds that code by git tree, copies the digest to the immutable `main-<commit12>` tag and proposes the pin. Changes no cluster. |
| `ci/pipelines/dashboard-promote.groovy` | Jenkins stage for those actions: an `oan-ci-deploy` agent with `staging-rke2-kubeconfig` and `aws-ecr-creds`. It archives the proposed pin. |
| `ci/deploy/deploy-prod.sh` | Checks both pins before anything changes, adds the API image layer last (when promoted), checks the render (ATI auth, ClusterIP only, the pinned image), upgrades, runs `verify-prod.sh api`, then `deploy-prod-dashboard-ui.sh`. In `prod-dry-run`, both as server dry runs. |
| `ci/deploy/deploy-prod-dashboard-ui.sh` | The UI release: chart by sha256, `ci/deploy/prod/cropsown-dashboard.yaml` then the image layer, oan-helm's hosts check and `check-render`, then `helm upgrade --install --reset-values --atomic` and `verify-prod.sh ui`. |
| `ci/deploy/prod/cropsown-dashboard.yaml` | ATI values for the UI: `cropsown-registry-dashboard-oan.ati.gov.et`, `staff-iam-oan`, cookie domain `.ati.gov.et`, Gateway `istio-system/oan`, `ecr-creds` (no ECR refresh jobs), Master Data in `commons`, no default role grants. |
| `ci/dashboard/verify-prod.sh <api\|ui>` | After the upgrade: rollout complete, the Deployment image is the pinned one, every ready pod's `imageID` has the pinned digest, and the HTTP checks above, in the pod and through the Service. |
| `ci/deploy/prod-tools.sh` | helm and kubectl from pinned images (the controller has neither), and `fetch` with sha256. |

The UI `check-render` refuses: any container (server, IAM setup, smoke) not on the pinned digest; a host that is not
`<name>-oan.ati.gov.et`; IAM or cookie settings other than ATI's; a non-empty `GRANT_USERS`; a Gateway or ECR CronJob
of the release's own; a route not on `istio-system/oan`.

## Run it

1. In the dashboard repository: promote `develop` → `staging` → `main` by pull request, with merge commits. Its
   `main` checks refuse a `main` whose tree never ran on `staging`.
2. UAT accepts what staging runs (namespace `crop`: the registry's `cropsown-registry-dashboard-api`, and the
   `cropsown-registry-dashboard` release with a signed-in Dashboard Viewer).
3. Operator job, branch `main`: `dashboard-api-promote-main` (then `dashboard-ui-promote-main`). Each stops when
   staging is not fully rolled out or runs several digests, the image has no `org.opencontainers.image.revision`
   label, `main` has code staging does not run, the tag `main-<commit12>` exists with another digest, or a copy would
   change the digest.
4. Commit the archived `promotion/dashboard-<api|ui>-prod.json` as `ci/deploy/dashboard-<api|ui>-prod.json` through
   reviewed pull requests to `main`. The API first: a promoted UI pin without a promoted API pin fails every check.
5. Operator job, branch `main`: `prod-dry-run`, then `prod-deploy` with `PROD_BACKUP_REF` (docs/prod-rollback.md).
   The build fails if a render, the smoke hook, the pods or the HTTP checks differ from the pins.

## Before the first promotion

- Staging images must carry `org.opencontainers.image.revision`. The staging UI is
  `oan/cropsown-registry/dashboard-ui:1027e7775505@sha256:6b8a89f7…` (oan-helm staging values), delivered from
  oan-helm; whether it has the label is not verified. Without it the promotion stops: deliver the dashboard through
  the registry's staging build first.
- `ecr-creds` in `crop` must reach `eoan/cropsown-registry/dashboard-api` and `dashboard-ui`.
- UI only: a DNS A record `cropsown-registry-dashboard-oan.ati.gov.et` → 10.1.165.53 (oan-helm
  `environments/ati/HOSTS.md`; not among the 32 names), and Secret `commons-keycloak` in `crop` (deploy-prod.sh
  already requires it). The IAM setup hook creates the `cropsown-registry-dashboard` client, its `Dashboard Viewer`
  role, the tile and the `charts:read` grant for its service account. Nobody gets the viewer role from a deploy.

## Rollback

`--atomic` restores the previous revision when an upgrade (or the UI's smoke hook) fails; a failed first UI install
is removed. When an upgrade succeeds but `verify-prod.sh` fails, the build fails and nothing rolls back
automatically:

- API: set `ci/deploy/dashboard-api-prod.json` back (the previous digest, or `promoted: false` for the chart's image)
  through a PR and run `prod-deploy` again, or `helm rollback cropsown-registry` (docs/prod-rollback.md: the database
  is not rolled back). The API is read-only and owns no schema.
- UI: `helm rollback cropsown-registry-dashboard <revision> -n crop --wait`, or set its pin back through a PR.
  `promoted: false` does not uninstall the release: it stops delivering it. The UI holds no data.
