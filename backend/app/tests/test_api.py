import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.security import create_access_token, hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.candidate import Candidate, CandidateStatus
from app.models.screening_result import Confidence, Decision, ScreeningResult
from app.models.user import User, UserRole


@pytest_asyncio.fixture
async def test_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest_asyncio.fixture
async def api_client(test_session: AsyncSession):
    async def override_get_db():
        yield test_session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_health_and_request_id(api_client: AsyncClient):
    resp = await api_client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
    assert "x-request-id" in resp.headers


@pytest.mark.asyncio
async def test_job_crud_and_audit_log_rbac(api_client: AsyncClient, test_session: AsyncSession):
    admin = User(
        email="admin@orbit.test",
        full_name="Admin User",
        hashed_password=hash_password("Secret123!"),
        role=UserRole.ADMIN,
    )
    recruiter = User(
        email="recruiter@orbit.test",
        full_name="Recruiter User",
        hashed_password=hash_password("Secret123!"),
        role=UserRole.RECRUITER,
    )
    test_session.add_all([admin, recruiter])
    await test_session.flush()

    rec_token = create_access_token(recruiter.id, recruiter.role.value)
    adm_token = create_access_token(admin.id, admin.role.value)

    # Create job as recruiter
    create_resp = await api_client.post(
        "/api/v1/jobs",
        headers={"Authorization": f"Bearer {rec_token}"},
        json={
            "title": "Senior Backend Engineer",
            "department": "Engineering",
            "description": "Build high-throughput FastAPI services.",
            "mandatory_requirements": ["Python", "FastAPI"],
            "preferred_qualifications": ["pgvector"],
            "automatic_disqualifiers": [],
        },
    )
    assert create_resp.status_code == 201
    job_id = create_resp.json()["id"]

    # Recruiter cannot read audit logs (403)
    forbidden_audit = await api_client.get(
        "/api/v1/audit-logs",
        headers={"Authorization": f"Bearer {rec_token}"},
    )
    assert forbidden_audit.status_code == 403

    # Admin can read audit logs and sees job.created
    audit_resp = await api_client.get(
        "/api/v1/audit-logs",
        headers={"Authorization": f"Bearer {adm_token}"},
    )
    assert audit_resp.status_code == 200
    actions = [item["action"] for item in audit_resp.json()["items"]]
    assert "job.created" in actions

    # Seed candidate + screening result and test override
    candidate = Candidate(
        job_id=job_id,
        candidate_name="Alex Rivera",
        original_filename="alex.pdf",
        storage_key="fake.pdf",
        content_type="application/pdf",
        file_size_bytes=1234,
        status=CandidateStatus.COMPLETED,
    )
    test_session.add(candidate)
    await test_session.flush()

    sr = ScreeningResult(
        candidate_id=candidate.id,
        job_id=job_id,
        candidate_name="Alex Rivera",
        decision=Decision.MAYBE,
        effective_decision=Decision.MAYBE,
        score=71,
        rationale="Solid backend background.",
        mandatory_requirements_met=["Python"],
        mandatory_requirements_unmet=["FastAPI"],
        preferred_qualifications_met=[],
        concerns_or_flags=[],
        confidence=Confidence.MEDIUM,
        recommended_next_step="Recruiter phone screen.",
    )
    test_session.add(sr)
    await test_session.flush()

    override_resp = await api_client.post(
        f"/api/v1/candidates/{candidate.id}/override",
        headers={"Authorization": f"Bearer {rec_token}"},
        json={"decision": "Advance", "reason": "Strong referral from staff engineer."},
    )
    assert override_resp.status_code == 200
    assert override_resp.json()["effective_decision"] == "Advance"
    assert override_resp.json()["override_reason"] == "Strong referral from staff engineer."
