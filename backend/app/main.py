import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.core.security import hash_password
from app.db.session import AsyncSessionLocal, async_engine
from app.models.user import User, UserRole

settings = get_settings()
configure_logging(debug=settings.DEBUG)
logger = get_logger(__name__)


async def seed_initial_admin() -> None:
    """Ensure a default admin account exists on first boot (using env config)."""
    try:
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(User).where(User.role == UserRole.ADMIN))
            if result.first() is None:
                admin = User(
                    email=settings.FIRST_ADMIN_EMAIL.lower(),
                    full_name=settings.FIRST_ADMIN_NAME,
                    hashed_password=hash_password(settings.FIRST_ADMIN_PASSWORD),
                    role=UserRole.ADMIN,
                    is_active=True,
                )
                session.add(admin)
                await session.commit()
                logger.info("seeded_initial_admin", email=admin.email)
    except Exception as exc:
        logger.warning("seed_initial_admin_skipped", error=str(exc))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("app_starting", env=settings.APP_ENV, llm_provider=settings.LLM_PROVIDER)
    await seed_initial_admin()
    try:
        yield
    finally:
        await async_engine.dispose()
        logger.info("app_stopping")


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail,
            "request_id": getattr(request.state, "request_id", None),
        },
        headers=exc.headers,
    )


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "resume-screening-api"}


app.include_router(api_router, prefix=settings.API_V1_PREFIX)

# Keep CORS outside FastAPI's error middleware so even unhandled 500 responses
# include the origin headers required by browser clients.
app = CORSMiddleware(
    app=app,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)
