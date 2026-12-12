# Cropsown Registry — connector image

The connector of this registry runs as the `registryConnector` subchart of the openg2p-registry
chart (rc.601+). That chart runs OpenG2P's published `openg2p/registry-connector-api`; the
subchart's image values point at this image instead:

- `FROM` the published `openg2p/registry-connector-api` (pinned by digest in `Dockerfile`), unmodified.
- Plus `openg2p_registry_connector_extension` (`src/`), loaded by a `.pth` import hook. No OpenG2P
  file is edited, and the entrypoint and roles (api, worker, beat, consumer) are upstream's.

Built and pushed by Jenkins with the other images (`docker/<component>`, build context = repo
root) as `openg2p/cropsown-registry/registry-connector:<branch>-<build>` (and `:<branch>`). `tests/` runs inside the pushed
image.

The extension adds what OpenG2P's connector documentation specifies, but the published code does
not yet do for an OpenG2P registry. Each is switched per connector in `source_config_json`:

| Switch | Effect |
| --- | --- |
| `sign_registry_payload: true` | `header.signature` becomes a detached JWS over `message.payload` (sorted-key compact JSON, `kid` header): the form the registry partner API verifies at the data model's key paths, with the sender partner's Partner Management key. The published connector sends `"stub-sig"`. |
| `websub_content_envelope: true` (websub connectors) | Parses the hub's `hub.content` JSON string before `data_path`, which JMESPath cannot parse. |

**Kafka over TLS.** The published `kafka_consumer` transport passes the SASL settings from the
connector's auth secrets but no SSL context, and aiokafka refuses `SSL` and `SASL_SSL` without one.
`kafka_ssl` supplies it while that transport builds its consumer, checking the broker's certificate
and hostname against `ssl_ca_pem` in the connector's `auth_secret_json` (a broker with its own CA),
or against the system CAs when it is absent. Nothing else changes, and a `SASL_PLAINTEXT` connector
gets no context:

```json
{"sasl_mechanism": "SCRAM-SHA-512", "security_protocol": "SASL_SSL", "username": "<user>",
 "password": "<password>", "ssl_ca_pem": "-----BEGIN CERTIFICATE-----\n..."}
```

`ci/deploy/connector-chart` runs no consumer process by default: set `consumer.enabled: true` for a
`kafka_consumer` connector to run.

**Signing key.** The key belongs to the connector's sender partner (`g2p_sender_id`), so it is
kept in the connector's write-only `auth_secret_json`. The API never returns that field, and the
source auth strategies ignore this key, so ODK credentials can sit beside it:

```json
{"registry_signature": {"key_pem": "<PEM>", "key_id": "<kid in Partner Management>", "algorithm": "EdDSA"}}
```

`algorithm` is `EdDSA` (default), `ES256` or `RS256`.

- A signing connector with no key fails the delivery, so it never sends an unsigned message.
- Fallbacks, in order: the environment variables `CONNECTOR_REGISTRY_SIGNATURE_KEY_PEM`, `_KEY_ID` and `_ALGORITHM`, then `CONNECTOR_SIGNING_KEY_PEM` and `CONNECTOR_SIGNING_KID` (EdDSA unless `CONNECTOR_SIGNING_ALGORITHM` is set), which the connector Helm release renders into the api, worker and beat containers. The first source holding a key is used, and logged once per process by name (never the key). Precedence caveat: a stored secret that holds a key but no `key_id` still wins and the delivery fails with "has no key id"; it does not fall through to the environment.

**Recovering unsigned failures.** A delivery that failed with "Registry signature is not configured" is
in `dead_letter_queue` with its raw body. A beat task (`connector.oan_redrive_unsigned`, every 5 minutes, in the
worker image's beat process) replays those entries through the normal pipeline once a key can be resolved for the
connector: success deletes the entry and records the idempotency key; any other outcome is rolled back and the
entry keeps the new error with its attempt count raised (at most 5 tries, 50 entries per tick, only for active connectors that can sign). The original
FAILED run rows stay as history. Operators can still replay with `POST /dlq/replay` (admin token).

**Admin access.** The published API and UI have no login. `admin_auth` follows the OpenG2P
service pattern (Keycloak `staff` realm; a confidential client defines the admin client role;
tokens are validated via JWKS), as the Consent Manager and AWE do:

| Route | Access |
| --- | --- |
| `/health*`, `/metrics`, `/webhook*` | Open. Webhooks are verified by each connector's verifier; the hub delivers in-cluster. |
| `/metadata/admin-auth` | Open: the UI's login settings. |
| Everything else (`/connectors`, `/runs`, `/dlq`, `/metadata`, `/docs`, `/openapi.json`) | Bearer token from the issuer with client role `REGISTRY_CONNECTOR_ADMIN` on client `registry-connector`. No token or an invalid one is 401, no role is 403. |

Settings come from `CONNECTOR_ADMIN_AUTH_ISSUER`, `_JWKS_URL`, `_CLIENT_ID`, `_ROLE` and
`_UI_CLIENT_ID`, else from `admin-auth.json` (baked at
`/etc/openg2p-registry-connector-extension/admin-auth.json`, because the published chart passes
no extra environment). Without an issuer the protected routes answer 503, never open. The
Keycloak clients, the role and its mappings (`admin` user, the client's service account) are
provisioned by keycloak-init in oan-helm.

`docker/registry-connector-ui` is the published UI behind the same login (keycloak-js, public
client `registry-connector-ui`): it signs in, refuses a user without the role, and adds the
bearer token to the UI's API calls. Scripts calling the API use a client-credentials token of
the `registry-connector` service account.

**Shared code.** The same code is in farmer-registry and livestock-registry under
`docker/registry-connector/`. Change all three together.

**Known upstream limits** (to be raised with OpenG2P, not patched here):

- The chart has no `extraEnv`, so `CONNECTOR_VALIDATE_MAPPED_PAYLOAD` stays off.
- The poll worker advances its watermark past a failed record.

**Webhook signature header.** WebSub deliveries are verified upstream from
`X-Hub-Signature-256: sha256=<hex hmac>`, but a hub on older connector code signs with
`X-Hub-Signature: sha256=<hex hmac>` and the receiver answers
`401 {"detail":"Missing X-Hub-Signature-256 header"}`. `webhook_signature.py` is an ASGI
middleware (installed beside `admin_auth`) that, for paths under `/webhook`, copies either header
to the other when only one is present and its value starts with `sha256=`. Both names are
accepted; the HMAC is still verified by the upstream code.
