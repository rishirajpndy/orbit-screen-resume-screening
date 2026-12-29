import json
import pytest
from pydantic import ValidationError

from app.services.screening import (
    LLMClient,
    ScreeningParseError,
    ScreeningService,
    parse_screening_json,
)


VALID_PAYLOAD = {
    "candidate_name": "Jordan Lee",
    "decision": "Advance",
    "score": 88,
    "rationale": "Strong Python, FastAPI, and PostgreSQL experience matching all must-haves.",
    "mandatory_requirements_met": ["5+ years Python", "FastAPI production experience"],
    "mandatory_requirements_unmet": [],
    "preferred_qualifications_met": ["pgvector similarity search"],
    "concerns_or_flags": [],
    "confidence": "High",
    "recommended_next_step": "Schedule technical architecture interview.",
}


class SequenceLLMClient(LLMClient):
    provider = "mock"
    model = "mock-1"

    def __init__(self, responses: list[str]) -> None:
        self._responses = list(responses)
        self.calls = 0

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        resp = self._responses[self.calls]
        self.calls += 1
        return resp


def test_parse_screening_json_valid():
    parsed = parse_screening_json(json.dumps(VALID_PAYLOAD))
    assert parsed.candidate_name == "Jordan Lee"
    assert parsed.decision.value == "Advance"
    assert parsed.score == 88
    assert parsed.confidence.value == "High"


def test_parse_screening_json_strips_markdown_fences():
    fenced = f"```json\n{json.dumps(VALID_PAYLOAD)}\n```"
    parsed = parse_screening_json(fenced)
    assert parsed.candidate_name == "Jordan Lee"


def test_parse_screening_json_rejects_extra_keys():
    bad = dict(VALID_PAYLOAD, unexpected_key="nope")
    with pytest.raises(ValidationError):
        parse_screening_json(json.dumps(bad))


def test_parse_screening_json_rejects_out_of_range_score():
    bad = dict(VALID_PAYLOAD, score=150)
    with pytest.raises(ValidationError):
        parse_screening_json(json.dumps(bad))


def test_screening_service_retries_once_and_repairs():
    client = SequenceLLMClient(["{broken json", json.dumps(VALID_PAYLOAD)])
    service = ScreeningService(client)
    result = service.screen("Evaluate candidate")
    assert result.was_repaired is True
    assert client.calls == 2
    assert result.payload.score == 88


def test_screening_service_raises_after_failed_repair():
    client = SequenceLLMClient(["not json at all", "still not json"])
    service = ScreeningService(client)
    with pytest.raises(ScreeningParseError) as exc_info:
        service.screen("Evaluate candidate")
    assert client.calls == 2
    assert exc_info.value.raw_response == "still not json"
