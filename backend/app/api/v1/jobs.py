import math
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, get_current_user, require_roles
from app.db.session import get_db
from app.models.candidate import Candidate
from app.models.job import Job, JobStatus
from app.models.user import User, UserRole
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.job import JobCreate, JobOut, JobUpdate
from app.services.audit import log_audit_event_async

router = APIRouter(prefix="/jobs", tags=["Jobs"])


def _job_to_out(job: Job, candidate_count: int = 0) -> JobOut:
    return JobOut(
        id=job.id,
        title=job.title,
        department=job.department,
        description=job.description,
        mandatory_requirements=job.mandatory_requirements or [],
        preferred_qualifications=job.preferred_qualifications or [],
        automatic_disqualifiers=job.automatic_disqualifiers or [],
        status=job.status,
        created_by_id=job.created_by_id,
        candidate_count=candidate_count,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


@router.get("", response_model=PaginatedResponse[JobOut])
async def list_jobs(
    status_filter: Optional[JobStatus] = Query(default=None, alias="status"),
    department: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaginatedResponse[JobOut]:
    query = select(Job)
    count_query = select(func.count(Job.id))

    if status_filter is not None:
        query = query.where(Job.status == status_filter)
        count_query = count_query.where(Job.status == status_filter)
    if department:
        query = query.where(Job.department.ilike(f"%{department}%"))
        count_query = count_query.where(Job.department.ilike(f"%{department}%"))

    total = (await db.execute(count_query)).scalar() or 0
    query = query.order_by(Job.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    jobs = (await db.execute(query)).scalars().all()

    job_ids = [j.id for j in jobs]
    counts_map: dict[str, int] = {}
    if job_ids:
        cnt_rows = await db.execute(
            select(Candidate.job_id, func.count(Candidate.id))
            .where(Candidate.job_id.in_(job_ids))
            .group_by(Candidate.job_id)
        )
        counts_map = {row[0]: row[1] for row in cnt_rows.all()}

    items = [_job_to_out(j, counts_map.get(j.id, 0)) for j in jobs]
    return PaginatedResponse[JobOut](
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=max(1, math.ceil(total / page_size)) if total else 0,
    )


@router.post("", response_model=JobOut, status_code=status.HTTP_201_CREATED)
async def create_job(
    payload: JobCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.RECRUITER, UserRole.ADMIN)),
) -> JobOut:
    job = Job(
        title=payload.title,
        department=payload.department,
        description=payload.description,
        mandatory_requirements=payload.mandatory_requirements,
        preferred_qualifications=payload.preferred_qualifications,
        automatic_disqualifiers=payload.automatic_disqualifiers,
        status=payload.status,
        created_by_id=current_user.id,
    )
    db.add(job)
    await db.flush()

    await log_audit_event_async(
        db,
        actor=current_user,
        action="job.created",
        entity_type="job",
        entity_id=job.id,
        new_values=payload.model_dump(mode="json"),
        ip_address=get_client_ip(request),
    )
    return _job_to_out(job, 0)


@router.get("/{job_id}", response_model=JobOut)
async def get_job(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> JobOut:
    job = (await db.execute(select(Job).where(Job.id == job_id))).scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    count = (
        await db.execute(select(func.count(Candidate.id)).where(Candidate.job_id == job_id))
    ).scalar() or 0
    return _job_to_out(job, count)


@router.patch("/{job_id}", response_model=JobOut)
async def update_job(
    job_id: str,
    payload: JobUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.RECRUITER, UserRole.ADMIN)),
) -> JobOut:
    job = (await db.execute(select(Job).where(Job.id == job_id))).scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    update_data = payload.model_dump(exclude_unset=True)
    old_values = {k: getattr(job, k).value if hasattr(getattr(job, k), "value") else getattr(job, k) for k in update_data}

    for field, value in update_data.items():
        setattr(job, field, value)
    await db.flush()

    new_values = {k: getattr(job, k).value if hasattr(getattr(job, k), "value") else getattr(job, k) for k in update_data}
    await log_audit_event_async(
        db,
        actor=current_user,
        action="job.updated",
        entity_type="job",
        entity_id=job.id,
        old_values=old_values,
        new_values=new_values,
        ip_address=get_client_ip(request),
    )
    count = (
        await db.execute(select(func.count(Candidate.id)).where(Candidate.job_id == job_id))
    ).scalar() or 0
    return _job_to_out(job, count)


@router.delete("/{job_id}", response_model=MessageResponse)
async def delete_job(
    job_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> MessageResponse:
    job = (await db.execute(select(Job).where(Job.id == job_id))).scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    old_values = {"title": job.title, "department": job.department, "status": job.status.value}
    await db.delete(job)
    await log_audit_event_async(
        db,
        actor=current_user,
        action="job.deleted",
        entity_type="job",
        entity_id=job_id,
        old_values=old_values,
        ip_address=get_client_ip(request),
    )
    return MessageResponse(message="Job deleted successfully.")
