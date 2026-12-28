"""Validate and Submit of a Crop Sown intake never skip the Farmer and season checks.

A Crop Sown submission without exactly one root row is refused (Submit) or reported (Validate), not
passed unchecked; only other registers are skipped. Blank and malformed Farmer IDs are refused at Submit."""
import asyncio
import importlib
import os
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import httpx
import pytest

pytest.importorskip("openg2p_registry_core")

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_cropsown_extension")
intake = importlib.import_module(PACKAGE + ".register_domain.services.crop_intake_service")
required_intake = importlib.import_module(PACKAGE + ".required_intake")
from openg2p_registry_core.errors import G2PRegistryException  # noqa: E402

GOOD = "FR-0123456789"
SEARCH = intake.G2PFarmerRegistryEnricherService


def run(coro):
    return asyncio.run(coro)


class Rows:
    def __init__(self, rows, local_ids=()):
        self.rows = rows
        self.local_ids = local_ids

    def __iter__(self):
        return iter(self.local_ids)

    def scalars(self):
        return self

    def all(self):
        return self.rows

    def first(self):
        return "Abebe Kebede", None  # the Farmer name and FAN


def service(rows, mnemonic="CropSown", local_ids=()):
    svc = object.__new__(intake.CropIntakeService)
    svc._get_submission_or_error = AsyncMock(return_value=SimpleNamespace(register_id="r", form_id="f"))
    svc._get_register_definition = AsyncMock(return_value=SimpleNamespace(register_mnemonic=mnemonic))
    svc._get_form_sections = AsyncMock(return_value=[SimpleNamespace(section_mnemonic="cs_intake_season")])
    svc.ensure_form_complete = AsyncMock()
    session = SimpleNamespace(execute=AsyncMock(return_value=Rows(rows, local_ids)), flush=AsyncMock())
    return svc, session


def row(farmer_id=GOOD, **changes):
    values = dict(farmer_id=farmer_id, farmer_name=None, fayda_fan_id=None,
                  crop_year=str(date.today().year), production_season="SEASON_MEHER")
    values.update(changes)
    return SimpleNamespace(**values)


def submit(svc, session):
    with patch.object(intake.G2PIntakeFormDataService, "finalize_submission_with_session",
                      AsyncMock(return_value="finalised")) as platform:
        result = run(svc.finalize_submission_with_session("s", session, bearer_token="t"))
    return result, platform


def validate(svc, session):
    base = SimpleNamespace(issues=[], is_valid=True)
    with patch.object(required_intake.RequiredFieldsMixin, "validate_submission_for_approval_with_session",
                      AsyncMock(return_value=base)):
        return run(svc.validate_submission_for_approval_with_session("s", session))


@pytest.mark.parametrize("rows", [[], [row(), row()]], ids=["no rows", "two rows"])
def test_submit_refuses_a_crop_sown_submission_without_exactly_one_row(rows):
    svc, session = service(rows)
    with pytest.raises(G2PRegistryException) as caught:
        submit(svc, session)
    assert "exactly one crop record" in caught.value.message


@pytest.mark.parametrize("rows", [[], [row(), row()]], ids=["no rows", "two rows"])
def test_validate_reports_a_crop_sown_submission_without_exactly_one_row(rows):
    svc, session = service(rows)
    result = validate(svc, session)
    assert not result.is_valid
    assert [issue.code for issue in result.issues] == ["CROPSOWN_INTAKE_ROW_REQUIRED"]


@pytest.mark.parametrize("farmer_id", [None, "", "   ", "FR-12", "fr-0123456789", "FR-0123456789X", "1234567890"])
def test_submit_refuses_a_blank_or_malformed_farmer_id(farmer_id):
    svc, session = service([row(farmer_id)])
    with pytest.raises(G2PRegistryException) as caught:
        submit(svc, session)
    assert "Farmer ID" in caught.value.message and "_" not in caught.value.message.replace("Farmer_", "")


FAN = "1234567890123456"


def test_submit_with_only_a_fan_takes_the_farmer_id_from_the_farmer_registry():
    submitted = row(None, fayda_fan_id=FAN)
    svc, session = service([submitted])
    lookup = Mock(return_value={"farmer_id": GOOD, "fan": FAN})
    gate, local = farmer_is(None, here=True)
    with gate, local, patch.object(SEARCH, "search", lookup):
        result, _ = submit(svc, session)
    assert result == "finalised"
    lookup.assert_called_once_with(None, FAN)
    assert submitted.farmer_id == GOOD and submitted.fayda_fan_id == FAN


def test_submit_with_only_a_fan_prefers_the_local_farmer_over_the_farmer_registry():
    submitted = row(None, fayda_fan_id=FAN)
    svc, session = service([submitted], local_ids=[GOOD])
    lookup = Mock()
    gate, local = farmer_is(None, here=True)
    with gate, local, patch.object(SEARCH, "search", lookup):
        result, _ = submit(svc, session)
    assert result == "finalised"
    lookup.assert_not_called()
    assert submitted.farmer_id == GOOD


def test_submit_with_a_fan_on_two_active_farmers_is_refused_and_names_them():
    svc, session = service([row(None, fayda_fan_id=FAN)], local_ids=[GOOD, "FR-0000000002"])
    lookup = AsyncMock()
    with patch.object(SEARCH, "search", lookup), \
            pytest.raises(G2PRegistryException) as caught:
        submit(svc, session)
    assert GOOD in caught.value.message and "FR-0000000002" in caught.value.message
    lookup.assert_not_called()


def test_the_local_farmer_is_looked_up_among_active_rows_only():
    svc, session = service([row(None, fayda_fan_id=FAN)])
    lookup = Mock(return_value={"farmer_id": GOOD, "fan": FAN})
    gate, local = farmer_is(None, here=True)
    with gate, local, patch.object(SEARCH, "search", lookup):
        submit(svc, session)
    query = str(session.execute.await_args_list[0].args[0])
    assert "record_status" in query and "fayda_fan_id" in query


def test_submit_with_a_fan_the_farmer_registry_does_not_know_is_refused_in_plain_words():
    svc, session = service([row(None, fayda_fan_id=FAN)])
    lookup = Mock(side_effect=intake.FarmerReferenceError("FARMER_REFERENCE_NOT_FOUND"))
    with patch.object(SEARCH, "search", lookup), \
            pytest.raises(G2PRegistryException) as caught:
        submit(svc, session)
    message = caught.value.message  # the worker logs it, so it carries no FAN
    assert "No farmer with these IDs" in message and FAN not in message and "FIN" not in message


def test_submit_with_a_12_digit_number_is_refused_without_asking_the_farmer_registry():
    svc, session = service([row(None, fayda_fan_id="123456789012")])
    lookup = Mock()
    with patch.object(SEARCH, "search", lookup), \
            pytest.raises(G2PRegistryException) as caught:
        submit(svc, session)
    assert "Fayda Alias Number (FAN)" in caught.value.message and "FIN" not in caught.value.message
    lookup.assert_not_called()


def farmer_is(held, here):
    return (patch.object(intake, "farmer_gate", AsyncMock(return_value=held)),
            patch.object(intake, "local_farmer", AsyncMock(return_value=("", "") if here else None)))


def test_submit_goes_through_while_the_farmer_is_still_to_be_added():
    svc, session = service([row()])
    gate, local = farmer_is("asked for", here=False)
    with gate as asked, local:
        result, _ = submit(svc, session)
    assert result == "finalised"
    asked.assert_awaited_once()


def test_submit_stops_on_a_fan_that_is_not_the_farmers():
    svc, session = service([row()])
    gate, local = farmer_is("The FAN entered does not belong", here=True)
    with gate, local, pytest.raises(G2PRegistryException) as caught:
        submit(svc, session)
    assert "does not belong" in caught.value.message


def test_submit_stops_on_a_fan_the_farmer_registry_says_is_not_the_farmers_while_the_farmer_is_not_here():
    svc, session = service([row(fayda_fan_id="1234567890123456")])
    gate, local = farmer_is("asked for", here=False)
    mismatch = AsyncMock(return_value="The Farmer ID and FAN belong to different farmers")
    with gate, local, patch.object(intake, "registry_identity_problem", mismatch), \
            pytest.raises(G2PRegistryException) as caught:
        submit(svc, session)
    assert "different farmers" in caught.value.message
    mismatch.assert_awaited_once_with(GOOD, "1234567890123456")


def test_submit_goes_through_when_the_farmer_registry_has_no_complaint_about_the_fan():
    svc, session = service([row(fayda_fan_id="1234567890123456")])
    gate, local = farmer_is("asked for", here=False)
    with gate, local, patch.object(intake, "registry_identity_problem", AsyncMock(return_value=None)):
        result, _ = submit(svc, session)
    assert result == "finalised"


def test_the_farmer_registry_is_not_asked_again_when_the_farmer_is_here_and_the_gate_is_open():
    svc, session = service([row(fayda_fan_id="1234567890123456")])
    ask = AsyncMock()
    with patch.object(intake, "farmer_gate", AsyncMock(return_value=None)), \
            patch.object(intake, "registry_identity_problem", ask):
        result, _ = submit(svc, session)
    assert result == "finalised"
    ask.assert_not_awaited()


def approve(svc, session):
    with patch.object(intake.G2PIntakeFormDataService, "approve_submission_with_session",
                      AsyncMock(return_value="approved")) as platform:
        return run(svc.approve_submission_with_session("s", session)), platform


def test_approval_is_refused_until_the_farmer_is_added():
    svc, session = service([row()])
    with patch.object(intake, "farmer_gate", AsyncMock(return_value="The farmer is not here yet")):
        with pytest.raises(G2PRegistryException) as caught:
            approve(svc, session)
    assert caught.value.message == "The farmer is not here yet"


@pytest.mark.parametrize("mnemonic", ["CropSown", "Planning"])
def test_approval_goes_through_for_a_farmer_that_is_here_and_for_other_registers(mnemonic):
    svc, session = service([row()], mnemonic=mnemonic)
    with patch.object(intake, "farmer_gate", AsyncMock(return_value=None)):
        assert approve(svc, session)[0] == "approved"


def test_submit_goes_through_when_the_farmer_gate_lets_it():
    svc, session = service([row()])
    with patch.object(intake, "farmer_gate", AsyncMock(return_value=None)) as gate:
        result, platform = submit(svc, session)
    assert result == "finalised"
    gate.assert_awaited_once()
    platform.assert_awaited_once()


def test_validate_of_one_good_row_is_valid():
    svc, session = service([row()])
    result = validate(svc, session)
    assert result.is_valid and result.issues == []


def test_another_register_is_skipped_and_never_looked_up():
    svc, session = service([], mnemonic="Planning")
    with patch.object(intake, "farmer_gate", AsyncMock()) as ask:
        result, platform = submit(svc, session)
        assert result == "finalised"
        assert validate(svc, session).is_valid
    ask.assert_not_awaited()
    session.execute.assert_not_awaited()


@pytest.mark.parametrize("entered, kept", [(None, "Abebe Kebede"), ("", "Abebe Kebede"), ("Typed Name", "Typed Name")])
def test_approval_fills_a_blank_farmer_name_from_the_farmer_register(entered, kept):
    crop = row(farmer_name=entered)
    svc, session = service([crop])
    with patch.object(intake, "farmer_gate", AsyncMock(return_value=None)):
        approve(svc, session)
    assert crop.farmer_name == kept


@pytest.mark.parametrize("entered, kept", [(None, "Abebe Kebede"), ("", "Abebe Kebede"), ("Typed Name", "Typed Name")])
def test_submit_fills_a_blank_farmer_name_so_the_cards_show_it(entered, kept):
    """The intake list and the approval task read the record name when the intake is submitted."""
    crop = row(farmer_name=entered)
    svc, session = service([crop])
    with patch.object(intake, "farmer_gate", AsyncMock(return_value=None)):
        submit(svc, session)
    assert crop.farmer_name == kept


def test_local_farmer_distinguishes_active_inactive_and_missing():
    from sqlalchemy import String
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
    from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

    models = importlib.import_module(PACKAGE + ".register_domain.models")

    class Base(DeclarativeBase):
        pass

    class Farmer(Base):
        __tablename__ = "farmers"
        internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
        functional_record_id: Mapped[str] = mapped_column(String, nullable=True)
        fayda_fan_id: Mapped[str] = mapped_column(String, nullable=True)
        record_status: Mapped[str] = mapped_column(String)

    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite://")
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        sessions = async_sessionmaker(engine, expire_on_commit=False)
        async with sessions.begin() as db:
            db.add_all([
                Farmer(internal_record_id="1", functional_record_id="FR-0000000001", fayda_fan_id="fan1", record_status="ACTIVE"),
                Farmer(internal_record_id="2", functional_record_id="FR-0000000002", fayda_fan_id="fan2", record_status="INACTIVE"),
                Farmer(internal_record_id="3", functional_record_id="FR-0000000003", fayda_fan_id=None, record_status="ARCHIVED"),
            ])
        with patch.object(models, "G2PRegisterFarmer", Farmer):
            async with sessions() as db:
                active = await intake.local_farmer(db, "FR-0000000001")
                inactive = await intake.local_farmer(db, "FR-0000000002")
                archived = await intake.local_farmer(db, "FR-0000000003")
                missing = await intake.local_farmer(db, "FR-0000000099")
        await engine.dispose()
        return tuple(active), tuple(inactive), archived, missing

    active, inactive, archived, missing = run(exercise())
    assert active == ("fan1", "ACTIVE")
    assert inactive == ("fan2", "INACTIVE")
    assert archived is None and missing is None


def test_submit_refuses_an_inactive_local_farmer_without_asking_for_it():
    svc, session = service([row(fayda_fan_id="1234567890123456")])
    local = AsyncMock(return_value=("1234567890123456", "INACTIVE"))
    ask = AsyncMock()
    registry = AsyncMock()
    with patch.object(intake, "local_farmer", local), patch.object(intake, "request_farmer", ask), \
            patch.object(intake, "registry_identity_problem", registry), \
            patch.object(intake, "fetching_enabled", return_value=True), \
            pytest.raises(G2PRegistryException) as caught:
        submit(svc, session)
    assert GOOD in caught.value.message and "inactive in the Farmer Registry" in caught.value.message
    ask.assert_not_awaited()
    registry.assert_not_awaited()


def test_submit_refuses_a_missing_farmer_who_is_inactive_in_farmer_registry_without_asking_for_it():
    svc, session = service([row(fayda_fan_id="1234567890123456")])
    ask = AsyncMock()
    lookup = Mock(side_effect=intake.FarmerReferenceError("FARMER_REFERENCE_SOURCE_INACTIVE"))
    with patch.object(intake, "local_farmer", AsyncMock(return_value=None)), \
            patch.object(intake, "request_farmer", ask), \
            patch.object(SEARCH, "search", lookup), \
            patch.object(intake, "fetching_enabled", return_value=True), \
            pytest.raises(G2PRegistryException) as caught:
        submit(svc, session)
    assert GOOD in caught.value.message and "inactive in the Farmer Registry" in caught.value.message
    ask.assert_not_awaited()


@pytest.mark.parametrize("fan", [None, "1234567890123456"], ids=["Farmer ID only", "with a FAN"])
@pytest.mark.parametrize("answer, stopped", [
    ("FARMER_REFERENCE_SOURCE_INACTIVE", True),
    ("FARMER_REFERENCE_NOT_FOUND", False),
    ("FARMER_REFERENCE_SOURCE_NOT_APPROVED", False),
    ("FARMER_REFERENCE_LOOKUP_UNAVAILABLE", False),
])
def test_submit_of_a_farmer_not_here_yet_by_the_farmer_registry_answer(answer, stopped, fan):
    """Only an inactive Farmer stops Submit; any other answer, or none, is left to the approval check. A refusal
    comes before the platform's submit, so the saved draft stays as typed."""
    svc, session = service([row(fayda_fan_id=fan)])
    ask = AsyncMock(return_value=True)
    with patch.object(intake, "local_farmer", AsyncMock(return_value=None)), \
            patch.object(intake, "request_farmer", ask), patch.object(intake, "fetching_enabled", return_value=True), \
            patch.object(SEARCH, "search", Mock(side_effect=intake.FarmerReferenceError(answer))), \
            patch.object(intake.G2PIntakeFormDataService, "finalize_submission_with_session",
                         AsyncMock(return_value="finalised")) as platform:
        submitting = svc.finalize_submission_with_session("s", session, bearer_token="t")
        if stopped:
            with pytest.raises(G2PRegistryException) as caught:
                run(submitting)
            assert caught.value.message == intake.explain(answer, {"farmer_id": GOOD})
        else:
            assert run(submitting) == "finalised"
    assert platform.await_count == ask.await_count == (0 if stopped else 1)


def test_submit_goes_through_when_the_farmer_registry_is_too_slow_to_answer():
    svc, session = service([row()])
    slow = Mock(side_effect=httpx.ReadTimeout("timed out"))
    config = SimpleNamespace(dci_url="http://farmer-registry.invalid/search")
    ask = AsyncMock(return_value=True)
    with patch.object(intake, "local_farmer", AsyncMock(return_value=None)), \
            patch.object(intake, "request_farmer", ask), patch.object(intake, "fetching_enabled", return_value=True), \
            patch(SEARCH.__module__ + ".search_config", return_value=config), \
            patch.object(SEARCH, "build_request", return_value={}), patch.object(httpx.Client, "stream", slow):
        result, _ = submit(svc, session)
    assert result == "finalised"
    slow.assert_called_once()
    ask.assert_awaited_once_with(GOOD)


def _real_gate_service(crop_row):
    svc = object.__new__(intake.CropIntakeService)
    svc._get_submission_or_error = AsyncMock(return_value=SimpleNamespace(register_id="r", form_id="f"))
    svc._get_register_definition = AsyncMock(return_value=SimpleNamespace(register_mnemonic="CropSown"))
    svc._get_form_sections = AsyncMock(return_value=[SimpleNamespace(section_mnemonic="cs_intake_season")])
    svc.ensure_form_complete = AsyncMock()
    rows = Rows([crop_row])
    result = SimpleNamespace(first=lambda: None, scalars=lambda: rows)
    session = SimpleNamespace(execute=AsyncMock(return_value=result), flush=AsyncMock())
    return svc, session


@pytest.mark.parametrize("answers", [
    [{"farmer_id": "FR-0000000002", "fan": FAN}],
    [intake.FarmerReferenceError("FARMER_REFERENCE_NOT_FOUND"),
     {"farmer_id": GOOD, "fan": "9999999999999999"}],
], ids=["fan on another farmer", "farmer has another fan"])
def test_submit_and_approval_with_real_farmer_gate_refuse_wrong_pair(answers):
    with patch.object(intake, "local_farmer", AsyncMock(return_value=(None, "ACTIVE"))), \
            patch.object(intake, "fetching_enabled", return_value=True), \
            patch.object(intake, "request_farmer", AsyncMock()) as ask, \
            patch.object(SEARCH, "search", Mock(side_effect=list(answers))):
        svc, session = _real_gate_service(row(fayda_fan_id=FAN))
        with pytest.raises(G2PRegistryException) as caught:
            submit(svc, session)
        assert f"does not belong to farmer {GOOD}" in caught.value.message
        assert FAN not in caught.value.message and "FR-0000000002" not in caught.value.message
        assert "9999999999999999" not in caught.value.message
        ask.assert_not_awaited()
    with patch.object(intake, "local_farmer", AsyncMock(return_value=(None, "ACTIVE"))), \
            patch.object(intake, "fetching_enabled", return_value=True), \
            patch.object(SEARCH, "search", Mock(side_effect=list(answers))):
        svc, session = _real_gate_service(row(fayda_fan_id=FAN))
        with pytest.raises(G2PRegistryException) as caught:
            approve(svc, session)
        assert f"does not belong to farmer {GOOD}" in caught.value.message


def test_submit_lets_unreachable_registry_through_and_approval_holds_with_real_farmer_gate():
    unavailable = intake.FarmerReferenceError("FARMER_REFERENCE_LOOKUP_UNAVAILABLE")
    with patch.object(intake, "local_farmer", AsyncMock(return_value=(None, "ACTIVE"))), \
            patch.object(intake, "fetching_enabled", return_value=True), \
            patch.object(intake, "request_farmer", AsyncMock()) as ask, \
            patch.object(SEARCH, "search", Mock(side_effect=unavailable)):
        svc, session = _real_gate_service(row(fayda_fan_id=FAN))
        result, platform = submit(svc, session)
        assert result == "finalised"
        platform.assert_awaited_once()
        ask.assert_not_awaited()
    with patch.object(intake, "local_farmer", AsyncMock(return_value=(None, "ACTIVE"))), \
            patch.object(intake, "fetching_enabled", return_value=True), \
            patch.object(SEARCH, "search", Mock(side_effect=unavailable)):
        svc, session = _real_gate_service(row(fayda_fan_id=FAN))
        held = run(svc.approval_hold("s", session))
        assert held and "could not be reached" in held and FAN not in held


def test_approval_goes_through_when_registry_becomes_unreachable_after_click():
    unavailable = intake.FarmerReferenceError("FARMER_REFERENCE_LOOKUP_UNAVAILABLE")
    with patch.object(intake, "local_farmer", AsyncMock(return_value=(None, "ACTIVE"))), \
            patch.object(intake, "fetching_enabled", return_value=True), \
            patch.object(SEARCH, "search", Mock(side_effect=[
                {"farmer_id": GOOD, "fan": FAN},
                unavailable,
            ])):
        svc, session = _real_gate_service(row(fayda_fan_id=FAN))
        assert run(svc.approval_hold("s", session)) is None
        result, platform = approve(svc, session)
        assert result == "approved"
        platform.assert_awaited_once()


def test_approval_refuses_wrong_pair_at_second_check_even_after_click_passed():
    with patch.object(intake, "local_farmer", AsyncMock(return_value=(None, "ACTIVE"))), \
            patch.object(intake, "fetching_enabled", return_value=True), \
            patch.object(SEARCH, "search", Mock(side_effect=[
                {"farmer_id": GOOD, "fan": FAN},
                {"farmer_id": "FR-0000000002", "fan": FAN},
            ])):
        svc, session = _real_gate_service(row(fayda_fan_id=FAN))
        assert run(svc.approval_hold("s", session)) is None
        with pytest.raises(G2PRegistryException) as caught:
            approve(svc, session)
        assert f"does not belong to farmer {GOOD}" in caught.value.message
        assert FAN not in caught.value.message and "FR-0000000002" not in caught.value.message


def test_approval_hold_holds_when_registry_is_unreachable_at_click():
    unavailable = intake.FarmerReferenceError("FARMER_REFERENCE_LOOKUP_UNAVAILABLE")
    with patch.object(intake, "local_farmer", AsyncMock(return_value=(None, "ACTIVE"))), \
            patch.object(intake, "fetching_enabled", return_value=True), \
            patch.object(SEARCH, "search", Mock(side_effect=unavailable)):
        svc, session = _real_gate_service(row(fayda_fan_id=FAN))
        held = run(svc.approval_hold("s", session))
        assert held and "could not be reached" in held and FAN not in held


def test_approval_still_holds_farmer_not_in_crop_at_second_check():
    with patch.object(intake, "local_farmer", AsyncMock(return_value=None)), \
            patch.object(intake, "fetching_enabled", return_value=True), \
            patch.object(intake, "request_farmer", AsyncMock()) as ask, \
            patch.object(SEARCH, "search", Mock()) as search:
        svc, session = _real_gate_service(row(fayda_fan_id=FAN))
        with pytest.raises(G2PRegistryException) as caught:
            approve(svc, session)
        assert f"The farmer {GOOD} is being added from the Farmer Registry" in caught.value.message
        ask.assert_not_awaited()
        search.assert_not_called()


def test_submit_of_an_unknown_farmer_asks_for_it_once_and_goes_through():
    svc, session = service([row()])
    ask = AsyncMock(return_value=True)
    with patch.object(intake, "local_farmer", AsyncMock(return_value=None)), \
            patch.object(intake, "request_farmer", ask), patch.object(intake, "fetching_enabled", return_value=True):
        result, _ = submit(svc, session)
    assert result == "finalised"
    ask.assert_awaited_once_with(GOOD)
