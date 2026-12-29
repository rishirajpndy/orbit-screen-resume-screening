import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import DateTime, Enum, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.candidate import Candidate


class Decision(str, enum.Enum):
    ADVANCE = "Advance"
    MAYBE = "Maybe"
    REJECT = "Reject"


class Confidence(str, enum.Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class ScreeningResult(Base, TimestampMixin):
    __tablename__ = "screening_results"
    __table_args__ = (
        Index("ix_screening_decision_score", "decision", "score"),
        Index("ix_screening_effective_decision", "effective_decision", "score"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    candidate_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("candidates.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    job_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # Fixed schema fields returned by the LLM
    candidate_name: Mapped[str] = mapped_column(String(255), nullable=False)
    decision: Mapped[Decision] = mapped_column(
        Enum(Decision, name="screening_decision", values_callable=lambda e: [m.value for m in e]),
        nullable=False,
        index=True,
    )
    score: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    mandatory_requirements_met: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    mandatory_requirements_unmet: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    preferred_qualifications_met: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    concerns_or_flags: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    confidence: Mapped[Confidence] = mapped_column(
        Enum(
            Confidence,
            name="screening_confidence",
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
        index=True,
    )
    recommended_next_step: Mapped[str] = mapped_column(Text, nullable=False)

    # Raw LLM observability & retry tracking
    llm_provider: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    llm_model: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    raw_llm_response: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    was_repaired: Mapped[bool] = mapped_column(default=False, nullable=False)

    # Human-in-the-loop override tracking
    effective_decision: Mapped[Decision] = mapped_column(
        Enum(
            Decision,
            name="screening_effective_decision",
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
        index=True,
    )
    overridden_by_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    override_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    overridden_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    candidate: Mapped["Candidate"] = relationship("Candidate", back_populates="screening_result")
