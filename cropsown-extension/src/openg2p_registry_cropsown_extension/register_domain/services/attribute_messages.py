"""Keep Farmer Registry land words out of code-list validation on form rows."""

LAND_WORDS = {"ownership_type", "soil_fertility_type"}


def install_attribute_messages():
    from openg2p_fastapi_common.context import component_registry
    from openg2p_registry_core.services.g2p_attribute_value_validator import G2PAttributeValueValidator

    class AttributeValueValidator(G2PAttributeValueValidator):
        async def validate_records(self, records, *, field_map=None):
            records = [{field: value for field, value in record.items()
                        if field not in LAND_WORDS or record.get("sync_id") == "INGESTED"} for record in records]
            return await super().validate_records(records, field_map=field_map)

    core = G2PAttributeValueValidator.get_component()
    if core is not None and getattr(core, "cropsown_land_words", False):
        return core
    service = AttributeValueValidator()
    service.cropsown_land_words = True
    component_registry.remove(service)
    first = next(
        (i for i, component in enumerate(component_registry) if isinstance(component, G2PAttributeValueValidator)),
        len(component_registry),
    )
    component_registry.insert(first, service)
    return service
