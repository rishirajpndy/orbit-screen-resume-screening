import enum
import uuid
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Enum, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator

from app.core.config import get_settings
from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.job import Job
    from app.models.screening_result import ScreeningResult

try:
    from pgvector.sqlalchemy import Vector as PgVector
except ImportError:  # pragma: no cover
    PgVector = None


class PortableVector(TypeDecorator):
    """Uses pgvector on PostgreSQL and JSON array on SQLite (for unit/integration tests)."""

    impl = JSON
    cache_ok = True

    def __init__(self, dim: int = 384) -> None:
        super().__init__()
        self.dim = dim

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql" and PgVector is not None:
            return dialect.type_descriptor(PgVector(self.dim))
        return dialect.type_descriptor(JSON())


class CandidateStatus(str, enum.Enum):
    PENDING = "pending"
    PARSING = "parsing"
    SCREENING = "screening"
    COMPLETED = "completed"
    ERROR = "error"


class Candidate(Base, TimestampMixin):
    __tablename__ = "candidates"
    __table_args__ = (
        Index("ix_candidates_job_status", "job_id", "status"),
        Index("ix_candidates_job_created", "job_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    job_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    uploaded_by_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    candidate_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    original_filename: Mapped[str] = mapped_column(String(512), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(1024), nullable=False)
    content_type: Mapped[str] = mapped_column(String(120), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    file_sha256: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)

    status: Mapped[CandidateStatus] = mapped_column(
        Enum(
            CandidateStatus,
            name="candidate_status",
            values_callable=lambda e: [m.value for m in e],
        ),
        default=CandidateStatus.PENDING,
        nullable=False,
        index=True,
    )
    parser_used: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    raw_extracted_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    celery_task_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Optional semantic search vector (pgvector on Postgres, JSON on SQLite)
    embedding: Mapped[Optional[List[float]]] = mapped_column(
        PortableVector(dim=get_settings().EMBEDDING_DIMENSIONS), nullable=True
    )
    embedding_model: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    job: Mapped["Job"] = relationship("Job", back_populates="candidates")
    screening_result: Mapped[Optional["ScreeningResult"]] = relationship(
        "ScreeningResult",
        back_populates="candidate",
        uselist=False,
        cascade="all, delete-orphan",
    )
