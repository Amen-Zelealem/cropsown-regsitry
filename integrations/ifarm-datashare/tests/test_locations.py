import json
import re
from pathlib import Path

from ifarm_datashare.locations import KebeleCodes, build_table
from ifarm_datashare.models import DatashareEvent

ROOT = Path(__file__).resolve().parents[3]
CODES = KebeleCodes({
    "100109888001": ("ET07011004", "ET070110"),
    "030407888001": ("ET03040706", "ET030407"),
})


def _event(**row):
    return DatashareEvent.from_dict({
        "schema": "s", "share_id": "sowing", "moment": "planned", "event_id": "e1",
        "record": {"cs_sowing_details": [row]},
    })


def _translate(**row):
    event, changes = CODES.translate(_event(**row))
    return event.record["cs_sowing_details"][0], changes


def test_plot_and_cluster_kebeles_are_translated_and_a_leading_zero_restored():
    row, changes = _translate(
        kebele="100109888001", woreda="ET070110",
        cluster_kebele="30407888001", cluster_woreda="ET030407",
    )
    assert (row["kebele"], row["cluster_kebele"]) == ("ET07011004", "ET03040706")
    assert [(c.field, c.original) for c in changes] == [
        ("kebele", "100109888001"), ("cluster_kebele", "30407888001")
    ]


def test_without_a_woreda_the_code_is_still_translated():
    assert _translate(kebele="100109888001", woreda=None)[0]["kebele"] == "ET07011004"


def test_a_kebele_of_another_woreda_or_unknown_is_kept_and_logged(caplog):
    for kebele, woreda in (("100109888001", "ET030407"), ("999999999999", "ET070110")):
        row, changes = _translate(kebele=kebele, woreda=woreda)
        assert row["kebele"] == kebele and changes == []
    assert "belongs_to_woreda_ET070110_not_ET030407" in caplog.text
    assert "unknown_code" in caplog.text


def test_pack_codes_names_and_empty_values_are_left_alone(caplog):
    for kebele in ("ET07011004", "Luke", "1234", "", None):
        assert _translate(kebele=kebele, woreda="ET070110")[1] == []
    assert caplog.text == ""


def test_table_is_built_from_the_pack_files(tmp_path):
    id_map = ("source_id,pack_id,level,change\n"
              "kebele-ET100109888001,ET07011004,kebele,reminted\n"
              "woreda-ET100109,ET070110,woreda,reminted\n")
    values = json.dumps([{"level_value_id": "ET07011004", "level_id": "l4",
                          "parent_level_value_id": "ET070110"}])
    assert build_table(id_map, values) == [("100109888001", "ET07011004", "ET070110")]
    path = tmp_path / "k.csv"
    path.write_text("old_code,code,woreda\n100109888001,ET07011004,ET070110\n", encoding="utf-8")
    assert KebeleCodes.load(path).table == {"100109888001": ("ET07011004", "ET070110")}


def test_image_pins_the_same_data_commit_as_db_seed():
    pins = {
        re.search(r"^ARG OPENG2P_DATA_REF=(\w+)$", (ROOT / "docker" / name / "Dockerfile").read_text(
            encoding="utf-8"), re.M).group(1)
        for name in ("db-seed", "ifarm-datashare")
    }
    assert len(pins) == 1
