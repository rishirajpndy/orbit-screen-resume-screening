from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.candidate import CandidateStatus
from app.models.screening_result import Confidence, Decision
from app.schemas.common import ORMModel


class LLMScreeningPayload(BaseModel):
    """Strict fixed JSON schema that the LLM must return for every screened resume."""

    model_config = ConfigDict(extra="forbid")

    candidate_name: str = Field(min_length=1)
    decision: Decision
    score: int = Field(ge=0, le=100)
    rationale: str = Field(min_length=1)
    mandatory_requirements_met: List[str] = Field(default_factory=list)
    mandatory_requirements_unmet: List[str] = Field(default_factory=list)
    preferred_qualifications_met: List[str] = Field(default_factory=list)
    concerns_or_flags: List[str] = Field(default_factory=list)
    confidence: Confidence
    recommended_next_step: str = Field(min_length=1)


class ScreeningResultOut(ORMModel):
    id: str
    candidate_id: str
    job_id: str
    candidate_name: str
    decision: Decision
    effective_decision: Decision
    score: int
    rationale: str
    mandatory_requirements_met: List[str]
    mandatory_requirements_unmet: List[str]
    preferred_qualifications_met: List[str]
    concerns_or_flags: List[str]
    confidence: Confidence
    recommended_next_step: str
    llm_provider: Optional[str] = None
    llm_model: Optional[str] = None
    raw_llm_response: Optional[str] = None
    was_repaired: bool = False
    overridden_by_id: Optional[str] = None
    override_reason: Optional[str] = None
    overridden_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class DecisionOverrideRequest(BaseModel):
    decision: Decision
    reason: str = Field(min_length=3, max_length=1000)


class CandidateOut(ORMModel):
    id: str
    job_id: str
    candidate_name: Optional[str] = None
    email: Optional[str] = None
    original_filename: str
    content_type: str
    file_size_bytes: int
    status: CandidateStatus
    parser_used: Optional[str] = None
    error_message: Optional[str] = None
    celery_task_id: Optional[str] = None
    has_embedding: bool = False
    screening_result: Optional[ScreeningResultOut] = None
    created_at: datetime
    updated_at: datetime


class CandidateDetailOut(CandidateOut):
    raw_extracted_text: Optional[str] = None
    storage_key: str
    file_sha256: Optional[str] = None
    embedding_model: Optional[str] = None


class UploadResponse(BaseModel):
    accepted: List[CandidateOut]
    rejected: List[dict[str, str]]


class SimilarCandidateOut(BaseModel):
    candidate_id: str
    job_id: str
    job_title: Optional[str] = None
    candidate_name: Optional[str] = None
    original_filename: str
    similarity: float = Field(ge=-1.0, le=1.0)
    decision: Optional[Decision] = None
    score: Optional[int] = None
    status: CandidateStatus
