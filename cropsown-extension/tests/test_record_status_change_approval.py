"""A change request on the Crop record's status section.

The section changes record_status and record_status_reason only; any other field
it carries must hold the record's current value. Closing a record (a status other
than ACTIVE) runs none of the whole-record data checks: one old inconsistency, or
a second record of the farmer in the same year, used to refuse the final approval,
so the change request stayed Pending and the record stayed Active. Reopening a
record (ACTIVE) is refused while the farmer has another active record for the
crop year, or while the linked Farmer is not ACTIVE.
"""

import asyncio
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.errors import G2PRegistryException  # noqa: E402

from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_crop_sown import (
    RECORD_STATUS_SECTIONS,
    G2PRegisterDomainServiceCropSown,
)

CHECKS = (
    "_check_immutable_header_season_and_year",
    "_check_unique_farmer_per_year",
    "_check_crop_area_within_plot",
    "_check_matching_season_across_sections",
    "_check_section_dates_validity",
    "_recompute_ec_dates_across_sections",
    "_refresh_admin_names",
    "_adopt_uploaded_photo",
)


def change_request(section_id):
    return SimpleNamespace(section_id=section_id, internal_record_id="record-1",
                           change_request_id="cr-1", submission_id=None)


RECORD = SimpleNamespace(internal_record_id="record-1", farmer_id="FR-0000000001",
                         crop_year="2026", record_name="FR-0000000001", functional_record_id="REG/S1/2026/71870",
                         created_by="Nina Patel", created_at=datetime(2026, 10, 30, 10, 21, 49, 271780))
# What a request holds: the status and its reason, and the header's other values unchanged. Requests made before the
# header lost created_* and last_approved_* still carry those four.
ECHO = {"internal_record_id": "record-1", "edit_action": "UPDATE", "record_name": "FR-0000000001",
        "functional_record_id": "REG/S1/2026/71870", "created_by": "Nina Patel",
        "created_at": "2026-10-30T10:21:49.271780", "last_approved_at": "2026-10-30T10:24:25.262330",
        "last_approved_by": "Nina Patel"}


def run_pre_approve(section_id, payload_row=None, farmer_status="ACTIVE", unique=None, lookup_error=None):
    """pre_approve with the data checks replaced by mocks that fail if they run
    (except the farmer-per-year check, which a reopening runs)."""
    from openg2p_registry_core.services import g2p_register_change_request_service as cr_module

    service = G2PRegisterDomainServiceCropSown()
    mocks = {name: AsyncMock(side_effect=AssertionError(name + " ran")) for name in CHECKS}
    mocks["_check_unique_farmer_per_year"] = unique or AsyncMock()
    from openg2p_registry_cropsown_extension.ingestion_pipeline.enricher_services.g2p_cropsown_enricher_services import FarmerReferenceError
    error = lookup_error or (None if farmer_status == "ACTIVE" else FarmerReferenceError("FARMER_REFERENCE_SOURCE_INACTIVE"))
    search = Mock(side_effect=error, return_value={})

    async def get(model, key):
        return RECORD
    session = SimpleNamespace(get=AsyncMock(side_effect=get))
    cr_service = SimpleNamespace(_get_change_request_payload=AsyncMock(
        return_value=SimpleNamespace(change_payload=[payload_row or {**ECHO, "record_status": "INACTIVE",
                                                                     "record_status_reason": "closed"}])))
    with patch.multiple(G2PRegisterDomainServiceCropSown, **mocks), \
            patch("openg2p_registry_cropsown_extension.ingestion_pipeline.enricher_services.g2p_cropsown_enricher_services.G2PFarmerRegistryEnricherService.search", search), \
            patch.object(cr_module.G2PRegisterChangeRequestService, "get_component", return_value=cr_service):
        asyncio.run(service.pre_approve(change_request(section_id), session=session))
    return mocks


def test_the_record_status_section_is_the_header():
    assert RECORD_STATUS_SECTIONS == {"cropsown_record_header"}


def test_closing_a_record_runs_no_data_check():
    mocks = run_pre_approve("cropsown_record_header")
    assert not any(mock.await_count for mock in mocks.values())


def test_reopening_runs_the_farmer_per_year_check():
    mocks = run_pre_approve("cropsown_record_header", {**ECHO, "record_status": "ACTIVE"})
    mocks["_check_unique_farmer_per_year"].assert_awaited_once()


def test_reopening_with_another_active_record_that_year_is_refused():
    duplicate = AsyncMock(side_effect=G2PRegistryException(code="x", message="already has a crop sown record"))
    with pytest.raises(G2PRegistryException, match="already has a crop sown record"):
        run_pre_approve("cropsown_record_header", {**ECHO, "record_status": "ACTIVE"}, unique=duplicate)


def test_reopening_for_an_inactive_farmer_is_refused():
    with pytest.raises(G2PRegistryException, match="inactive in the Farmer Registry") as caught:
        run_pre_approve("cropsown_record_header", {**ECHO, "record_status": "ACTIVE"}, farmer_status="INACTIVE")
    assert "not active in the Farmer Registry" in caught.value.message


def test_reopening_for_an_unknown_farmer_distinguishes_not_found():
    from openg2p_registry_cropsown_extension.ingestion_pipeline.enricher_services.g2p_cropsown_enricher_services import FarmerReferenceError

    with pytest.raises(G2PRegistryException, match="No farmer with Farmer ID") as caught:
        run_pre_approve("cropsown_record_header", {**ECHO, "record_status": "ACTIVE"},
                        lookup_error=FarmerReferenceError("FARMER_REFERENCE_NOT_FOUND"))
    assert "not active in the Farmer Registry" in caught.value.message


def test_reopening_when_lookup_is_unavailable_reports_unavailable():
    from openg2p_registry_cropsown_extension.ingestion_pipeline.enricher_services.g2p_cropsown_enricher_services import FarmerReferenceError

    with pytest.raises(G2PRegistryException, match="could not be reached") as caught:
        run_pre_approve("cropsown_record_header", {**ECHO, "record_status": "ACTIVE"},
                        lookup_error=FarmerReferenceError("FARMER_REFERENCE_LOOKUP_UNAVAILABLE", "ConnectError"))
    assert "not active in the Farmer Registry" not in caught.value.message


def test_closing_for_an_inactive_farmer_is_allowed():
    run_pre_approve("cropsown_record_header", farmer_status="INACTIVE")


@pytest.mark.parametrize("field, value", [
    ("production_season", "SEASON_BELG"),
    ("functional_record_id", "REG/S1/2026/99999"),
    ("created_by", "Someone Else"),
    ("created_at", "2025-01-01T00:00:00"),
])
def test_a_status_payload_that_changes_another_field_is_refused(field, value):
    with pytest.raises(G2PRegistryException, match="changes only the status"):
        run_pre_approve("cropsown_record_header", {**ECHO, "record_status": "INACTIVE", field: value})


def test_a_data_section_still_runs_every_check():
    service = G2PRegisterDomainServiceCropSown()
    mocks = {name: AsyncMock() for name in CHECKS}
    with patch.multiple(G2PRegisterDomainServiceCropSown, **mocks):
        asyncio.run(service.pre_approve(change_request("cropsown_planning_details_section_01"), session=object()))
    assert all(mock.await_count == 1 for mock in mocks.values())


def test_closing_a_record_moves_no_lifecycle_stage():
    service = G2PRegisterDomainServiceCropSown()
    session = SimpleNamespace(get=AsyncMock(side_effect=AssertionError("record read")))
    asyncio.run(service.post_approve(change_request("cropsown_record_header"), session))
    session.get.assert_not_awaited()


def test_the_one_record_rule_is_per_farmer_year_and_season():
    """A farmer may hold one active record per season of a year (REG/S1.., REG/S2..)."""
    from openg2p_registry_cropsown_extension.register_domain import models

    record = SimpleNamespace(internal_record_id="record-1", farmer_id="FR-0000000001", crop_year="2026",
                             production_season="SEASON_MEHER")
    asked = []

    async def execute(statement):
        asked.append(statement.compile(compile_kwargs={"literal_binds": True}).string)
        return SimpleNamespace(scalar_one=lambda: 0)
    session = SimpleNamespace(get=AsyncMock(return_value=record), execute=execute)
    asyncio.run(G2PRegisterDomainServiceCropSown()._check_unique_farmer_per_year(change_request("s"), session))
    assert "production_season = 'SEASON_MEHER'" in asked[0]
