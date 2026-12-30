"""Register the registry-scoped approval task service in place of the platform's."""
import logging
from pathlib import Path

from openg2p_fastapi_common.context import component_registry, get_async_session_maker
from openg2p_registry_core.controller_services import G2PAweProxyControllerService
from openg2p_registry_core.helpers import AWEClientError, AweHelper
from sqlalchemy import text

from .awe_task_scope import ScopedAweTasksMixin
from .personal_data import mask_task

_logger = logging.getLogger("oan-awe-task-scope")


class ScopedAweProxyControllerService(ScopedAweTasksMixin, G2PAweProxyControllerService):
    scope_package_dir = Path(__file__).resolve().parent

    def _awe_helper(self):
        return AweHelper.get_component()

    async def list_my_tasks(self, payload, *, bearer_token):
        result = await super().list_my_tasks(payload, bearer_token=bearer_token)
        return {**result, "items": [mask_task(task) for task in result.get("items") or []]}

    async def _refuse_intake_without_farmer(self, submission_id):
        """An intake waits for its Farmer: refused before the engine records an approval the registry cannot apply."""
        from openg2p_registry_core.errors import G2PRegistryErrorCodes, G2PRegistryException
        from openg2p_registry_core.services.intake_form_data_service import G2PIntakeFormDataService

        async with get_async_session_maker()() as session:
            held = await G2PIntakeFormDataService.get_component().approval_hold(submission_id, session)
        if held:
            raise G2PRegistryException(code=G2PRegistryErrorCodes.INVALID_REQUEST.value[1], message=held)

    async def submit_task_decision(self, payload, *, bearer_token: str):
        """A message is mandatory for both approve and reject decisions."""
        from openg2p_registry_core.errors import G2PRegistryErrorCodes, G2PRegistryException

        if not (payload.comment or "").strip():
            raise G2PRegistryException(
                code=G2PRegistryErrorCodes.REQUEST_VALIDATION_ERROR.value[1],
                message="A message is required to approve or reject",
            )
        if payload.action == "approve" and payload.artifact_type == "registry.intake_form":
            await self._refuse_intake_without_farmer(payload.artifact_id)
        return await super().submit_task_decision(payload, bearer_token=bearer_token)

    async def _call_awe(self, call):
        try:
            return await call
        except AWEClientError as exc:
            raise self._wrap_awe_error(exc) from exc

    async def _configured_policy_keys(self):
        try:
            async with get_async_session_maker()() as session:
                rows = await session.execute(text(
                    "SELECT DISTINCT policy_key FROM g2p_registry_awe_policy_configurations "
                    "WHERE policy_key IS NOT NULL"))
                return [row[0] for row in rows]
        except Exception as exc:
            _logger.warning("Cannot read configured approval policies: %s", exc)
            return ()


def install():
    """Idempotent: one instance, at the platform service's position."""
    extension = next(
        (item for item in component_registry if isinstance(item, ScopedAweProxyControllerService)),
        None,
    ) or ScopedAweProxyControllerService()
    if extension in component_registry:
        component_registry.remove(extension)
    first = next(
        (index for index, item in enumerate(component_registry)
         if isinstance(item, G2PAweProxyControllerService)),
        len(component_registry),
    )
    component_registry.insert(first, extension)
