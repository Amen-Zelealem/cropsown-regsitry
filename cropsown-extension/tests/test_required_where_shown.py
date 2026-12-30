"""Sowing and Harvest rows: a field shown for one kind of land only is required for that kind only. The portal's
check of a whole table does not read show conditions, so a field marked always required stopped clustered-only rows."""
import pytest

from openg2p_registry_cropsown_extension.required_fields import section_problems
from seed_rows import sections, widgets

SOWING, HARVEST = "cropsown_sowing_details_section_01", "cropsown_harvest_details_section_01"
CLUSTERED = {SOWING: ["Land ID (cluster)", "Season (cluster)"], HARVEST: ["Land ID (cluster)"]}
INDEPENDENT = {SOWING: ["Land ID", "Season", "Actual crop name", "Sowing date", "Area sown (hectares)"],
               HARVEST: ["Land ID", "Actual crop name", "Harvest Date", "Quantity Harvested (quintal)"]}


def rules(widget):
    options = widget.get("widget-data-options") or {}
    return {a["action"]: a["condition"] for a in options.get("actions") or [options] if a.get("action")}


@pytest.mark.parametrize("section_id", sorted(sections()))
def test_no_hidden_field_is_always_required(section_id):
    for widget in widgets(sections()[section_id]):
        found = rules(widget)
        if "show" in found:
            assert not widget.get("widget-required"), widget.get("column-key") or widget.get("widget-id")
            assert not (widget.get("widget-data-validation") or {}).get("required")
        if "show" in found and "require" in found:
            assert found["require"] == found["show"], widget.get("column-key")


@pytest.mark.parametrize("section_id", [SOWING, HARVEST])
@pytest.mark.parametrize("status, kinds", [
    (["CLUSTERED"], [CLUSTERED]), (["INDEPENDENT"], [INDEPENDENT]), (["CLUSTERED", "INDEPENDENT"], [CLUSTERED, INDEPENDENT]),
    ("CLUSTERED", [CLUSTERED]), ("INDEPENDENT", [INDEPENDENT]), ([], []), (None, [])])
def test_a_row_needs_the_fields_of_its_own_land(section_id, status, kinds):
    needed = [label for kind in kinds for label in kind[section_id]]
    problems = section_problems(sections()[section_id], True, [{"cluster_status": status}], {})
    if not needed:
        assert problems == []  # Land ID is then asked for by the land check, see test_sowing_harvest_land_ids
        return
    assert len(problems) == 1 and problems[0].split("fill in ")[1].split(", ") == needed


@pytest.mark.parametrize("section_id", [SOWING, HARVEST])
def test_the_portal_asks_for_the_cluster_status_and_other_channels_do_not(section_id):
    status = next(w for w in widgets(sections()[section_id]) if w.get("column-key") == "cluster_status")
    assert status["widget-data-validation"] == {"required": True}  # read by the portal only
    assert not status.get("widget-required")  # read by the server too: would refuse an ODK row without a status
