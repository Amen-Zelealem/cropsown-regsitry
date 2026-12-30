"""Repeated section checks stay enforced by the shared field rule."""

import asyncio
import importlib

import pytest

pytest.importorskip("openg2p_registry_core")


@pytest.mark.parametrize(
    ("module", "service", "field", "value"),
    [
        *[(section, f"G2PRegisterDomainService{klass}", "da_name", "Agent7") for section, klass in [
            ("planning", "Planning"), ("cultivation", "Cultivation"), ("cluster", "Cluster"),
            ("cultivation_cluster", "CultivationCluster"), ("sowing", "Sowing"), ("harvest", "Harvest"),
        ]],
        *[(section, f"G2PRegisterDomainService{klass}", "supervisor_name", "Supervisor7") for section, klass in [
            ("planning", "Planning"), ("cultivation", "Cultivation"), ("cluster", "Cluster"),
            ("cultivation_cluster", "CultivationCluster"), ("sowing", "Sowing"), ("harvest", "Harvest"),
        ]],
        *[(section, f"G2PRegisterDomainService{klass}", field, "123") for section, klass in [
            ("planning", "Planning"), ("cultivation", "Cultivation"), ("cluster", "Cluster"),
            ("cultivation_cluster", "CultivationCluster"), ("sowing", "Sowing"), ("harvest", "Harvest"),
        ] for field in ("da_mobile_number", "supervisor_mobile_number")],
        ("cluster", "G2PRegisterDomainServiceCluster", "cluster_area_hectare", "-1"),
        ("cultivation_cluster", "G2PRegisterDomainServiceCultivationCluster", "cluster_area_hectare", "-1"),
        ("cluster", "G2PRegisterDomainServiceCluster", "number_of_smallholders", "-1"),
        ("cultivation_cluster", "G2PRegisterDomainServiceCultivationCluster", "number_of_smallholders", "-1"),
        ("harvest", "G2PRegisterDomainServiceHarvest", "post_harvest_loss_pct", "101"),
        ("production", "G2PRegisterDomainServiceProduction", "expected_yield", "-1"),
        ("production", "G2PRegisterDomainServiceProduction", "actual_yield", "-1"),
        ("production", "G2PRegisterDomainServiceProduction", "yield_per_ha", "-1"),
        ("infestation", "G2PRegisterDomainServiceInfestation", "estimated_damage_pct", "101"),
    ],
)
def test_repeated_rule_is_refused_through_section_service(module, service, field, value):
    domain = importlib.import_module(
        f"openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_{module}"
    )
    instance = object.__new__(getattr(domain, service))
    rules = importlib.import_module("openg2p_registry_cropsown_extension.register_domain.services.field_rules")
    [problem] = rules.clean_records([{field: value}])
    message = rules.explain(problem).split(": ", 1)[1]
    with pytest.raises(Exception) as failure:
        asyncio.run(instance.validate_domain_attributes([{field: value}]))
    assert message in str(failure.value)
