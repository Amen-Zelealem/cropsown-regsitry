from openg2p_registry_core.services.change_request_payload_utils import domain_fields_from_change_payload
from openg2p_registry_core.schemas.change_request import ChangePayload
from openg2p_registry_cropsown_extension.register_domain.schemas.harvest import G2PRegisterSchemaHarvest


def test_direct_harvest_save_ignores_unknown_cluster_twin():
    validated = G2PRegisterSchemaHarvest.model_validate(
        {"harvest_date": "2023-09-12", "cluster_harvest_date_ec": "2016-01-01"}
    )

    assert validated.harvest_date.isoformat() == "2023-09-12"
    assert "cluster_harvest_date_ec" not in validated.model_dump()


def test_change_request_domain_fields_drop_unknown_cluster_twin_at_register_schema():
    change = ChangePayload(
        internal_record_id="test-record",
        harvest_date="2023-09-12",
        cluster_harvest_date_ec="2016-01-01",
    )
    domain_fields = domain_fields_from_change_payload(change)
    assert domain_fields["cluster_harvest_date_ec"] == "2016-01-01"

    validated = G2PRegisterSchemaHarvest.model_validate(domain_fields)
    assert "cluster_harvest_date_ec" not in validated.model_dump()
