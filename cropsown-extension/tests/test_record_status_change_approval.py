"""A change request that only closes or reopens a Crop record is approved without the
whole-record data checks.

The record status section binds record_status and record_status_reason and nothing
else. Its approval used to run every check of the record's crop data (one record per
farmer and year, areas within the plot, seasons and dates across sections), so one
old inconsistency, or a second record of the farmer in the same year, refused the
final approval: the change request stayed Pending and the record stayed Active.
"""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("openg2p_registry_core")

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


def run_pre_approve(section_id):
    service = G2PRegisterDomainServiceCropSown()
    mocks = {name: AsyncMock(side_effect=AssertionError(name + " ran")) for name in CHECKS}
    with patch.multiple(G2PRegisterDomainServiceCropSown, **mocks):
        asyncio.run(service.pre_approve(change_request(section_id), session=object()))
    return mocks


def test_the_record_status_section_is_the_header():
    assert RECORD_STATUS_SECTIONS == {"cropsown_record_header"}


def test_closing_a_record_runs_no_data_check():
    mocks = run_pre_approve("cropsown_record_header")
    assert not any(mock.await_count for mock in mocks.values())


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
