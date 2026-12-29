from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Tuple

from pydantic import ValidationError

from app.core.config import Settings
from app.core.logging import get_logger
from app.schemas.candidate import LLMScreeningPayload

logger = get_logger(__name__)

SYSTEM_PROMPT = """You are an expert technical recruiter and hiring evaluator.
Evaluate the candidate resume strictly against the job description, mandatory requirements,
preferred qualifications, and automatic disqualifiers.

You MUST respond with ONLY a valid JSON object matching this EXACT schema (no markdown fences, no extra keys):
{
  "candidate_name": "string",
  "decision": "Advance" | "Maybe" | "Reject",
  "score": integer (0-100),
  "rationale": "string explaining decision clearly",
  "mandatory_requirements_met": ["string"],
  "mandatory_requirements_unmet": ["string"],
  "preferred_qualifications_met": ["string"],
  "concerns_or_flags": ["string"],
  "confidence": "High" | "Medium" | "Low",
  "recommended_next_step": "string"
}
"""

REPAIR_PROMPT_TEMPLATE = """Your previous response could not be parsed or failed schema validation.

Validation error:
{error}

Previous response:
{raw_response}

Return ONLY the corrected, strictly valid JSON object with EXACTLY these keys:
candidate_name, decision, score, rationale, mandatory_requirements_met,
mandatory_requirements_unmet, preferred_qualifications_met, concerns_or_flags,
confidence, recommended_next_step.
No markdown fences, no commentary.
"""


@dataclass
class ScreeningExecutionResult:
    payload: LLMScreeningPayload
    raw_response: str
    was_repaired: bool
    provider: str
    model: str


class ScreeningParseError(Exception):
    """Raised when LLM output remains invalid JSON/schema even after repair retry."""

    def __init__(self, message: str, raw_response: str) -> None:
        super().__init__(message)
        self.raw_response = raw_response


def extract_json_object(raw_text: str) -> str:
    """Strip optional markdown code fences and isolate the JSON object."""
    text = (raw_text or "").strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if fence_match:
        text = fence_match.group(1).strip()
    if not text.startswith("{"):
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            text = text[start : end + 1]
    return text


def parse_screening_json(raw_text: str) -> LLMScreeningPayload:
    """Validate raw LLM text strictly against LLMScreeningPayload."""
    candidate_json = extract_json_object(raw_text)
    data = json.loads(candidate_json)
    if not isinstance(data, dict):
        raise ValueError("LLM response JSON must be an object.")
    return LLMScreeningPayload.model_validate(data)


class LLMClient(ABC):
    """Pluggable LLM client interface.

    Extension point: subclass to add Gemini, Bedrock, or local Ollama models.
    """

    provider: str
    model: str

    @abstractmethod
    def complete(self, system_prompt: str, user_prompt: str) -> str:
        """Send a prompt and return the raw text response."""


class OpenAILLMClient(LLMClient):
    provider = "openai"

    def __init__(self, api_key: str, model: str, timeout: int = 60, max_tokens: int = 2000) -> None:
        from openai import OpenAI

        self.model = model
        self.max_tokens = max_tokens
        self.client = OpenAI(api_key=api_key, timeout=timeout)

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            temperature=0.1,
            max_tokens=self.max_tokens,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return response.choices[0].message.content or ""


class AnthropicLLMClient(LLMClient):
    provider = "anthropic"

    def __init__(self, api_key: str, model: str, timeout: int = 60, max_tokens: int = 2000) -> None:
        from anthropic import Anthropic

        self.model = model
        self.max_tokens = max_tokens
        self.client = Anthropic(api_key=api_key, timeout=timeout)

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            temperature=0.1,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        parts = [block.text for block in response.content if hasattr(block, "text")]
        return "\n".join(parts).strip()


class GroqLLMClient(LLMClient):
    """Groq LLM client using its OpenAI-compatible API endpoint."""

    provider = "groq"

    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str = "https://api.groq.com/openai/v1",
        timeout: int = 60,
        max_tokens: int = 2000,
    ) -> None:
        from openai import OpenAI

        self.model = model
        self.max_tokens = max_tokens
        self.client = OpenAI(api_key=api_key, base_url=base_url, timeout=timeout)

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            temperature=0.1,
            max_tokens=self.max_tokens,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return response.choices[0].message.content or ""


def build_llm_client(settings: Settings) -> LLMClient:
    if settings.LLM_PROVIDER == "groq":
        if not settings.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY is required when LLM_PROVIDER=groq.")
        return GroqLLMClient(
            api_key=settings.GROQ_API_KEY,
            model=settings.GROQ_MODEL,
            base_url=settings.GROQ_BASE_URL,
            timeout=settings.LLM_TIMEOUT_SECONDS,
            max_tokens=settings.LLM_MAX_TOKENS,
        )
    if settings.LLM_PROVIDER == "anthropic":
        if not settings.ANTHROPIC_API_KEY:
            raise ValueError("ANTHROPIC_API_KEY is required when LLM_PROVIDER=anthropic.")
        return AnthropicLLMClient(
            api_key=settings.ANTHROPIC_API_KEY,
            model=settings.ANTHROPIC_MODEL,
            timeout=settings.LLM_TIMEOUT_SECONDS,
            max_tokens=settings.LLM_MAX_TOKENS,
        )
    if not settings.OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER=openai.")
    return OpenAILLMClient(
        api_key=settings.OPENAI_API_KEY,
        model=settings.OPENAI_MODEL,
        timeout=settings.LLM_TIMEOUT_SECONDS,
        max_tokens=settings.LLM_MAX_TOKENS,
    )


def build_screening_user_prompt(
    job_title: str,
    department: str,
    description: str,
    mandatory_requirements: list[str],
    preferred_qualifications: list[str],
    automatic_disqualifiers: list[str],
    resume_text: str,
) -> str:
    return (
        f"JOB TITLE: {job_title}\n"
        f"DEPARTMENT: {department}\n"
        f"DESCRIPTION:\n{description}\n\n"
        f"MANDATORY REQUIREMENTS:\n"
        + "\n".join(f"- {r}" for r in (mandatory_requirements or ["None specified"]))
        + "\n\nPREFERRED QUALIFICATIONS:\n"
        + "\n".join(f"- {q}" for q in (preferred_qualifications or ["None specified"]))
        + "\n\nAUTOMATIC DISQUALIFIERS:\n"
        + "\n".join(f"- {d}" for d in (automatic_disqualifiers or ["None specified"]))
        + f"\n\nCANDIDATE RESUME TEXT:\n{resume_text[:30000]}"
    )


class ScreeningService:
    """Runs LLM evaluation with strict JSON validation and one automatic repair retry."""

    def __init__(self, llm_client: LLMClient) -> None:
        self.llm = llm_client

    def screen(self, user_prompt: str) -> ScreeningExecutionResult:
        raw_first = self.llm.complete(SYSTEM_PROMPT, user_prompt)
        parsed, error_msg = self._try_parse(raw_first)
        if parsed is not None:
            return ScreeningExecutionResult(
                payload=parsed,
                raw_response=raw_first,
                was_repaired=False,
                provider=self.llm.provider,
                model=self.llm.model,
            )

        logger.warning(
            "llm_invalid_json_retrying_with_repair",
            provider=self.llm.provider,
            model=self.llm.model,
            error=error_msg,
        )
        repair_prompt = REPAIR_PROMPT_TEMPLATE.format(
            error=error_msg,
            raw_response=raw_first[:6000],
        )
        raw_second = self.llm.complete(SYSTEM_PROMPT, repair_prompt)
        parsed_retry, error_retry = self._try_parse(raw_second)
        if parsed_retry is not None:
            return ScreeningExecutionResult(
                payload=parsed_retry,
                raw_response=raw_second,
                was_repaired=True,
                provider=self.llm.provider,
                model=self.llm.model,
            )

        raise ScreeningParseError(
            f"LLM failed to return valid screening JSON after repair retry: {error_retry}",
            raw_response=raw_second,
        )

    @staticmethod
    def _try_parse(raw: str) -> Tuple[LLMScreeningPayload | None, str | None]:
        try:
            return parse_screening_json(raw), None
        except (json.JSONDecodeError, ValidationError, ValueError) as exc:
            return None, str(exc)
