"""Guard: every field name the metadata, templates and reporting views use is a column of the model.

A field name that does not match a column fails silently: the platform saves nothing for a widget bound to a
missing column, a search or filter on it finds nothing, and a reporting view breaks only when it is refreshed in
a cluster. This test reads the files statically, so it needs no database or platform image and runs on every push
in under a second. It is the base the other guard tests (test_search_text.py) read the model from.

The model's columns are read from source with ast, without importing it:
  * the crop sown extension's mixins (register_domain/models/*.py)
  * the platform base classes the registers inherit from (CORE_COLUMNS below)
"""

import ast
import re
import sys
from functools import cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cropsown-extension/tests"))
import seed_rows  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "cropsown-extension/src/openg2p_registry_cropsown_extension"
MODELS = EXT / "register_domain/models"

# The platform base classes' columns (openg2p_registry_core.models, g2p_register.py) at the pinned platform version.
# When scripts/bump-rp-version.sh moves the pin, compare these with the new version's core models and update
# CORE_VERSION. rc.614 and rc.625 have the same core models.
CORE_VERSION = "1.2.2-rc.625"
CORE_COLUMNS = {
    "G2PRegister": {
        "internal_record_id", "functional_record_id", "link_internal_record_id", "link_foundational_id",
        "record_name", "record_image_document_id", "created_by", "created_at", "last_approved_at",
        "last_approved_by", "search_text", "record_status", "record_status_reason"},
    "G2PGeo": {
        "latitude", "longitude", "altitude", "plus_code", "address_line_1", "address_line_2", "postal_code",
        "country_code", "geo_lowest_level_value_id", "geo_code_hierarchy_json"},
}


@cache
def models():
    """{register mnemonic: columns} and {table name: register mnemonic}, read from the model source."""
    mixins, registers, tables = {}, {}, {}
    for path in sorted(MODELS.glob("*.py")):
        for node in ast.parse(path.read_text()).body:
            if not isinstance(node, ast.ClassDef):
                continue
            columns = {s.target.id for s in node.body if isinstance(s, ast.AnnAssign)
                       and isinstance(s.value, ast.Call) and getattr(s.value.func, "id", None) == "mapped_column"}
            bases = [ast.unparse(b) for b in node.bases]
            if not bases:
                mixins[node.name] = columns
            elif node.name.startswith("G2PRegister") and not node.name.startswith("G2PRegisterHistory"):
                mnemonic = node.name.removeprefix("G2PRegister")
                registers[mnemonic] = columns.union(*(CORE_COLUMNS.get(b, mixins.get(b, set())) for b in bases))
                for s in node.body:
                    if isinstance(s, ast.Assign) and getattr(s.targets[0], "id", None) == "__tablename__":
                        tables[s.value.value] = mnemonic
    return registers, tables


def columns(mnemonic):
    return models()[0][mnemonic]


def test_core_columns_follow_the_platform_pin():
    pin = re.search(r"^ARG RP_VERSION=(\S+)$", (ROOT / "docker/staff-api/Dockerfile").read_text(), re.M)
    assert pin and pin.group(1) == CORE_VERSION, "Platform pin moved: re-check CORE_COLUMNS against its core models"


def test_model_source_yields_every_register():
    registers, tables = models()
    definitions = {r["register_mnemonic"] for r in seed_rows.rows("g2p_register_definitions")}
    assert set(registers) == definitions == {
        "Farmer", "CropSown", "Planning", "Cultivation", "Sowing", "Production", "Harvest", "Infestation",
        "Cluster", "CultivationCluster"}
    assert {"g2p_register_farmers", "g2p_register_harvests"} <= set(tables)
    assert {"internal_record_id", "fayda_fan_id", "latitude", "search_text"} <= columns("Farmer")



def test_every_message_type_has_a_seeded_response_template():
    """Without one the Partner API of platform 1.2.2 stores the message and then answers 500: it cannot write the
    date in its reply. File imports come in through the staff portal, which writes its own reply."""
    documents = {row["document_id"]: row for row in seed_rows.rows("g2p_registry_documents")}
    for model in seed_rows.rows("data_models"):
        document_id = model["response_template_document_id"]
        if not model["is_active"] or model["data_model_mnemonic"].startswith("FILE_IMPORT_TO_"):
            continue
        assert document_id in documents, f'{model["data_model_mnemonic"]} references missing document {document_id}'
        document = documents[document_id]
        assert document["bucket"] == "templates"
        assert (EXT / "templates" / document["document_store_id"]).is_file()


# --- the four crop forms -------------------------------------------------------------------------------------------

STAFF = {"da_name", "da_mobile_number", "supervisor_name", "supervisor_mobile_number"}
LAND = ["land_area", "ownership_type", "soil_fertility_type", "region", "zone", "woreda", "kebele", "other_kebele",
        "latitude", "longitude"]
CLUSTER_LAND = ["cluster_region", "cluster_zone", "cluster_woreda", "cluster_kebele", "cluster_latitude",
                "cluster_longitude"]
FORMS = ("planning", "cultivation", "sowing", "harvest")
ROW_SECTIONS = (*FORMS, "cluster", "cultivation_cluster")
# Columns that ask the same under another name: the plan's and the actual one, the stage's own details.
PAIRS = {
    ("planning", "cultivation"): {
        # The twins follow the same paired-form order as their Gregorian source dates.
        "actual_cultivation_date": "planned_date", "actual_cultivation_date_ec": "planned_date_ec",
        "actual_growth_duration_days": "growth_duration_days",
        "actual_crop_area": "planned_area", "actual_yield": "expected_yield", "cultivation_type": "planned_labor",
        "actual_seed_class": "seed_class", "actual_seed_source": "seed_source", "actual_seed_qty": "planned_seed_qty",
        "actual_fertilizer_type": "planned_fertilizer_type", "actual_fertilizer_qty": "planned_fertilizer_qty"},
    ("sowing", "harvest"): {"harvest_date": "sowing_date", "area_harvested": "area_sown",
                            "cluster_area_harvested": "cluster_area_sown"},
}
# Shown in the row window only: a map that fills other columns, and the season of the crop record on a Harvest row.
NOT_STORED = {"crop_map_location"}
DISPLAY_ONLY_TWIN_EXCEPTIONS = {
    "cluster_harvest_date_ec": "The Cluster register has no model or schema field for this separate date twin.",
    "actual_cultivation_date_ec": "The Cultivation register has no schema field for its actual-date twin, so it is display-only.",
}
SEASON_DATE_TWINS = {"start_gc_ec", "end_gc_ec"}
NOT_STORED_IN_HARVEST = {"season", "cluster_season"}


@cache
def sections():
    return seed_rows.sections()  # read once: every call parses all the seed files


def form_columns(name):
    schema = sections()[f"cropsown_{name}_details_section_01"]
    table, = [w for w in seed_rows.widgets(schema) if w.get("widget") == "dialog-table"]
    return {c["column-key"]: c for c in table["widget-data-columns"]}


def test_every_column_of_a_row_form_is_stored_or_a_known_exception():
    registers = {"planning": "Planning", "cultivation": "Cultivation", "sowing": "Sowing", "harvest": "Harvest",
                 "cluster": "Cluster", "cultivation_cluster": "CultivationCluster"}
    for name, mnemonic in registers.items():
        expected = NOT_STORED | (NOT_STORED_IN_HARVEST if name == "harvest" else set())
        if name == "harvest":
            expected |= DISPLAY_ONLY_TWIN_EXCEPTIONS.keys() & {"cluster_harvest_date_ec"}
        if name == "cultivation":
            expected |= DISPLAY_ONLY_TWIN_EXCEPTIONS.keys() & {"actual_cultivation_date_ec"}
        if name in ("planning", "cultivation", "cluster", "cultivation_cluster"):
            expected |= SEASON_DATE_TWINS
        assert set(form_columns(name)) - columns(mnemonic) <= expected, name
    assert not NOT_STORED_IN_HARVEST & columns("Harvest")  # stored now: then the forms can keep the row's own


def test_paired_forms_ask_in_the_same_order():
    for (first, second), renamed in PAIRS.items():
        one, two = list(form_columns(first)), [renamed.get(k, k) for k in form_columns(second)]
        both = set(one) & set(two)
        assert [k for k in one if k in both] == [k for k in two if k in both], (first, second)
        assert {"land_id", "season", "plot_category", "commodity", *LAND} <= both
    extra = [k for k in form_columns("cultivation")
             if PAIRS["planning", "cultivation"].get(k, k) not in form_columns("planning")]
    assert extra == ["is_planning_record_created", "land_prep_method"]


def test_variety_and_crop_life_cycle_sit_beside_the_crop():
    for name in ("planning", "cultivation"):
        keys = list(form_columns(name))
        at = keys.index("crop_category")
        assert keys[at:at + 4] == ["crop_category", "plot_category", "commodity", "seed_variety"], name
    for name in ("sowing", "harvest"):
        keys = list(form_columns(name))
        at = keys.index("season")
        assert keys[at:at + 3] == ["season", "plot_category", "commodity"], name


def test_a_group_of_columns_is_not_split():
    # The row window draws a heading for each run of columns with one group name.
    for name in FORMS:
        groups = [c.get("column-group") for c in form_columns(name).values()]
        runs = [g for i, g in enumerate(groups) if g and (i == 0 or groups[i - 1] != g)]
        assert len(runs) == len(set(runs)), (name, runs)


def test_the_forms_no_longer_ask_for_the_staff():
    for name in ROW_SECTIONS:
        assert not STAFF & set(form_columns(name)), name
    for mnemonic in ("Planning", "Cultivation", "Sowing", "Harvest", "Cluster", "CultivationCluster"):
        assert STAFF <= columns(mnemonic), mnemonic  # old values, ODK and file import keep theirs


def test_only_the_land_id_of_the_land_is_required():
    # No land, no intake; what the Farmer Registry does not know of a land never stops the form.
    for name in (*ROW_SECTIONS, "infestation"):
        found = form_columns(name)
        if name in ("sowing", "harvest"):
            for key, status in (("land_id", "INDEPENDENT"), ("cluster_land_id", "CLUSTERED")):
                condition = {"field": "cluster_status", "operator": "contains", "value": status}
                assert found[key]["widget-data-options"] == {"actions": [
                    {"action": a, "condition": condition} for a in ("show", "require")]}, (name, key)
        else:
            assert found["land_id"]["widget-required"] is True, name
        for key in ("seed_variety", "plot_category", "is_plot_not_registered",
                    *LAND, *CLUSTER_LAND):
            if key in found:
                assert not found[key].get("widget-required"), (name, key)
                assert "'require'" not in str(found[key].get("widget-data-options")), (name, key)


def test_land_fields_are_marked_and_never_typed():
    for name in ROW_SECTIONS:
        found = form_columns(name)
        land = [k for k in (*LAND, *CLUSTER_LAND) if k in found]
        assert land, name
        for key in land:
            assert (found[key].get("oan-fill"), found[key]["widget-readonly"]) == ("land", True), (name, key)
        for key in ("land_id", "cluster_land_id"):
            if key in found:
                assert found[key].get("oan-land-picker") is True, (name, key)


def test_land_fields_show_whatever_the_answer_is():
    # A column the row window hides is not saved, so a Yes row would lose the land it was filled with.
    for name in FORMS:
        for key, column in form_columns(name).items():
            conditions = str(column.get("widget-data-options"))
            if "'show'" in conditions:
                assert "_recorded" not in conditions and "is_planning_record_created" not in conditions, (name, key)


def test_the_marks_of_season_crop_life_cycle_and_registered():
    for name in FORMS:
        found = form_columns(name)
        assert found["season"]["oan-fill"] == "season", name
        assert found["plot_category"]["oan-fill"] == "earlier", name
        assert found["plot_category"]["widget-label"] == "Crop life cycle", name
        for key, code in (("plot_category", "PLOT_CATEGORY"), ("soil_fertility_type", "SOIL_FERTILITY"),
                          ("ownership_type", "LAND_OWNERSHIP_TYPE")):
            assert f"'attribute_id': '{code}'" in str(found[key]["widget-data-source"]), (name, key)
        registered = found["is_plot_not_registered"]
        assert (registered["oan-fill"], registered["widget-readonly"]) == ("registered", True), name
        # The column stores "not registered", so Yes is false.
        assert {o["label"]: o["value"] for o in registered["widget-data-source"]["options"]} == {"Yes": False, "No": True}
    for name in ("planning", "cultivation", "cluster", "cultivation_cluster"):
        found = form_columns(name)
        assert found["season"]["oan-season-dates"]["start"] == "start_gc", name
        assert found["start_gc"]["oan-fill"] == found["end_gc"]["oan-fill"] == "earlier", name
    for key in NOT_STORED_IN_HARVEST:
        assert form_columns("sowing")[key]["oan-fill"] == form_columns("harvest")[key]["oan-fill"] == "season"
        assert form_columns("harvest")[key]["widget-readonly"] is True


def test_season_dates_have_display_only_ethiopian_twins_in_every_row_form():
    for name in ("planning", "cultivation", "cluster", "cultivation_cluster"):
        found = form_columns(name)
        keys = list(found)
        for source in ("start_gc", "end_gc"):
            twin_key = f"{source}_ec"
            assert keys.index(twin_key) == keys.index(source) + 1, (name, source)
            assert found[source]["column-group"] == found[twin_key]["column-group"], (name, source)  # one line of the window
            twin = found[twin_key]
            assert twin == {
                "widget": "oan-ethiopian-twin",
                "column-key": twin_key,
                "widget-gregorian-field": source,
                "widget-type": "input",
                "widget-label": "start_gc_ec" if source == "start_gc" else "end_gc_ec",
                "widget-readonly": True,
                "widget-data-path": twin_key,
                "column-group": "Start date" if source == "start_gc" else "End date",
                "column-visible-in-table": False,
            }, (name, twin_key)


def test_farmer_registration_date_has_a_display_only_ethiopian_twin():
    identity = sections()["cropsown_farmer_identity_section_01"]
    widgets = list(seed_rows.widgets(identity))
    date_index = next(i for i, widget in enumerate(widgets) if widget.get("widget-id") == "registration_date")
    twin = widgets[date_index + 1]
    assert twin == {
        "widget": "oan-ethiopian-twin",
        "widget-id": "registration_date_ec",
        "widget-gregorian-field": "fa120001-0000-4000-8000-000000000001.registration_date",
        "widget-type": "input",
        "widget-label": "registration_date_ec",
        "widget-readonly": True,
        "widget-data-path": "fa120001-0000-4000-8000-000000000001.registration_date_ec",
    }
    assert "registration_date_ec" not in columns("Farmer")
    assert "widget-twin-save" not in twin
    for language in ("am", "om", "ti", "en"):
        assert "registration_date_ec" in seed_rows.translations(language)


def test_the_question_names_the_earlier_stages_nearest_first():
    stages = ["sowing", "cultivation", "planning"]
    for name, key, label, wanted in (
        ("cultivation", "is_planning_record_created", "Is there an approved plan?", stages[2:]),
        ("sowing", "is_land_recorded", "Is there an earlier record?", stages[1:]),
        ("sowing", "is_cluster_land_recorded", "Is there an earlier record?", stages[1:]),
        ("harvest", "is_land_recorded", "Is there an earlier record?", stages),
        ("harvest", "is_cluster_land_recorded", "Is there an earlier record?", stages),
    ):
        column = form_columns(name)[key]
        assert (column["widget-label"], column["oan-earlier-stages"]) == (label, wanted), (name, key)
    assert not [k for k, c in form_columns("planning").items() if "oan-earlier-stages" in c]


def test_details_of_the_earlier_record_are_marked():
    found = form_columns("cultivation")
    for key in ("crop_category", "seed_variety", "local_name", "scientific_name", "cropping_system", "crop_map_location",
                "crop_latitude", "crop_longitude", "water_source", "water_source_method", "water_source_frequency"):
        assert found[key].get("oan-fill") == "earlier", key
    for name in FORMS:
        for key, column in form_columns(name).items():
            if key.startswith("actual_") or key in ("area_sown", "sowing_date", "area_harvested", "harvest_date"):
                assert "oan-fill" not in column, (name, key)  # what really happened is always entered
    for name in ("planning", "cultivation"):
        assert form_columns(name)["seed_variety"]["oan-variety-of"] == "commodity", name


def test_every_text_of_the_row_forms_is_translated():
    words = {code: seed_rows.translations(code) for code in ("en", "am", "om", "ti")}
    for name in FORMS:
        for key, column in form_columns(name).items():
            for text in filter(None, (column["widget-label"], column.get("column-group"))):
                for code in ("am", "om", "ti"):  # English shows the text itself when it has no entry
                    assert words[code].get(text), (code, name, key, text)
    for text in ("Is there an approved plan?", "Is there an earlier record?", "Crop life cycle"):
        assert len({known[text] for known in words.values()}) == 4, text
    for known in words.values():
        assert known["plot_category"] == known["Crop life cycle"]
        assert not {"Plot Category", "Land use", "Is planning record created?"} & set(known)
