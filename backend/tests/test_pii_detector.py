from interlock.detectors.pii import PIIDetector


def test_detector_redacts_global_and_india_specific_pii_before_model_escalation() -> None:
    text = "Contact priya.sharma@example.com. PAN is ABCDE1234F. UPI is priya.pay@upi."

    result = PIIDetector().detect_and_redact(text)

    entity_types = {entity.entity_type for entity in result.entities}
    assert {"EMAIL_ADDRESS", "IN_PAN", "UPI_ID"}.issubset(entity_types)
    assert "priya.sharma@example.com" not in result.redacted_text
    assert "ABCDE1234F" not in result.redacted_text
    assert "priya.pay@upi" not in result.redacted_text
    assert "<EMAIL_ADDRESS>" in result.redacted_text
    assert "<IN_PAN>" in result.redacted_text
    assert "<UPI_ID>" in result.redacted_text
