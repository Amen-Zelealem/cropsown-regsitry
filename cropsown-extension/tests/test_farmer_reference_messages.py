

def test_a_system_failure_names_its_reason_without_any_farmer_value():
    from openg2p_registry_cropsown_extension.farmer_reference.messages import explain

    text = explain("FARMER_REFERENCE_LOOKUP_UNAVAILABLE", {"farmer_id": "FR-0000000001"}, "ConnectError")
    assert text.endswith("(reason: ConnectError)") and "FR-0000000001" not in text
    assert "(reason" not in explain("FARMER_REFERENCE_LOOKUP_UNAVAILABLE", {"farmer_id": "FR-0000000001"})
