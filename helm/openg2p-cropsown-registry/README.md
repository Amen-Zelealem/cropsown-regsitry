# OAN Crop Sown Registry

OpenAgriNet (OAN) application developed in OAN repositories. This chart reuses the pinned OpenG2P registry platform.

| Source | GitHub repository |
| --- | --- |
| OAN application | [cropsown-regsitry](https://github.com/Centre-for-Open-Societal-Systems/cropsown-regsitry) |
| OAN Helm sources | [oan-helm](https://github.com/Centre-for-Open-Societal-Systems/oan-helm/tree/main/charts/openg2p-cropsown-registry) |
| OAN dashboard component | [cropsown-registry-dashboard-api](https://github.com/Centre-for-Open-Societal-Systems/cropsown-registry-dashboard-api) |
| OAN dashboard component | [oan_cropsown_dashboard](https://github.com/Centre-for-Open-Societal-Systems/oan_cropsown_dashboard) |

The Helm chart name retains its `openg2p-` prefix to preserve the existing release
and resource names. It does not identify the application source owner. The
OpenG2P dependency repository contains reused platform templates; application
images and provenance are configured by this OAN chart.

Use chart version **1.0.0-dev.5** and upgrade the current release in its current
namespace. Review private values, image digests and namespace-local Secret
references before applying changes. Optional dashboard components remain at
their explicit enablement settings; DA workloads await verified images/config.

See [included services](https://github.com/Centre-for-Open-Societal-Systems/oan-helm/blob/main/docs/service-catalog.md),
[readiness](https://github.com/Centre-for-Open-Societal-Systems/oan-helm/blob/main/docs/readiness.md) and
[Rancher instructions](https://github.com/Centre-for-Open-Societal-Systems/oan-helm/blob/main/docs/rancher-dev.md).

Dev URLs use `<service>.development.oanstaging.com`. The environment-owned
wildcard DNS/TLS and `istio-system/development` Gateway must be prepared first.
See the service onboarding and enablement guide in `docs/service-onboarding.md`.

## Farmer lookup

The Crop Sown extension only checks that the Farmer ID named on an intake exists in
the Farmer Registry (a signed, consent-enforced DCI search) and keeps that Farmer ID,
and the Fayda Alias Number (FAN), on the record. Nothing about the farmer is copied here.
It is configured by `REGISTRY_FARMER_REFERENCE_*` variables, never by chart values:
`DCI_URL`, `SENDER_ID`, `SOURCE_ID`, `SIGNING_KID`, `SOURCE_KID`, `CONSENT_AUDIENCE`,
`CONSENT_CONTROLLER`, `CONSENT_PURPOSE`, `CONSENT_SCOPES`, the private key file
`SIGNING_KEY_FILE` (a Secret provisioned in the namespace) and the Farmer partner API's
response-signing public key, `SOURCE_PUBLIC_KEY` (PEM) or `SOURCE_PUBLIC_KEY_FILE`.
`AWE_TOKEN_URL`, `AWE_CLIENT_ID` and `AWE_CLIENT_SECRET_FILE` let ingestion workers
start the approval workflow. The extension's deployment guard
(`ci/refactor/deployment_guard.py`) checks the rendered workloads before every deploy.
