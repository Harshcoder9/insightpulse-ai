from unittest.mock import patch

from Video_Project.insight_extractor import extract_insights, verify_evidence


class FakeChain:
    def invoke(self, payload):
        return {
            "category": "pain_point",
            "insight": "The delivery took too long.",
            "severity": "medium",
        }


def test_insight_keeps_timestamp_of_transcript_segment():
    transcript = "The delivery took too long."
    segments = [{
        "start": 12.4,
        "end": 15.8,
        "text": transcript,
        "precision": "segment",
    }]

    with patch(
        "Video_Project.insight_extractor.create_extraction_chain",
        return_value=FakeChain(),
    ):
        result = extract_insights(transcript, segments)["insights"][0]

    assert result["evidence"] == transcript
    assert result["evidence_start"] == 12.4
    assert result["evidence_end"] == 15.8
    assert result["evidence_precision"] == "segment"

    verified, rejected = verify_evidence([result], transcript)
    assert verified == [result]
    assert rejected == []


def test_sarvam_window_is_preserved_as_approximate_precision():
    segment = {
        "start": 25.0,
        "end": 50.0,
        "text": "The service was helpful.",
        "precision": "chunk",
    }

    with patch(
        "Video_Project.insight_extractor.create_extraction_chain",
        return_value=FakeChain(),
    ):
        result = extract_insights(segment["text"], [segment])["insights"][0]

    assert result["evidence_start"] == 25.0
    assert result["evidence_end"] == 50.0
    assert result["evidence_precision"] == "chunk"
