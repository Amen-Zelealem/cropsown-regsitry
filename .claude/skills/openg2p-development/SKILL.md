---
name: openg2p-development
description: >-
  Build, change, integrate and debug this OpenG2P Registry Gen2 extension: registers
  and tables, sections, tabs, intake forms, widgets, validation, seed metadata,
  ingestion, outgoing messages and partner APIs. Use for any registry work in this
  repository.
---

# OpenG2P Registry Gen2 development

## Order of choice

Make each change at the first level that can do it:

1. **Configuration and metadata**: section, field and layout in `section_ui_schema`, colour in the registry theme,
   labels and translations in the language pack.
2. **A registered widget** in `ui/staff-ui/overrides/src/oan/widgets/register.ts`.
3. **A file override** under `ui/staff-ui/overrides/`, as a last resort. It replaces a whole platform file, so check it
   again at every platform upgrade.
4. **Python** in the extension, only when nothing above works. Give the reason in the pull request. CI fails a pull
   request that adds or grows a Python file under `cropsown-extension/src/` unless it has the `python-justified` label.

Never change the platform itself.

How to do each step, the widget list, where rules are checked and the mistakes that give no error are in the
[developer guide](../../../docs/development/building-a-register.md). Read it before you change metadata, models,
templates or widgets.

## The stack

The Registry is FastAPI, Celery, Redis and Postgres (`OpenG2P/registry-platform`). It is not Odoo. This repository adds
the `cropsown-extension` package to the platform images; `REGISTRY_EXTENSION_MODULE` in each Dockerfile selects it. Keycloak signs
staff in. Documents and templates are in the object store: our deployments run Garage (S3 API), and the settings are
still named `minio_*`. Forms, tabs, intake forms and lists are metadata.

## How data changes

A change to a register goes through a change request (`g2p_register_change_requests`), any verifications
(`g2p_register_verifications`) and approval, which writes the history table and the live row. New records arrive as
intake submissions. Do not add code that writes to a live register table directly.

Data from partners arrives at `POST /partner/ingest_data` and is processed by the Celery workers: classification,
Jinja transformation, then an intake submission (new record) or a change request (update). Outgoing messages are
rendered from Jinja templates and published through WebSub. Partners search with `POST /dci/sync/search` or
`POST /dci/async/search`.

## Screens

`ui/staff-ui` is a thin wrapper, not a fork: `deps.json` pins the platform UI and `overrides/` is copied over it.
Forms come from `section_ui_schema`, so a request to change a form is normally a change to the seed SQL, not to page
code.

## Smells to flag

- A path that bypasses change requests or approval.
- A request handler that waits for Celery work.
- A file override or Python where metadata or a registered widget would do.
