"""The Crop ODK forms require what the registry refuses a blank of.

A submission the registry refuses creates no intake and its sender is not told, so each form
must ask for it on the phone. These tests read the required fields from the section metadata,
and pass a submission holding only the required answers through the ODK transform and the
registry's field checks."""
import importlib
import importlib.util
import itertools
import json
import re
import sys
import types
from pathlib import Path

import openpyxl
import pytest
from jinja2 import Environment

REPO = Path(__file__).resolve().parents[1]
EXTENSION = REPO / "cropsown-extension/src/openg2p_registry_cropsown_extension"
METADATA = EXTENSION / "meta_data/register-metadata"
spec = importlib.util.spec_from_file_location("build_mds_forms", REPO / "odk/tools/build_mds_forms.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)

# form id -> intake form (g2p_intake_form_definitions) its submissions create
INTAKE = {
    "crop_sown_registry_plan": "Crop 1 planning intake",
    "crop_sown_registry_prep": "Crop 2 cultivation intake",
    "crop_sown_registry_sown": "Crop 3 sowing intake",
    "crop_sown_registry_harvest": "Crop 4 harvesting intake",
}
COMMON = {("cs_common_intake_season", "crop_year"): "crop_year",
          ("cs_common_intake_season", "production_season"): "production_season",
          ("cs_intake_season", "crop_year"): "crop_year",
          ("cs_intake_season", "production_season"): "production_season",
          ("crop_farmer_lookup", "farmer_id"): "farmer_id",
          ("crop_farmer_lookup", "fayda_fan_id"): "fayda_id_entered"}
LOOKUP = (("crop_farmer_lookup", "farmer_id"), ("crop_farmer_lookup", "fayda_fan_id"))
# (section, registry field) -> the question that fills it
QUESTIONS = {
    "crop_sown_registry_plan": {
        ("cs_planning_details", "land_id"): "land_info_id",
        ("cs_planning_details", "season"): "season_id",
        ("cs_planning_details", "commodity"): "crop_name_id",
        ("cs_cluster_details", "land_id"): "cluster_land_info_id",
    },
    "crop_sown_registry_prep": {
        ("cs_cultivation_details", "land_id"): "land_info_id",
        ("cs_cultivation_details", "season"): "season_id",
        ("cs_cultivation_details", "commodity"): "crop_name_id",
        ("cs_cultivation_cluster_details", "land_id"): "cluster_land_info_id",
    },
    "crop_sown_registry_sown": {
        ("cs_sowing_details", "cluster_land_id"): "cluster_land_info_id",
        ("cs_sowing_details", "cluster_season"): "cluster_season_id",
        ("cs_sowing_details", "land_id"): "land_info_id",
        ("cs_sowing_details", "season"): "season_id",
        ("cs_sowing_details", "area_sown"): "area_sown",
        ("cs_sowing_details", "commodity"): "crop_name_id",
        ("cs_sowing_details", "sowing_date"): "sowing_date_gc",
        ("cs_infestation_details", "land_id"): "infestation_land_info_id",
    },
    "crop_sown_registry_harvest": {
        ("cs_harvest_details", "cluster_land_id"): "cluster_land_info_id",
        ("cs_harvest_details", "land_id"): "land_info_id",
        ("cs_harvest_details", "commodity"): "actual_crop_name",
        ("cs_harvest_details", "harvest_date"): "independent_harvest_date",
        ("cs_harvest_details", "qty_harvested"): "independent_qty_harvested",
    },
}


def survey(form_id):
    rows = list(openpyxl.load_workbook(REPO / f"odk/forms/{form_id}.xlsx")["survey"].iter_rows(values_only=True))
    return [dict(zip(rows[0], row)) for row in rows[1:] if any(row)]


def sql_rows(name):
    """The rows of a metadata file's INSERT, as column -> text."""
    text = (METADATA / name).read_text(encoding="utf-8")
    head = re.search(r"INSERT INTO [^(]+\(([^)]*)\)\s*VALUES", text)
    columns = re.findall(r'"(\w+)"', head.group(1))
    token = re.compile(r"\s*(?:'((?:[^']|'')*)'|([^,()']+))\s*([,)])")
    position, rows = head.end(), []
    while (opening := re.compile(r"[\s,]*\(").match(text, position)):
        position, values, end = opening.end(), [], ","
        while end == ",":
            found = token.match(text, position)
            quoted, bare, end = found.groups()
            values.append(quoted.replace("''", "'") if quoted is not None else bare.strip())
            position = found.end()
        rows.append(dict(zip(columns, values)))
    return rows


@pytest.fixture
def registry(monkeypatch):
    """The registry's own required-field and field-format modules, without the platform."""
    packages = {"cropsown_under_test": EXTENSION,
                "cropsown_under_test.register_domain": EXTENSION / "register_domain",
                "cropsown_under_test.register_domain.services": EXTENSION / "register_domain/services"}
    for name, path in packages.items():
        package = types.ModuleType(name)
        package.__path__ = [str(path)]
        monkeypatch.setitem(sys.modules, name, package)
    errors = types.ModuleType("openg2p_registry_core.errors")
    errors.G2PRegistryErrorCodes = errors.G2PRegistryException = Exception
    monkeypatch.setitem(sys.modules, "openg2p_registry_core", types.ModuleType("openg2p_registry_core"))
    monkeypatch.setitem(sys.modules, "openg2p_registry_core.errors", errors)
    interfaces = types.ModuleType("openg2p_registry_core.interfaces")  # field_rules takes the ID rules beside the enricher
    interfaces.G2PPayloadEnricherInterface = object
    monkeypatch.setitem(sys.modules, "openg2p_registry_core.interfaces", interfaces)
    required = importlib.import_module("cropsown_under_test.required_fields")
    fields = importlib.import_module("cropsown_under_test.register_domain.services.field_rules")
    yield required, fields
    for name in [n for n in sys.modules if n.startswith("cropsown_under_test.")]:
        del sys.modules[name]


def intake_sections(form_id):
    """(section mnemonic, is a list, UI schema) of the intake form this ODK form creates."""
    form = next(f for f in sql_rows("g2p_intake_form_definitions.sql") if f["form_mnemonic"] == INTAKE[form_id])
    tabs = {t["tab_id"] for t in sql_rows("g2p_intake_form_ui_tabs.sql") if t["form_id"] == form["form_id"]}
    wanted = [s["section_id"] for s in sql_rows("g2p_intake_form_ui_tab_sections.sql") if s["tab_id"] in tabs]
    sections = {s["section_id"]: s for s in sql_rows("g2p_register_sections.sql")}
    return [(sections[i]["section_mnemonic"], sections[i]["is_list"] == "TRUE",
             json.loads(sections[i]["section_ui_schema"])) for i in wanted]


@pytest.mark.parametrize("form_id", builder.FORM_IDS)
def test_every_required_registry_field_is_a_required_question(registry, form_id):
    required, _ = registry
    questions = {**COMMON, **QUESTIONS[form_id]}
    rows = survey(form_id)
    wanted, either_or = [], set()
    for mnemonic, is_list, schema in intake_sections(form_id):
        table = required.table_of(schema) if is_list else None
        widgets = table["widget-data-columns"] if table else list(required.widgets_of(schema))
        for widget in widgets:
            conditional = any(r["action"] == "require" for r in required._rules(widget.get("widget-data-options")))
            if (widget.get("widget") not in required.SKIPPED and not widget.get("widget-readonly")
                    and (widget.get("widget-required") is True or conditional)):
                wanted.append((mnemonic, required.field_of(widget)))
                if widget.get("widget-required") is not True:
                    either_or.add((mnemonic, required.field_of(widget)))
    assert wanted, form_id
    for key in wanted:
        assert key in questions, f"{form_id}: no ODK question recorded for the required registry field {key}"
        asked = [r for r in rows if r["name"] == questions[key]]
        # Farmer ID or FAN is checked below; any other conditionally required field carries its condition.
        assert asked and (key in LOOKUP or all(
            r["required"] == "yes" or (key in either_or and r["required"].startswith("${")) for r in asked)), (form_id, key, questions[key])
    # ODK keeps its own conditional question requirement; the registry web widget does not.
    lookup = next(schema for mnemonic, _, schema in intake_sections(form_id) if mnemonic == "crop_farmer_lookup")
    lookup_widgets = list(required.widgets_of(lookup))
    assert all(not any(rule["action"] == "require" for rule in required._rules(widget.get("widget-data-options")))
               for widget in lookup_widgets), form_id
    assert {r["name"]: r["required"] for r in rows if r["name"] in ("farmer_id", "fayda_id_entered")} == {
        "farmer_id": None, "fayda_id_entered": "${farmer_id} = ''"}, form_id
    for row in rows:
        if row["required"] == "yes":
            assert row["required_message"], (form_id, row["name"])


# One valid answer per question a submission may be made to give.
ANSWERS = {
    "farmer_id": "FR-1234567890", "fayda_id_entered": "1234567890123456", "crop_year": "2026",
    "production_season": "SEASON_MEHER", "season_id": "SEASON_MEHER", "cluster_season_id": "SEASON_MEHER",
    "cluster_status_ids": "clustered independent", "land_info_id": "LAND-1", "cluster_land_info_id": "LAND-2",
    "infestation_land_info_id": "LAND-1", "crop_category_id": "cereals", "crop_name_id": "teff", "actual_crop_name": "teff",
    "water_resource_id": "rainfall", "cluster_water_resource_id": "rainfall",
    "start_gc": "2026-06-01", "end_gc": "2026-11-30", "collected_gc": "2026-06-15",
    "cluster_start_gc": "2026-06-01", "cluster_end_gc": "2026-11-30",
    "cluster_name": "Cluster A", "cluster_fpc_name": "Cluster A", "area_sown": 1.5,
    "sowing_date_gc": "2026-06-20", "independent_harvest_date": "2026-11-01", "independent_qty_harvested": 12.0,
}
CALCULATED = {"start_month": "06", "start_day": "01", "end_month": "11", "end_day": "30",
              "cluster_start_month": "06", "cluster_start_day": "01",
              "cluster_end_month": "11", "cluster_end_day": "30"}


def submission(form_id, without=(), answers=None, sender=None):
    """A submission answering the required questions only, nested as ODK Central sends it."""
    given = {**ANSWERS, **(answers or {})}
    root = {"__system": {"submissionDate": "2026-11-30T00:00:00Z", "submitterName": sender}}
    stack = [root]
    for row in survey(form_id):
        kind = (row["type"] or "").split()[0]
        if kind in ("begin_group", "begin_repeat"):
            child = {}
            stack[-1][row["name"]] = [child] if kind == "begin_repeat" else child
            stack.append(child)
        elif kind in ("end_group", "end_repeat"):
            stack.pop()
        elif (row["required"] == "yes" or row["name"] in ("farmer_id", "fayda_id_entered") or
              row["name"] in (answers or {})) and row["name"] not in without:
            stack[-1][row["name"]] = given[row["name"]]
        elif row["name"] == "fayda_id":
            stack[-1][row["name"]] = ANSWERS["fayda_id_entered"]
        elif row["name"] in CALCULATED:
            # start_month is calculated from start_gc: blank without it
            date = f"{row['name'].rsplit('_', 1)[0]}_gc"
            stack[-1][row["name"]] = "" if date in without else CALCULATED[row["name"]]
    return root


def refusals(registry, form_id, without=(), answers=None, sender=None):
    """What the registry's required-field and format checks say of the transformed submission."""
    required, fields = registry
    template = (EXTENSION / "templates/odk_to_crop_intake.j2").read_text(encoding="utf-8")
    record = json.loads(Environment().from_string(template).render(expanded=submission(form_id, without, answers, sender)))
    problems = []
    for mnemonic, is_list, schema in intake_sections(form_id):
        data = record.get(mnemonic) or []
        rows = [dict(r) for r in (data if isinstance(data, list) else [data])]
        problems += [f"{mnemonic}: {issue.field} {issue.key}" for issue in fields.clean_records(rows)]
        for row in rows:
            row["cluster_status"] = row.get("cluster_status") or []
        problems += required.section_problems(schema, is_list, rows, rows[0] if rows and not is_list else {})
    return problems


@pytest.mark.parametrize("form_id", builder.FORM_IDS)
def test_the_required_answers_alone_are_accepted(registry, form_id):
    assert refusals(registry, form_id) == []


@pytest.mark.parametrize("form_id", builder.FORM_IDS)
@pytest.mark.parametrize("sender, taken", [("Abebe Kebede", True), ("DA 12", False), ("da.adama@example.org", False)])
def test_the_account_that_sent_the_form_never_refuses_it(registry, form_id, sender, taken):
    # It becomes the surveyor when none was typed; a name the registry would refuse there is left out.
    assert (registry[1].name_issue(sender, "da_name") is None) == taken
    assert refusals(registry, form_id, sender=sender) == []


@pytest.mark.parametrize("form_id", ("crop_sown_registry_plan", "crop_sown_registry_prep"))
@pytest.mark.parametrize("question, field", [("start_gc", "start_month"), ("end_gc", "end_month"),
                                             ("cluster_start_gc", "start_month"), ("cluster_end_gc", "end_day")])
def test_a_blank_planting_date_is_not_stored_as_month_zero(registry, form_id, question, field):
    # The registry does not require a planting date: an older form's blank one is kept blank.
    assert refusals(registry, form_id, without={question}) == []


def test_a_blank_independent_area_sown_is_not_taken_from_the_cluster(registry):
    # The Sowing form asks a Clustered and Independent row for both areas and requires the Independent one.
    problems = refusals(registry, "crop_sown_registry_sown", without={"area_sown"}, answers={"cluster_area_sown": 5.0})
    assert problems == ["Sowing Details, row 1: fill in Area sown (hectares)"]


def phone_accepts_name(name):
    patterns = [found[1] for found in re.findall(r"""regex\(\., (["'])(.+?)\1\)""", builder.PERSON_NAME[0])]
    assert len(patterns) == 2
    return all(re.fullmatch(pattern, name) for pattern in patterns)


@pytest.mark.parametrize("name", ["Abebe Kebede", "አበበ", "Haile-Mariam", "Re'esa", "Re\u2019esa", "'Abebe",
                                  "Abebe K.", "A1", "-", "'", "\u2019", "\u2018Abebe", "፡", "x" * 101])
def test_the_phone_takes_a_person_name_as_the_registry_does(registry, name):
    _, fields = registry
    assert phone_accepts_name(name) == (fields.name_issue(name, "da_name") is None)


def phone_accepts(rule, value, answers):
    """Evaluate a form constraint made of not(), and, =, coalesce(), ${question} and "."."""
    expression = re.sub(r"\$\{(\w+)\}", lambda m: repr(answers.get(m[1], "")), rule)
    expression = expression.replace(". =", f"{value!r} =").replace(" = ", " == ").replace("not(", "not (")
    return eval(expression, {"__builtins__": {}, "coalesce": lambda first, second: first or second})


# (the form's season question, its water source question, the section the row is stored in)
WATER_ROWS = [
    ("crop_sown_registry_plan", "season_id", "water_resource_id", "cs_planning_details"),
    ("crop_sown_registry_plan", "cluster_season_id", "cluster_water_resource_id", "cs_cluster_details"),
    ("crop_sown_registry_prep", "season_id", "water_resource_id", "cs_cultivation_details"),
    ("crop_sown_registry_prep", "cluster_season_id", "cluster_water_resource_id", "cs_cultivation_cluster_details"),
]
SEASONS = ("SEASON_MEHER", "SEASON_IRRIGATION")


@pytest.mark.parametrize("form_id, season_question, water_question, section", WATER_ROWS)
def test_the_phone_takes_a_water_source_as_the_registry_does(registry, form_id, season_question,
                                                             water_question, section):
    checks = importlib.import_module("cropsown_under_test.register_domain.services.domain_validation_utils")
    rows = {row["name"]: row for row in survey(form_id) if row["name"]}
    # a season the form lets a submission leave blank is taken from the Production Season
    row_seasons = SEASONS if rows[season_question]["required"] == "yes" else (*SEASONS, "")
    template = (EXTENSION / "templates/odk_to_crop_intake.j2").read_text(encoding="utf-8")
    for production_season, row_season, water in itertools.product(SEASONS, row_seasons, ("rainfall", "river")):
        answers = {"production_season": production_season, season_question: row_season, water_question: water}
        record = json.loads(Environment().from_string(template).render(expanded=submission(form_id, answers=answers)))
        try:
            checks.validate_water_source_for_season(record[section][0], production_season)
            accepted = True
        except Exception:
            accepted = False
        assert phone_accepts(rows[water_question]["constraint"], water, answers) == accepted, answers
