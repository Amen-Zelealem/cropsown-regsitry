"""iFarm's places become Crop Sown's kebele codes in the enricher, from the table the Celery image builds."""
import csv
import importlib.util
import json
import re
from pathlib import Path

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_cropsown_extension.ingestion_pipeline.enricher_services import ifarm_codes  # noqa: E402
from openg2p_registry_cropsown_extension.ingestion_pipeline.enricher_services.ifarm_codes import (  # noqa: E402
    KebeleCodes,
    translate,
)

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("build_ifarm_kebele_codes", ROOT / "docker/celery/build_ifarm_kebele_codes.py")
builder = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(builder)
COLUMNS, build_table = builder.COLUMNS, builder.build_table
# Pinned pack (openg2p-data #97) and the one before it, for the kebeles of the tests.
VALUES = [
    {"level_value_id": "ET01", "level_id": "l1", "parent_level_value_id": "ET"},
    {"level_value_id": "ET0102", "level_id": "l2", "parent_level_value_id": "ET01"},
    {"level_value_id": "10201", "level_id": "l3", "parent_level_value_id": "ET0102"},
    {"level_value_id": "10201101001", "level_id": "l4", "parent_level_value_id": "10201"},
    {"level_value_id": "ET10", "level_id": "l1", "parent_level_value_id": "ET"},
    {"level_value_id": "ET1001", "level_id": "l2", "parent_level_value_id": "ET10"},
    {"level_value_id": "100109", "level_id": "l3", "parent_level_value_id": "ET1001"},
    {"level_value_id": "100109888001", "level_id": "l4", "parent_level_value_id": "100109"},
    {"level_value_id": "01010496_pula_new", "level_id": "l4", "parent_level_value_id": "10201"},
]
LEGACY_VALUES = [
    {"level_value_id": "ET01", "level_id": "l1", "parent_level_value_id": "ET"},
    {"level_value_id": "ET0102", "level_id": "l2", "parent_level_value_id": "ET01"},
    {"level_value_id": "ET010201", "level_id": "l3", "parent_level_value_id": "ET0102"},
    {"level_value_id": "ET01020101", "level_id": "l4", "parent_level_value_id": "ET010201"},
    {"level_value_id": "ET07", "level_id": "l1", "parent_level_value_id": "ET"},
    {"level_value_id": "ET0701", "level_id": "l2", "parent_level_value_id": "ET07"},
    {"level_value_id": "ET070110", "level_id": "l3", "parent_level_value_id": "ET0701"},
    {"level_value_id": "ET07011004", "level_id": "l4", "parent_level_value_id": "ET070110"},
]
ID_MAP = ("source_id,pack_id,level,change\n"
          "kebele-ET010201101001,ET01020101,kebele,reminted\n"
          "kebele-ET100109888001,ET07011004,kebele,reminted\n"
          "woreda-ET010201,ET010201,woreda,none\n")
TABLE = build_table(ID_MAP, json.dumps(VALUES), json.dumps(LEGACY_VALUES))


@pytest.fixture
def codes(tmp_path):
    path = tmp_path / "kebele_codes.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(TABLE)
    return KebeleCodes.load(path)


def place(codes, **row):
    return translate({"event_id": "e1", "record": {"cs_sowing_details": [row]}}, codes)["record"]["cs_sowing_details"][0]


def test_the_table_holds_each_kebeles_current_place_and_its_legacy_place():
    assert TABLE == [
        ("010201101001", "10201101001", "10201", "ET0102", "ET01", "ET010201", "ET0102", "ET01"),
        ("100109888001", "100109888001", "100109", "ET1001", "ET10", "ET070110", "ET0701", "ET07"),
    ]


def test_a_legacy_place_moves_whole_to_the_current_one(codes):
    row = place(codes, kebele="010201101001", woreda="ET010201", zone="ET0102", region="ET01")
    assert (row["kebele"], row["woreda"], row["zone"], row["region"]) == ("10201101001", "10201", "ET0102", "ET01")
    row = place(codes, cluster_kebele="100109888001", cluster_woreda="ET070110", cluster_zone="ET0701",
                cluster_region="ET07")
    assert (row["cluster_kebele"], row["cluster_woreda"], row["cluster_zone"], row["cluster_region"]) == (
        "100109888001", "100109", "ET1001", "ET10")


def test_current_codes_are_kept_and_translating_twice_changes_nothing(codes):
    sent = dict(kebele="010201101001", woreda="ET010201", zone="ET0102", region="ET01")
    once = place(codes, **sent)
    assert place(codes, **once) == once
    assert place(codes, kebele="10201101001", woreda="10201", region="ET01") == dict(
        kebele="10201101001", woreda="10201", region="ET01")


def test_without_a_woreda_the_kebele_is_still_translated(codes):
    assert place(codes, kebele="010201101001", woreda=None) == {"kebele": "10201101001", "woreda": None}


def test_a_place_that_mixes_catalogues_or_names_another_is_kept_and_logged(codes, caplog):
    for sent in (
        dict(kebele="010201101001", woreda="ET010201", zone="ET0103"),
        dict(kebele="010201101001", woreda="ET010201", region="ET10"),
        dict(kebele="100109888001", woreda="10201"),
        dict(kebele="100109888001", woreda="100109", zone="ET0701"),
        dict(kebele="999999999999", woreda="10201"),
    ):
        assert place(codes, **sent) == sent
    assert caplog.text.count("iFarm kebele not translated event_id=e1") == 5


def test_pack_codes_names_and_empty_values_are_left_alone(codes, caplog):
    for kebele in ("ET07011004", "Luke", "1234", "", None):
        assert place(codes, kebele=kebele, woreda="10201") == {"kebele": kebele, "woreda": "10201"}
    assert caplog.text == ""


def test_a_pin_before_97_uses_the_id_maps_pack_ids():
    assert build_table(ID_MAP, json.dumps(LEGACY_VALUES)) == [
        ("010201101001", "ET01020101", "ET010201", "ET0102", "ET01", "", "", ""),
        ("100109888001", "ET07011004", "ET070110", "ET0701", "ET07", "", "", ""),
    ]


def test_the_celery_image_builds_the_table_from_the_pack_db_seed_pins():
    def pin(name, arg="OPENG2P_DATA_REF"):
        text = (ROOT / "docker" / name / "Dockerfile").read_text(encoding="utf-8")
        return re.search(rf"^ARG {arg}=(\w+)$", text, re.M).group(1), text

    seed, _ = pin("db-seed")
    celery, dockerfile = pin("celery")
    assert celery == seed
    assert pin("celery", "OPENG2P_LEGACY_DATA_REF")[0] == "6fd66b59b792980e32121587c33252b9d43275d0"
    assert "build_ifarm_kebele_codes.py" in dockerfile and ifarm_codes.KEBELE_CODES_PATH in dockerfile
