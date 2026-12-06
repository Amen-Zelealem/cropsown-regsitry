"""Expose the current intake submission_id to section-save validation.

The platform calls ``validate_domain_attributes`` (and therefore the cross-section
checks) WITHOUT a DB session during a section save ("Next"), and the child-section
payload carries no submission/record id. So checks like season-consistency cannot
resolve the parent / Production Season on the Next button.

This subclass stashes the ``submission_id`` (a parameter of the save method) in a
ContextVar for the duration of the save; ``resolve_production_season`` reads it and
opens its own session. We SUBCLASS the farmer-reference ``ReferenceIntakeService``
(we do not edit it) so all of its finalize/approve behaviour is preserved, then
register our subclass ahead of it in the component registry.
"""
from contextvars import ContextVar

from openg2p_fastapi_common.context import component_registry

from ...farmer_reference.native import G2PIntakeFormDataService, ReferenceIntakeService

# Set for the duration of a single section save; read by resolve_production_season.
submission_ctx: ContextVar[str | None] = ContextVar("oan_crop_submission_id", default=None)
# The save's own session, for the same duration. The cross-section checks read through it
# (domain_validation_utils.intake_session), so they see what this transaction already
# wrote: ODK ingestion saves the Farmer identity and every section of a submission in one
# transaction, which a separate session cannot see before it is committed.
session_ctx: ContextVar[object | None] = ContextVar("oan_crop_intake_session", default=None)

# save_intake_form_submission_with_session(submission_id, section_id, section_payload,
# section_register_id, form_id, register_id, created_by, session, documents=None)
_SESSION_ARG = 6  # index of session in *args (after submission_id)


class CropIntakeService(ReferenceIntakeService):
    async def save_intake_form_submission_with_session(self, submission_id, *args, **kwargs):
        session = kwargs.get("session", args[_SESSION_ARG] if len(args) > _SESSION_ARG else None)
        token = submission_ctx.set(submission_id)
        session_token = session_ctx.set(session)
        try:
            return await super().save_intake_form_submission_with_session(
                submission_id, *args, **kwargs
            )
        finally:
            session_ctx.reset(session_token)
            submission_ctx.reset(token)


def install():
    """Swap CropIntakeService ahead of ReferenceIntakeService / the base intake
    service in the shared component registry. Idempotent; run from app.py AFTER
    ``farmer_reference.runtime.install()``."""
    if any(isinstance(item, CropIntakeService) for item in component_registry):
        return
    # Remove the farmer-reference instance so lookups resolve to ours (a subclass).
    for item in [i for i in component_registry if isinstance(i, ReferenceIntakeService)]:
        component_registry.remove(item)
    instance = CropIntakeService()
    first = next(
        (index for index, item in enumerate(component_registry)
         if isinstance(item, G2PIntakeFormDataService)),
        len(component_registry),
    )
    component_registry.insert(first, instance)
