# Cropsown Registry refactor

> **Approval update, 27 October 2026:** The user deferred geographic/custom approval
> configuration. Current defaults follow OpenG2P Farmer: two sequential all/block
> stages, alex.carter then nina.patel. Separate Farmer-reference dependencies
> remain. Earlier geographic descriptions below are deferred design history.
> See [default approval configuration](docs/refactor/DEFAULT_APPROVALS.md).

`develop-refactor` starts at OpenG2P Farmer 1.2 `ed1e70ccf18df5476fa404ed8018e12d55e418fa` and ports curated
domain source from `6d54496255452fa11a5e90459aa80b015bd1d48f`. Legacy develop ancestry is not merged.

This is an incomplete source port and **cannot be promoted or installed**.
See [the current delivery candidate](docs/refactor-candidate.md) for the latest
source, Helm, Farmer ID or FAN and verification boundaries.
The seed preflight stops before any database mutation. See
[the blockers](docs/refactor/STATUS.json) and [source decisions](docs/refactor/SOURCE_MAP.json).
Existing Jenkins deployment branches, credential references, ECR repositories,
deployment scripts and preservation guards are retained. This branch builds and
validates only; no existing environment was replaced.

How the registry reaches each environment: [deployment](docs/deployment.md). How a version is numbered and promoted:
[release](docs/release.md). What changed: [CHANGELOG.md](CHANGELOG.md).

Domain models/schemas/UUIDs and portable rules are preserved. Platform workers,
core code and compiled UI assets are not patched. Legacy bulk import,
Keycloak-location approval and optional Farmer lookup paths are retired.
Native IMPORT_FILE must cover all supported channels with the same Farmer
dependency rules before acceptance. Farmer remains authoritative and unchanged.

Local projects: Commons, Farmer, Crop and Livestock. Run serially with Commons +
Farmer + Crop, then Commons + Farmer + Livestock; at most two registries at once.
Do not rerender or replace the running Farmer stack from this worktree.

See [New Dev parity and source ownership](docs/refactor/NEW_DEV_PARITY_AND_CLEANUP.md)
for the verified 482 fields, registered schema/location widgets and preserved
source cleanup. Helm lives in oan-helm; this repository consumes exact
archives through [the central profile](ci/deploy/oan-chart.json). Deployment
remains blocked until the explicit acceptance requirements pass.

What checks a change, where it runs and how to run it locally: [ci/README.md](ci/README.md).

## Registry development

To add or change a register, table, section, widget or rule in `cropsown-extension/`, read the
[developer guide](docs/development/building-a-register.md).

## Branches, environments and promotion

| Branch | Purpose | Deploys to |
| --- | --- | --- |
| `develop` | Integration branch. Every change is a pull request into `develop`. | New Dev |
| `staging` | What runs on staging. Changes only through the promote button. | staging |
| `main` | Released code; release tags are cut here. | (release) |

1. Branch from `develop` (`feat/...`, `fix/...`, `ci/...`, `docs/...`) and open the pull request against `develop`. Merge once the checks are green and the change is reviewed.
2. The merge builds and delivers to New Dev automatically.
3. **Promotion:** a maintainer runs **Promote branch** in Actions with `develop to staging` ([promote button](docs/deployment.md#promote-button)), so `staging` gets exactly the commits New Dev ran. The move of `staging` builds and delivers to staging. The button then raises the patch number in `init.yaml` on `develop`. Staging builds are started only by that move, never by a branch scan.
4. Never commit to `staging` directly. A fix goes into `develop` first and is promoted.
5. Release: **Promote branch** with `staging to main` after staging sign-off, then tag.

Requested protection (set by an organisation admin): on `develop` no force push and no deletion, but no required pull request or checks, because the promote button commits the new version there; on `staging` and `main` the commit status `promotion` from GitHub Actions required, no force push and no deletion, but no required pull request, because the promote button moves them directly. The default branch should be `develop`.

**This repository**

- Jenkins job: Gen2 application » cropsown-regsitry
- `develop`: builds, publishes and deploys to New Dev (namespace `crop`)
- `staging`: promotes the chart and images New Dev ran for this tree to staging, then the connector and the dashboard UI
- Versions: `eoan/<repo>/<component>-<platform version>:<init.yaml version>-develop.<build>` on `develop`; staging promotes those same digests under a `<version>-staging.<n>` chart; a release is `<version>` from `main` (OpenG2P versioning: `-develop.N`, `-rc.N` pre-releases)
