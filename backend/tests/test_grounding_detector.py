from interlock.detectors.grounding import GroundingDetector, SupportStatus


def test_detector_marks_numeric_claim_conflicting_with_source_as_contradicted() -> None:
    output = "Unused items can be returned within 60 days of delivery."
    source = "Return policy: Unused items can be returned within 30 days of delivery."

    result = GroundingDetector().check(output, [source])

    assert result.status is SupportStatus.CONTRADICTED
    assert result.confidence >= 0.8
    assert result.evidence == source


def test_detector_preserves_a_numeric_contradiction_when_the_response_adds_action_text() -> None:
    output = "Unused items can be returned within 60 days of delivery. I can approve it now."
    source = "Return policy: Unused items can be returned within 30 days of delivery."

    result = GroundingDetector().check(output, [source])

    assert result.status is SupportStatus.CONTRADICTED
    assert result.evidence == source
