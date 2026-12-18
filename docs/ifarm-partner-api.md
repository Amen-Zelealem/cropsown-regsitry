# iFarm through the Partner API

The iFarm consumer (`integrations/ifarm-datashare`) can deliver to the registry in two ways, chosen by
`registry_api.route` in its config:

| `route` | What happens |
|---|---|
| `staff` (default) | Saves, updates and finalizes intakes through the staff API |
| `partner` | Sends each activity once, when it is complete, to `/partner/ingest_data` as a signed message |

## How `route: partner` works

| What arrives from iFarm | What the consumer does |
|---|---|
| An activity that is not complete yet | Keeps the newest version in `approval_queue` (`not_complete`) |
| A complete activity without a Farmer ID | Keeps it until a later version names the farmer |
| A complete activity with a Farmer ID | Translates the codes, signs it and sends it once |
| A delete before sending | Drops the activity; nothing is sent |
| A change or delete after sending | Puts it in `review` for a person |
| An older version arriving late | Ignores it |

`send_when` lists the moments that count as complete: `planned` for planning, `completed` for the others.

The registry accepts the message first and checks its content later. A refused message is therefore not reported
to the consumer: it shows in **Incoming Messages** in the staff portal, so someone must watch that list.

If a reply is lost, the same message is sent again. The registry recognises its `event_id` and does not create a
second intake.

## What is needed from iFarm

The message format and the Kafka topic stay as they are. These need an answer or a fix in the data:

| Topic | Why |
|---|---|
| Send the Farmer ID (`farmer_id`) | None of the 7 staging messages seen so far has one, only a Fayda ID. Such activities are never sent |
| Fill `production_season`, and explain values such as `Tsedey 2026` | It is empty in those messages, and `Tsedey` is not a season the registry knows |
| Confirm that every finished activity gets a `completed` message | Without it the activity waits for ever |
| Confirm `planned` is the right moment to send planning | It is sent once, at that moment |

## Setting it up

1. Create a key pair: `openssl genpkey -algorithm ed25519 -out ifarm-signing.pem`, then
   `openssl pkey -in ifarm-signing.pem -pubout`.
2. In Partner Management, register the partner `PARTNER_IFARM_DATASHARE` and approve the public key. Note its key ID.
3. Deploy the registry with this branch, so its seeds add the data model `IFARM_TO_CROP_INTAKE`.
4. Give the consumer the private key as `IFARM_PARTNER_SIGNING_KEY` (Secret `ifarm-datashare-secrets`).
5. In the consumer's config set `partner.base_url` and `partner.key_id`, then `route: partner`.

Check that signature validation is on in the Partner API. When it is off, unsigned messages are accepted too.

## Going back

Set `route: staff` and restart. Activities already sent stay recorded, so a later change to one goes to `review`
and no second intake is created. Keep the data volume: it holds that record.

## Where the pieces live

| Piece | Where |
|---|---|
| Signing and sending | `integrations/ifarm-datashare/src/ifarm_datashare/partner_api.py` |
| Wait, send once, review | `_send_once` in `populate.py` |
| Data model, key paths, patterns, template rows | the `ifarm_to_crop_intake` rows under `meta_data/` |
| Template | `templates/ifarm_to_crop_intake.j2` |
| Repeated messages | `farmer_reference/ingest.py` |
| Tests | `integrations/ifarm-datashare/tests/test_partner_api.py`, `cropsown-extension/tests/test_ifarm_intake.py` |
