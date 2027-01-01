"""Lists and exports hide part of a farmer's names, IDs and phone numbers."""
import asyncio
import csv
import importlib
import importlib.util
import shutil
import sys
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest
from openg2p_registry_cropsown_extension.personal_data import (
    FIELDS, MaskedExportRow, load_fields, mask_export_field, mask_field, mask_id, mask_ids_in, mask_list_row, mask_name,
    mask_task)


@pytest.mark.parametrize("value, shown", [
    ("FR-9000000001", "FR-90000*****"), ("+251911000000", "+251911******"),
    ("1234567890123456", "12345678********"), ("", ""), ("FR-90000*****", "FR-90000*****"),
])
def test_an_id_shows_the_first_half_of_its_digits(value, shown):
    assert mask_id(value) == shown


@pytest.mark.parametrize("value, shown", [
    ("Abebe Kebede Alemu FR-9000000001", "Abebe **** FR-90000*****"), ("Abebe", "Abebe"),
    ("አበበ ከበደ", "አበበ ****"), ("FR-9000000001", "FR-90000*****"), ("Abebe ****", "Abebe ****"),
])
def test_a_name_shows_its_first_word(value, shown):
    assert mask_name(value) == shown


@pytest.mark.parametrize("value", [
    "REG/S1/2026/00001", "2026DEC01-452086", "2026-12-28T10:00:00", "MAIZE MEHER 2.5", "12.123456789",
    "630640a5-8300-4e23-b1f3-161065034123",
])
def test_other_numbers_stay(value):
    assert mask_ids_in(value) == value


def test_fields_of_a_payload():
    shown = mask_field("change_payload", [{
        "farmer_id": "FR-9000000001", "last_name": "Kebede", "first_name": "Abebe", "email": "abebe@example.com",
        "phones": [{"phone_no": "0911000000"}], "planned_area": 2.5, "search_text": "abebe kebede"}])
    assert shown == [{
        "farmer_id": "FR-90000*****", "last_name": "****", "first_name": "Abebe", "email": "a****@example.com",
        "phones": [{"phone_no": "09110*****"}], "planned_area": 2.5, "search_text": "****"}]


def _kebele_codes():
    with open(Path(__file__).parents[2] / "odk/media/mds/kebele.csv", encoding="utf-8-sig", newline="") as handle:
        return [row["name"] for row in csv.DictReader(handle)]


@pytest.mark.parametrize("mask", [mask_field, mask_export_field])
def test_every_kebele_code_stays_whole(mask):
    codes = _kebele_codes()
    assert "100101101001" in codes
    assert [code for code in codes if mask("kebele", code) != code] == []


@pytest.mark.parametrize("mask", [mask_field, mask_export_field])
def test_a_place_in_a_payload_stays_whole_beside_a_hidden_id(mask):
    place = {"kebele": "100101101001", "kebele_name": "Zenabener (100104888003)", "geo_code_hierarchy_json": {
        "hierarchy": [{"level_mnemonic": "KEBELE", "level_value_id": "100101101001"}]}}
    assert mask("change_payload", [{**place, "fayda_fin": "100101101001", "note": "100101101001"}]) == [
        {**place, "fayda_fin": "100101******", "note": "100101******"}]


def test_every_kebele_column_keeps_its_code():
    pytest.importorskip("openg2p_registry_core")
    from openg2p_registry_cropsown_extension.register_domain import models

    columns = {column.name for model in vars(models).values() if hasattr(model, "__table__")
               for column in model.__table__.columns if "kebele" in column.name}
    assert {"kebele", "other_kebele", "cluster_kebele"} <= columns
    assert [name for name in sorted(columns) if mask_field(name, "100101101001") != "100101101001"
            or mask_export_field(name, "100101101001") != "100101101001"] == []


def test_an_approval_task():
    task = {"artifact_id": "a", "search_text": "Abebe Kebede FR-9000000001",
            "context": {"register_mnemonic": "Farmer", "record_name": "Abebe Kebede FR-9000000001"}}
    assert mask_task(task) == {"artifact_id": "a", "search_text": "****", "context": {
        "register_mnemonic": "Farmer", "record_name": "Abebe **** FR-90000*****"}}
    assert task["context"]["record_name"] == "Abebe Kebede FR-9000000001"


def test_the_approval_task_list_is_masked(monkeypatch):
    pytest.importorskip("openg2p_registry_core")
    from openg2p_registry_cropsown_extension import awe_proxy

    async def tasks(self, payload, *, bearer_token):
        return {"total": 1, "items": [{"artifact_id": "a", "context": {
            "register_mnemonic": "Farmer", "record_name": "Abebe Kebede FR-9000000001"}}]}

    monkeypatch.setattr(awe_proxy.ScopedAweTasksMixin, "list_my_tasks", tasks)
    service = object.__new__(awe_proxy.ScopedAweProxyControllerService)
    assert asyncio.run(service.list_my_tasks(None, bearer_token="t")) == {"total": 1, "items": [{
        "artifact_id": "a", "context": {"register_mnemonic": "Farmer", "record_name": "Abebe **** FR-90000*****"}}]}


@pytest.mark.parametrize("name, value, shown", [
    ("disabled", False, "****"), ("disability_type", "VISUAL", "****"), ("disability_severity", None, None),
    ("latitude", 6.512345, "****"), ("crop_longitude", "38.75", "****"), ("plus_code", "6GXG+22", "****"),
    ("gps_coordinate", "6.5,38.7", "****"), ("kebele", "Bensa 01", "Bensa 01"), ("region_id", "ET16", "ET16"),
    ("date_of_birth", date(1988, 4, 20), "1988"), ("birth_date_ec", "12/08/1980", "1980"),
    ("birth_date_ec", "unknown", "****"), ("farmer_id", "FR-9000000001", "FR-90000*****"),
    ("cluster_details", [{"latitude": 6.5, "area": 2}], [{"latitude": "****", "area": 2}]),
])
def test_an_export_hides_health_place_and_birthday(name, value, shown):
    assert mask_export_field(name, value) == shown


def test_an_export_row_and_its_source():
    record = SimpleNamespace(record_name="Abebe Kebede", functional_record_id="FR-9000000001",
                             da_mobile_number="0911000000", land_area=2.5, internal_record_id="id-1")
    row = MaskedExportRow(record, "Farmer")
    assert (row.record_name, row.functional_record_id, row.da_mobile_number, row.land_area, row.internal_record_id) == (
        "Abebe ****", "FR-90000*****", "09110*****", 2.5, "id-1")
    assert record.record_name == "Abebe Kebede"
    assert getattr(row, "no_such_column", None) is None


def test_only_fields_to_mask_are_listed():
    assert [name for name, rules in FIELDS.items() if set(rules.values()) == {"show"}] == []


def test_a_field_named_twice_takes_the_last_rule():
    same = '"a": {"list": "id", "export": "id"}'
    assert load_fields(f"{{{same}, {same}}}") == {"a": {"list": "id", "export": "id"}}
    assert load_fields(f'{{{same}, "a": {{"list": "hide", "export": "show"}}}}') == {
        "a": {"list": "hide", "export": "show"}}


def test_a_misspelled_or_unknown_field_is_ignored(monkeypatch):
    monkeypatch.setitem(FIELDS, "adress_line_1", {"list": "hide", "export": "hide"})
    row = MaskedExportRow(SimpleNamespace(address_line_1="Bensa", farmer_id="FR-9000000001"), "Farmer")
    assert (row.address_line_1, row.farmer_id) == ("Bensa", "FR-90000*****")


def test_a_misspelled_rule_hides_the_value():
    assert load_fields('{"a": {"list": "hiden", "export": "id"}}') == {"a": {"list": "hide", "export": "id"}}


@pytest.mark.parametrize("text", [None, "", '{"farmer_id": {"list": "id", "export": "id"}'])
def test_a_missing_or_broken_file_stops_the_service(tmp_path, text):
    code = shutil.copy(Path(__file__).parents[1] / "src/openg2p_registry_cropsown_extension/personal_data.py", tmp_path)
    if text is not None:
        (tmp_path / "personal_data_fields.json").write_text(text, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("personal_data_copy", code)
    with pytest.raises((FileNotFoundError, ValueError)):
        spec.loader.exec_module(importlib.util.module_from_spec(spec))


def test_a_phone_number_is_hidden_however_it_is_written():
    assert mask_field("phones", [{"phone_number": "0911-000-000", "is_primary": True}]) == [
        {"phone_number": "0911-0**-***", "is_primary": True}]


def _result():
    from openg2p_registry_core.schemas.register_payload import DisplayField, SearchResultData
    return SearchResultData(
        internal_record_id="id-1", functional_record_id="FR-9000000001", record_name="Abebe Kebede FR-9000000001",
        display_fields=[DisplayField(field_name="farmer_id", value="FR-9000000001", order=1),
                        DisplayField(field_name="gender", value="MALE", order=2)])


def test_a_search_result():
    pytest.importorskip("openg2p_registry_core")
    full = _result()
    row = mask_list_row(full, "Farmer")
    assert (row.internal_record_id, row.functional_record_id, row.record_name) == (
        "id-1", "FR-90000*****", "Abebe **** FR-90000*****")
    assert [field.value for field in row.display_fields] == ["FR-90000*****", "MALE"]
    assert full.functional_record_id == "FR-9000000001"


def _da_app_finds(row, farmer_id):
    """How oan_da_app_services picks a farmer's rows (crop_registry/http.py, _row_matches_farmer)."""
    values = [row.record_name, row.functional_record_id, row.link_internal_record_id]
    return farmer_id in values + [field.value for field in row.display_fields or []]


def _search(search_text, name="search_in_a_register"):
    """The rows of a masked list of Crop sown records, whose record name is the Farmer ID."""
    from openg2p_registry_core.schemas.register_payload import DisplayField, SearchResultData
    from openg2p_registry_cropsown_extension.personal_data_masking import _masked_list

    async def search(self, request, data_policies=None):
        return [SearchResultData(
            internal_record_id=f"id-{farmer_id}", functional_record_id=farmer_id, record_name=farmer_id,
            foundational_id="1234567890123456", display_fields=[
                DisplayField(field_name="farmer_name", value="Abebe Kebede", order=1),
                DisplayField(field_name="farmer_id", value=farmer_id, order=2),
                DisplayField(field_name="fayda_fan_id", value="1234567890123456", order=3),
                DisplayField(field_name="kebele", value="100101101001", order=4)],
        ) for farmer_id in ("FR-427495614351", "FR-427495614352")], 2, 1

    request = SimpleNamespace(request_body=SimpleNamespace(
        request_payload=SimpleNamespace(register_id="6b06a95a-9a6c-5a33-a33d-c1625716c59c"),
        pagination_request=SimpleNamespace(search_text=search_text)))
    return asyncio.run(_masked_list(search)(None, request))[0]


def test_the_da_app_finds_a_farmers_crop_records_by_farmer_id():
    pytest.importorskip("openg2p_registry_core")
    mine, other = _search("FR-427495614351")
    assert _da_app_finds(mine, "FR-427495614351") and not _da_app_finds(other, "FR-427495614351")
    assert (mine.record_name, mine.functional_record_id, mine.foundational_id) == (
        "FR-427495614351", "FR-427495614351", "12345678********")
    assert [field.value for field in mine.display_fields] == [
        "Abebe ****", "FR-427495614351", "12345678********", "100101101001"]
    assert (other.record_name, other.functional_record_id) == ("FR-427495******", "FR-427495******")


@pytest.mark.parametrize("search_text", [None, "", "FR-", "FR-42749561435", "427495614351", "1234567890123456", "Abebe Kebede"])
def test_any_other_search_shows_no_full_id(search_text):
    pytest.importorskip("openg2p_registry_core")
    for row in _search(search_text):
        assert (row.record_name, row.functional_record_id, row.foundational_id) == (
            "FR-427495******", "FR-427495******", "12345678********")
        assert [field.value for field in row.display_fields] == [
            "Abebe ****", "FR-427495******", "12345678********", "100101101001"]


def test_every_list_of_the_staff_api_is_masked():
    pytest.importorskip("openg2p_registry_core")
    from openg2p_registry_core import controller_services
    from openg2p_registry_cropsown_extension import personal_data_masking as masking

    masking.install()
    masking.install()
    for service, methods in masking.LISTS.items():
        for name in methods:
            method = getattr(getattr(controller_services, service), name)
            assert method.masks_personal_data and not hasattr(method.__wrapped__, "masks_personal_data")


def test_a_list_answer_keeps_its_paging():
    pytest.importorskip("openg2p_registry_core")
    from openg2p_registry_cropsown_extension.personal_data_masking import _masked_list

    async def search(self, request, data_policies=None):
        return [_result()], 7, 2

    request = SimpleNamespace(request_body=SimpleNamespace(
        request_payload=SimpleNamespace(register_id="fa120001-0000-4000-8000-000000000001")))
    rows, total, pages = asyncio.run(_masked_list(search)(None, request, data_policies=[]))
    assert (rows[0].record_name, total, pages) == ("Abebe **** FR-90000*****", 7, 2)


def test_the_export_file_is_masked(monkeypatch):
    # The worker publishes the extension under this name before it loads its tasks.
    monkeypatch.setitem(sys.modules, "openg2p_registry_extensions",
                        importlib.import_module("openg2p_registry_cropsown_extension"))
    pytest.importorskip("openg2p_registry_celery_worker")
    from openg2p_registry_cropsown_extension.personal_data_masking import install_exports
    from openg2p_registry_cropsown_extension.register_domain.models import G2PRegisterFarmer

    assert install_exports() and install_exports()
    from openg2p_registry_celery_worker.tasks.register_export_worker import RegisterExportWriter
    farmer = SimpleNamespace(register_id="f", register_mnemonic="Farmer")
    writer = RegisterExportWriter(SimpleNamespace(ordered_registers=[farmer]), {"f": G2PRegisterFarmer}, "ZIP_CSV")
    try:
        writer.write_rows("f", [G2PRegisterFarmer(
            internal_record_id="id-1", farmer_id="FR-9000000001", record_name="Abebe Kebede", last_name="Kebede",
            mobile_number="+251911000000", search_text="abebe kebede fr-9000000001", gender="MALE")])
        path, file = writer._csv_files["f"]
        file.flush()
        with open(path, encoding="utf-8", newline="") as handle:
            text = handle.read()
            row = next(csv.DictReader(text.splitlines()))
    finally:
        writer.close()
    assert (row["farmer_id"], row["record_name"], row["mobile_number"], row["search_text"], row["gender"]) == (
        "FR-90000*****", "Abebe ****", "'+251911******", "****", "MALE")
    assert "9000000001" not in text and "ebede" not in text
