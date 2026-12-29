"""Initial schema with pgvector extension and screening tables.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2025-01-01 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

try:
    from pgvector.sqlalchemy import Vector
except ImportError:
    Vector = None

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    is_postgres = bind.dialect.name == "postgresql"

    if is_postgres:
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # users
    op.create_table(
        "users",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column(
            "role",
            sa.Enum("recruiter", "hiring_manager", "admin", name="user_role"),
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_role", "users", ["role"])
    op.create_index("ix_users_created_at", "users", ["created_at"])

    # jobs
    op.create_table(
        "jobs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("department", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("mandatory_requirements", sa.JSON(), nullable=False),
        sa.Column("preferred_qualifications", sa.JSON(), nullable=False),
        sa.Column("automatic_disqualifiers", sa.JSON(), nullable=False),
        sa.Column(
            "status",
            sa.Enum("open", "closed", "archived", name="job_status"),
            nullable=False,
        ),
        sa.Column("created_by_id", sa.String(36), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_jobs_title", "jobs", ["title"])
    op.create_index("ix_jobs_department", "jobs", ["department"])
    op.create_index("ix_jobs_status", "jobs", ["status"])
    op.create_index("ix_jobs_created_at", "jobs", ["created_at"])

    # candidates
    embedding_col = (
        sa.Column("embedding", Vector(384), nullable=True)
        if (is_postgres and Vector is not None)
        else sa.Column("embedding", sa.JSON(), nullable=True)
    )
    op.create_table(
        "candidates",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("job_id", sa.String(36), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("uploaded_by_id", sa.String(36), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("candidate_name", sa.String(255), nullable=True),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("original_filename", sa.String(512), nullable=False),
        sa.Column("storage_key", sa.String(1024), nullable=False),
        sa.Column("content_type", sa.String(120), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("file_sha256", sa.String(64), nullable=True),
        sa.Column(
            "status",
            sa.Enum("pending", "parsing", "screening", "completed", "error", name="candidate_status"),
            nullable=False,
        ),
        sa.Column("parser_used", sa.String(64), nullable=True),
        sa.Column("raw_extracted_text", sa.Text(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("celery_task_id", sa.String(255), nullable=True),
        embedding_col,
        sa.Column("embedding_model", sa.String(120), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_candidates_job_id", "candidates", ["job_id"])
    op.create_index("ix_candidates_status", "candidates", ["status"])
    op.create_index("ix_candidates_job_status", "candidates", ["job_id", "status"])
    op.create_index("ix_candidates_job_created", "candidates", ["job_id", "created_at"])
    op.create_index("ix_candidates_file_sha256", "candidates", ["file_sha256"])
    op.create_index("ix_candidates_created_at", "candidates", ["created_at"])

    # screening_results
    op.create_table(
        "screening_results",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "candidate_id",
            sa.String(36),
            sa.ForeignKey("candidates.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("job_id", sa.String(36), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("candidate_name", sa.String(255), nullable=False),
        sa.Column(
            "decision",
            sa.Enum("Advance", "Maybe", "Reject", name="screening_decision"),
            nullable=False,
        ),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("mandatory_requirements_met", sa.JSON(), nullable=False),
        sa.Column("mandatory_requirements_unmet", sa.JSON(), nullable=False),
        sa.Column("preferred_qualifications_met", sa.JSON(), nullable=False),
        sa.Column("concerns_or_flags", sa.JSON(), nullable=False),
        sa.Column(
            "confidence",
            sa.Enum("High", "Medium", "Low", name="screening_confidence"),
            nullable=False,
        ),
        sa.Column("recommended_next_step", sa.Text(), nullable=False),
        sa.Column("llm_provider", sa.String(64), nullable=True),
        sa.Column("llm_model", sa.String(120), nullable=True),
        sa.Column("raw_llm_response", sa.Text(), nullable=True),
        sa.Column("was_repaired", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column(
            "effective_decision",
            sa.Enum("Advance", "Maybe", "Reject", name="screening_effective_decision"),
            nullable=False,
        ),
        sa.Column("overridden_by_id", sa.String(36), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("override_reason", sa.Text(), nullable=True),
        sa.Column("overridden_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_screening_results_job_id", "screening_results", ["job_id"])
    op.create_index("ix_screening_results_decision", "screening_results", ["decision"])
    op.create_index("ix_screening_results_score", "screening_results", ["score"])
    op.create_index("ix_screening_results_confidence", "screening_results", ["confidence"])
    op.create_index("ix_screening_decision_score", "screening_results", ["decision", "score"])
    op.create_index(
        "ix_screening_effective_decision", "screening_results", ["effective_decision", "score"]
    )
    op.create_index("ix_screening_results_created_at", "screening_results", ["created_at"])

    # audit_logs
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("actor_id", sa.String(36), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("actor_email", sa.String(255), nullable=True),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("entity_type", sa.String(64), nullable=False),
        sa.Column("entity_id", sa.String(64), nullable=False),
        sa.Column("old_values", sa.JSON(), nullable=True),
        sa.Column("new_values", sa.JSON(), nullable=True),
        sa.Column("ip_address", sa.String(64), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_audit_logs_actor_id", "audit_logs", ["actor_id"])
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])
    op.create_index("ix_audit_entity", "audit_logs", ["entity_type", "entity_id"])
    op.create_index("ix_audit_action_ts", "audit_logs", ["action", "timestamp"])
    op.create_index("ix_audit_logs_timestamp", "audit_logs", ["timestamp"])


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("screening_results")
    op.drop_table("candidates")
    op.drop_table("jobs")
    op.drop_table("users")
    if op.get_bind().dialect.name == "postgresql":
        for enum_name in (
            "screening_effective_decision",
            "screening_confidence",
            "screening_decision",
            "candidate_status",
            "job_status",
            "user_role",
        ):
            op.execute(f"DROP TYPE IF EXISTS {enum_name}")
