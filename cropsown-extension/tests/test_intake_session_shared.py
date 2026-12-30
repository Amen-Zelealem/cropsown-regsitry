"""Cross-section checks read through the intake save's own session.

ODK ingestion saves the Farmer identity and every section of a submission in one transaction,
in the Celery worker. The checks the platform calls without a session (Land ID of "Is planning
record created?", areas within the land's total, dates after the earlier section's) must see
that transaction, and the worker must use the same intake service as the API, or they find no
submission and pass everything."""
import ast
import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.errors import G2PRegistryException  # noqa: E402

from openg2p_registry_cropsown_extension.register_domain.services import (  # noqa: E402
    crop_intake_service,
    domain_validation_utils as utils,
)

PACKAGE = Path(crop_intake_service.__file__).resolve().parents[2]


class Nested:
    def __init__(self, session):
        self.session = session

    async def __aenter__(self):
        self.session.savepoints += 1
        return self

    async def __aexit__(self, kind, error, trace):
        self.session.rolled_back += kind is not None
        return False


class SaveSession:
    """Stands for the platform's session of the save in progress."""

    def __init__(self):
        self.savepoints = 0
        self.rolled_back = 0

    def begin_nested(self):
        return Nested(self)


def no_own_session():
    raise AssertionError("a separate session was opened during the intake save")


def test_the_save_shares_its_session_and_submission_while_it_runs():
    seen = {}

    async def platform_save(self, submission_id, *args, **kwargs):
        seen["submission"] = crop_intake_service.submission_ctx.get()
        seen["session"] = crop_intake_service.session_ctx.get()

    session = SaveSession()
    service = crop_intake_service.CropIntakeService.__new__(crop_intake_service.CropIntakeService)
    parent = crop_intake_service.CropIntakeService.__mro__[1]
    with patch.object(parent, "save_intake_form_submission_with_session", platform_save):
        asyncio.run(service.save_intake_form_submission_with_session(
            "sub-1", section_id="s", section_payload=[], section_register_id="r", form_id="f",
            register_id="r", created_by="odk", session=session))
        assert seen == {"submission": "sub-1", "session": session}
        positional = SaveSession()
        asyncio.run(service.save_intake_form_submission_with_session(
            "sub-2", "s", [], "r", "f", "r", "odk", positional))
        assert seen == {"submission": "sub-2", "session": positional}
    assert crop_intake_service.session_ctx.get() is None
    assert crop_intake_service.submission_ctx.get() is None


def run_in_save(coroutine_factory, session, submission="sub-1"):
    async def run():
        token = crop_intake_service.session_ctx.set(session)
        sub_token = crop_intake_service.submission_ctx.set(submission)
        try:
            return await coroutine_factory()
        finally:
            crop_intake_service.submission_ctx.reset(sub_token)
            crop_intake_service.session_ctx.reset(token)
    with patch("openg2p_fastapi_common.context.get_async_session_maker", no_own_session):
        return asyncio.run(run())


def test_a_record_check_reads_through_the_save_session_in_a_savepoint():
    session, seen = SaveSession(), {}

    async def check(record, used):
        seen["session"], seen["submission"] = used, record.get("submission_id")

    run_in_save(lambda: utils.run_record_cross_validation(check, {"land_id": "L1"}, None), session)
    assert seen == {"session": session, "submission": "sub-1"} and session.savepoints == 1


def test_a_section_check_reads_through_the_save_session():
    session, seen = SaveSession(), {}

    async def validator(used, rows, submission_id):
        seen["session"], seen["submission"] = used, submission_id

    run_in_save(lambda: utils.run_previous_section_validation(validator, [{"land_id": "L1"}], None), session)
    assert seen == {"session": session, "submission": "sub-1"}


def test_a_refusal_still_reaches_the_save_and_only_its_savepoint_is_undone():
    session = SaveSession()

    async def check(record, used):
        utils.validation_error("No planning record found for Land ID 'L9'")

    with pytest.raises(G2PRegistryException, match="No planning record found"):
        run_in_save(lambda: utils.run_record_cross_validation(check, {"land_id": "L9"}, None), session)
    assert session.rolled_back == 1


def test_the_production_season_is_read_through_the_save_session():
    session = SaveSession()
    resolve = utils.resolve_production_season
    calls = []

    async def resolved(record, used):
        if used is None:
            return await resolve(record, None)
        calls.append((used, record.get("submission_id")))
        return "SEASON_MEHER"

    with patch.object(utils, "resolve_production_season", AsyncMock(side_effect=resolved)):
        assert run_in_save(lambda: utils.resolve_production_season({"land_id": "L1"}, None), session) == "SEASON_MEHER"
    assert calls == [(session, "sub-1")]


def test_outside_a_save_a_check_opens_its_own_session_as_before():
    opened = []

    class Own:
        async def __aenter__(self):
            opened.append(True)
            return "own"

        async def __aexit__(self, *exc):
            return False

    seen = {}

    async def check(record, used):
        seen["session"] = used

    with patch("openg2p_fastapi_common.context.get_async_session_maker", lambda: (lambda: Own())):
        asyncio.run(utils.run_record_cross_validation(check, {"land_id": "L1"}, None))
    assert opened and seen == {"session": "own"}


def test_the_celery_worker_installs_the_crop_intake_service():
    tree = ast.parse((PACKAGE / "intake_worker.py").read_text(encoding="utf-8"))
    calls = [node.value.func.id for node in tree.body
             if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
             and isinstance(node.value.func, ast.Name)]
    imports = {alias.asname or alias.name: node.module for node in tree.body
               if isinstance(node, ast.ImportFrom) for alias in node.names}
    assert imports.get("install", "").endswith("register_domain.services.crop_intake_service")
    assert calls == ["install", "install_attribute_messages", "install_pipeline_change_request", "install_exports"]
    assert "openg2p_registry_extensions.intake_worker" in (PACKAGE.parents[2] / "docker/celery/Dockerfile").read_text()
