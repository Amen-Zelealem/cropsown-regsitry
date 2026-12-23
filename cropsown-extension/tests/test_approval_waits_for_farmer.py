"""An intake is approved only once its Farmer is in this registry: the decision is refused before AWE records it."""
import asyncio
from types import SimpleNamespace
from unittest import mock

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.controller_services import G2PAweProxyControllerService  # noqa: E402
from openg2p_registry_core.errors import G2PRegistryException  # noqa: E402

from openg2p_registry_cropsown_extension import awe_proxy  # noqa: E402


def decide(action, artifact_type, held):
    class Session:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

    intake = SimpleNamespace(approval_hold=mock.AsyncMock(return_value=held))
    service = object.__new__(awe_proxy.ScopedAweProxyControllerService)
    payload = SimpleNamespace(task_id="t1", action=action, comment="Checked", artifact_type=artifact_type,
                              artifact_id="s1")
    with mock.patch.object(G2PAweProxyControllerService, "submit_task_decision",
                           new=mock.AsyncMock(return_value="decided")) as platform, \
            mock.patch.object(awe_proxy, "get_async_session_maker", return_value=Session), \
            mock.patch("openg2p_registry_core.services.intake_form_data_service.G2PIntakeFormDataService"
                       ".get_component", return_value=intake):
        try:
            return asyncio.run(service.submit_task_decision(payload, bearer_token="t")), platform
        except G2PRegistryException as error:
            return error.message, platform


def test_approving_an_intake_without_its_farmer_is_refused_before_the_workflow_engine():
    outcome, platform = decide("approve", "registry.intake_form", "The farmer is not here yet")
    assert outcome == "The farmer is not here yet"
    platform.assert_not_awaited()


def test_an_intake_whose_farmer_is_here_is_approved():
    assert decide("approve", "registry.intake_form", None)[0] == "decided"


def test_rejecting_never_waits_for_the_farmer():
    assert decide("reject", "registry.intake_form", "The farmer is not here yet")[0] == "decided"


def test_inactive_farmer_refuses_approval_so_the_approver_can_reject():
    from openg2p_registry_cropsown_extension.ingestion_pipeline.enricher_services.g2p_cropsown_enricher_services import explain

    reason = explain("FARMER_REFERENCE_SOURCE_INACTIVE", {"farmer_id": "FR-0123456789"})
    outcome, platform = decide("approve", "registry.intake_form", reason)
    assert outcome == reason and "inactive in the Farmer Registry" in outcome
    platform.assert_not_awaited()
    assert decide("reject", "registry.intake_form", reason)[0] == "decided"
