import math
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
    status,
)
from sqlalchemy import asc, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_client_ip, get_current_user, get_storage, require_roles
from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.db.session import get_db
from app.models.candidate import Candidate, CandidateStatus
from app.models.job import Job
from app.models.screening_result import Confidence, Decision, ScreeningResult
from app.models.user import User, UserRole
from app.schemas.candidate import (
    CandidateDetailOut,
    CandidateOut,
    DecisionOverrideRequest,
    ScreeningResultOut,
    SimilarCandidateOut,
    UploadResponse,
)
from app.schemas.common import MessageResponse, PaginatedResponse
from app.services.audit import log_audit_event_async
from app.services.embeddings import cosine_similarity
from app.services.file_validation import FileValidationError, validate_resume_file
from app.services.storage import StorageBackend

logger = get_logger(__name__)
router = APIRouter(tags=["Candidates"])


def _candidate_to_out(c: Candidate, include_screening: bool = True) -> CandidateOut:
    sr = c.screening_result if include_screening else None
    return CandidateOut(
        id=c.id,
        job_id=c.job_id,
        candidate_name=c.candidate_name,
        email=c.email,
        original_filename=c.original_filename,
        content_type=c.content_type,
        file_size_bytes=c.file_size_bytes,
        status=c.status,
        parser_used=c.parser_used,
        error_message=c.error_message,
        celery_task_id=c.celery_task_id,
        has_embedding=c.embedding is not None,
        screening_result=(
            ScreeningResultOut.model_validate(sr) if sr else None
        ),
        created_at=c.created_at,
        updated_at=c.updated_at,
    )


def _candidate_to_detail(c: Candidate) -> CandidateDetailOut:
    base = _candidate_to_out(c)
    return CandidateDetailOut(
        **base.model_dump(),
        raw_extracted_text=c.raw_extracted_text,
        storage_key=c.storage_key,
        file_sha256=c.file_sha256,
        embedding_model=c.embedding_model,
    )


@router.post(
    "/jobs/{job_id}/candidates/upload",
    response_model=UploadResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def upload_resumes(
    job_id: str,
    request: Request,
    files: List[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    storage: StorageBackend = Depends(get_storage),
    current_user: User = Depends(require_roles(UserRole.RECRUITER, UserRole.ADMIN)),
) -> UploadResponse:
    job = (await db.execute(select(Job).where(Job.id == job_id))).scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    accepted: List[CandidateOut] = []
    rejected: List[dict[str, str]] = []

    for upload in files:
        filename = upload.filename or "resume"
        content = await upload.read()
        try:
            validated = validate_resume_file(filename, content, settings.max_upload_size_bytes)
        except FileValidationError as exc:
            rejected.append({"filename": filename, "reason": str(exc)})
            continue

        storage_key = storage.save(validated.safe_filename, content, validated.content_type)
        candidate = Candidate(
            job_id=job.id,
            uploaded_by_id=current_user.id,
            original_filename=validated.safe_filename,
            storage_key=storage_key,
            content_type=validated.content_type,
            file_size_bytes=validated.size_bytes,
            file_sha256=validated.sha256,
            status=CandidateStatus.PENDING,
        )
        db.add(candidate)
        await db.flush()

        # Enqueue async Celery task without blocking the HTTP response
        task_id: Optional[str] = None
        try:
            from app.workers.tasks import process_candidate_resume

            async_res = process_candidate_resume.delay(candidate.id)
            task_id = async_res.id
            candidate.celery_task_id = task_id
        except Exception as exc:
            logger.warning(
                "celery_enqueue_failed_candidate_left_pending",
                candidate_id=candidate.id,
                error=str(exc),
            )

        await log_audit_event_async(
            db,
            actor=current_user,
            action="resume.uploaded",
            entity_type="candidate",
            entity_id=candidate.id,
            new_values={
                "job_id": job.id,
                "filename": validated.safe_filename,
                "size_bytes": validated.size_bytes,
                "sha256": validated.sha256,
                "celery_task_id": task_id,
            },
            ip_address=get_client_ip(request),
        )
        accepted.append(_candidate_to_out(candidate, include_screening=False))

    return UploadResponse(accepted=accepted, rejected=rejected)


@router.get("/jobs/{job_id}/candidates", response_model=PaginatedResponse[CandidateOut])
async def list_job_candidates(
    job_id: str,
    decision: Optional[Decision] = Query(default=None),
    confidence: Optional[Confidence] = Query(default=None),
    min_score: Optional[int] = Query(default=None, ge=0, le=100),
    max_score: Optional[int] = Query(default=None, ge=0, le=100),
    status_filter: Optional[CandidateStatus] = Query(default=None, alias="status"),
    sort_by: str = Query(default="created_at", pattern="^(created_at|score)$"),
    sort_dir: str = Query(default="desc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaginatedResponse[CandidateOut]:
    job_exists = (await db.execute(select(Job.id).where(Job.id == job_id))).scalar_one_or_none()
    if job_exists is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    base_query = (
        select(Candidate)
        .options(selectinload(Candidate.screening_result))
        .outerjoin(ScreeningResult, ScreeningResult.candidate_id == Candidate.id)
        .where(Candidate.job_id == job_id)
    )
    count_query = (
        select(func.count(Candidate.id))
        .outerjoin(ScreeningResult, ScreeningResult.candidate_id == Candidate.id)
        .where(Candidate.job_id == job_id)
    )

    if decision is not None:
        base_query = base_query.where(ScreeningResult.effective_decision == decision)
        count_query = count_query.where(ScreeningResult.effective_decision == decision)
    if confidence is not None:
        base_query = base_query.where(ScreeningResult.confidence == confidence)
        count_query = count_query.where(ScreeningResult.confidence == confidence)
    if min_score is not None:
        base_query = base_query.where(ScreeningResult.score >= min_score)
        count_query = count_query.where(ScreeningResult.score >= min_score)
    if max_score is not None:
        base_query = base_query.where(ScreeningResult.score <= max_score)
        count_query = count_query.where(ScreeningResult.score <= max_score)
    if status_filter is not None:
        base_query = base_query.where(Candidate.status == status_filter)
        count_query = count_query.where(Candidate.status == status_filter)

    total = (await db.execute(count_query)).scalar() or 0

    order_col = ScreeningResult.score if sort_by == "score" else Candidate.created_at
    order_fn = asc if sort_dir == "asc" else desc
    base_query = (
        base_query.order_by(order_fn(order_col).nulls_last())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    candidates = (await db.execute(base_query)).scalars().all()

    return PaginatedResponse[CandidateOut](
        items=[_candidate_to_out(c) for c in candidates],
        total=total,
        page=page,
        page_size=page_size,
        pages=max(1, math.ceil(total / page_size)) if total else 0,
    )


@router.get("/candidates/{candidate_id}", response_model=CandidateDetailOut)
async def get_candidate_detail(
    candidate_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CandidateDetailOut:
    result = await db.execute(
        select(Candidate)
        .options(selectinload(Candidate.screening_result))
        .where(Candidate.id == candidate_id)
    )
    candidate = result.scalar_one_or_none()
    if candidate is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found.")
    return _candidate_to_detail(candidate)


@router.get("/candidates/{candidate_id}/resume")
async def download_candidate_resume(
    candidate_id: str,
    db: AsyncSession = Depends(get_db),
    storage: StorageBackend = Depends(get_storage),
    current_user: User = Depends(get_current_user),
) -> Response:
    candidate = (
        await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    ).scalar_one_or_none()
    if candidate is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found.")

    try:
        data = storage.read(candidate.storage_key)
    except Exception:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume file not found.")

    return Response(
        content=data,
        media_type=candidate.content_type,
        headers={
            "Content-Disposition": f'inline; filename="{candidate.original_filename}"'
        },
    )


@router.post("/candidates/{candidate_id}/override", response_model=ScreeningResultOut)
async def override_decision(
    candidate_id: str,
    payload: DecisionOverrideRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.RECRUITER, UserRole.ADMIN)),
) -> ScreeningResultOut:
    result = await db.execute(
        select(Candidate)
        .options(selectinload(Candidate.screening_result))
        .where(Candidate.id == candidate_id)
    )
    candidate = result.scalar_one_or_none()
    if candidate is None or candidate.screening_result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate or screening result not found.",
        )

    sr = candidate.screening_result
    old_values = {
        "effective_decision": sr.effective_decision.value,
        "override_reason": sr.override_reason,
    }
    sr.effective_decision = payload.decision
    sr.override_reason = payload.reason
    sr.overridden_by_id = current_user.id
    sr.overridden_at = datetime.now(timezone.utc)
    await db.flush()

    await log_audit_event_async(
        db,
        actor=current_user,
        action="screening.decision_overridden",
        entity_type="candidate",
        entity_id=candidate.id,
        old_values=old_values,
        new_values={
            "effective_decision": payload.decision.value,
            "override_reason": payload.reason,
        },
        ip_address=get_client_ip(request),
    )
    return ScreeningResultOut.model_validate(sr)


@router.get("/candidates/{candidate_id}/similar", response_model=List[SimilarCandidateOut])
async def find_similar_candidates(
    candidate_id: str,
    limit: int = Query(default=5, ge=1, le=25),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[SimilarCandidateOut]:
    target = (
        await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    ).scalar_one_or_none()
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found.")
    if target.embedding is None:
        return []

    others_rows = await db.execute(
        select(Candidate, Job.title)
        .join(Job, Job.id == Candidate.job_id)
        .options(selectinload(Candidate.screening_result))
        .where(Candidate.id != target.id, Candidate.embedding.is_not(None))
    )

    scored: List[SimilarCandidateOut] = []
    target_vec = list(target.embedding)
    for other, job_title in others_rows.all():
        if other.embedding is None:
            continue
        sim = cosine_similarity(target_vec, list(other.embedding))
        scored.append(
            SimilarCandidateOut(
                candidate_id=other.id,
                job_id=other.job_id,
                job_title=job_title,
                candidate_name=other.candidate_name,
                original_filename=other.original_filename,
                similarity=round(sim, 4),
                decision=(
                    other.screening_result.effective_decision
                    if other.screening_result
                    else None
                ),
                score=other.screening_result.score if other.screening_result else None,
                status=other.status,
            )
        )

    scored.sort(key=lambda item: item.similarity, reverse=True)
    return scored[:limit]


@router.delete("/candidates/{candidate_id}", response_model=MessageResponse)
async def delete_candidate(
    candidate_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    storage: StorageBackend = Depends(get_storage),
    current_user: User = Depends(require_roles(UserRole.RECRUITER, UserRole.ADMIN)),
) -> MessageResponse:
    candidate = (
        await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    ).scalar_one_or_none()
    if candidate is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found.")

    old_values = {
        "job_id": candidate.job_id,
        "candidate_name": candidate.candidate_name,
        "original_filename": candidate.original_filename,
    }
    storage_key = candidate.storage_key
    await db.delete(candidate)
    await db.flush()

    try:
        storage.delete(storage_key)
    except Exception as exc:
        logger.warning("storage_delete_failed", storage_key=storage_key, error=str(exc))

    await log_audit_event_async(
        db,
        actor=current_user,
        action="candidate.deleted",
        entity_type="candidate",
        entity_id=candidate_id,
        old_values=old_values,
        ip_address=get_client_ip(request),
    )
    return MessageResponse(message="Candidate deleted successfully.")
