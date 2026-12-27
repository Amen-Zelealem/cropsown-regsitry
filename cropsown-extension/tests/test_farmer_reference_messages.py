

def test_a_system_failure_names_its_reason_without_any_farmer_value():
    from openg2p_registry_cropsown_extension.ingestion_pipeline.enricher_services.g2p_cropsown_enricher_services import explain

    text = explain("FARMER_REFERENCE_LOOKUP_UNAVAILABLE", {"farmer_id": "FR-0000000001"}, "ConnectError")
    assert text.endswith("(reason: ConnectError)") and "FR-0000000001" not in text
    assert "(reason" not in explain("FARMER_REFERENCE_LOOKUP_UNAVAILABLE", {"farmer_id": "FR-0000000001"})


def test_a_rejected_answer_names_the_check_that_failed():
    from openg2p_registry_cropsown_extension.ingestion_pipeline.enricher_services.g2p_cropsown_enricher_services import explain

    text = explain("FARMER_REFERENCE_RESPONSE_REJECTED", {"farmer_id": "FR-0000000001"}, "the answer's header")
    assert text.endswith("(reason: the answer's header)")
    assert "(reason: response too large)" in explain("FARMER_REFERENCE_RESPONSE_TOO_LARGE")


def test_an_inactive_farmer_message_explains_inactive_status():
    from openg2p_registry_cropsown_extension.ingestion_pipeline.enricher_services.g2p_cropsown_enricher_services import explain

    text = explain("FARMER_REFERENCE_SOURCE_INACTIVE", {"farmer_id": "FR-0000000001"})
    assert "FR-0000000001" in text and "inactive in the Farmer Registry" in text
    assert "not approved yet" not in text and "No farmer" not in text
