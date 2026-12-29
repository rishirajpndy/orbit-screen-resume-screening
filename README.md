# Orbit Screen — Resume Screening Platform

A production-ready internal resume screening web application featuring recurring hiring requisitions, async PDF/DOCX parsing & LLM evaluation via Celery, optional `pgvector` semantic candidate matching, role-based JWT auth, and an immutable audit trail.

## Tech Stack

- **Backend**: Python 3.11, FastAPI (async), SQLAlchemy 2.0, Alembic, Pydantic v2, structlog
- **Frontend**: Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS (Orbit dark minimalist design)
- **Database**: PostgreSQL 16 + `pgvector` extension
- **Queue / Cache**: Redis 7 + Celery 5
- **Parsing**: Pluggable interface — AWS Textract primary, local `pdfplumber` / `python-docx` fallback (ready for Azure Form Recognizer)
- **LLM Screening**: OpenAI or Anthropic (configurable via `LLM_PROVIDER`) with strict JSON schema validation & single repair retry
- **Storage**: Local `/uploads` for MVP, swappable S3-compatible interface (`STORAGE_BACKEND=s3`)

---

## Project Structure

```text
.
├── docker-compose.yml
├── .env.example
├── README.md
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── init_pgvector.sql
│   │   ├── env.py
│   │   └── versions/0001_initial_schema.py
│   └── app/
│       ├── main.py
│       ├── api/
│       │   ├── deps.py
│       │   └── v1/{router.py,auth.py,jobs.py,candidates.py,audit.py}
│       ├── core/{config.py,logging.py,security.py}
│       ├── db/{base.py,session.py}
│       ├── models/{__init__.py,user.py,job.py,candidate.py,screening_result.py,audit_log.py}
│       ├── schemas/{common.py,auth.py,job.py,candidate.py,audit.py}
│       ├── services/{audit.py,embeddings.py,file_validation.py,parser.py,screening.py,storage.py}
│       ├── workers/{celery_app.py,tasks.py}
│       └── tests/{test_parser.py,test_screening.py,test_api.py}
└── frontend/
    ├── Dockerfile
    ├── package.json
    ├── next.config.mjs
    ├── tailwind.config.ts
    ├── tsconfig.json
    ├── app/
    │   ├── layout.tsx
    │   ├── globals.css
    │   ├── page.tsx
    │   ├── login/page.tsx
    │   ├── dashboard/page.tsx
    │   ├── jobs/[id]/page.tsx
    │   ├── candidates/[id]/page.tsx
    │   └── audit-logs/page.tsx
    ├── components/{OrbitBackdrop.tsx,Navbar.tsx,DecisionBadge.tsx}
    ├── lib/{api.ts,auth.tsx}
    └── types/index.ts
```

---

## Quick Start (Docker Compose)

1. **Copy environment config:**
   ```bash
   cp .env.example .env
   ```
   Edit `.env` and set `SECRET_KEY`, `FIRST_ADMIN_PASSWORD`, and either `OPENAI_API_KEY` or `ANTHROPIC_API_KEY`.

2. **Start all services (Postgres + pgvector, Redis, FastAPI, Celery worker, Next.js):**
   ```bash
   docker compose up --build
   ```

3. **Open the apps:**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - Interactive OpenAPI Docs: http://localhost:8000/docs

---

## Running the Worker Manually

```bash
cd backend
celery -A app.workers.celery_app:celery_app worker --loglevel=info --concurrency=2
```

---

## Running Tests

```bash
cd backend
pytest -v
```

Unit tests cover:
- `test_parser.py` — fallback parser chain, empty output handling, magic-byte/extension/size file validation
- `test_screening.py` — strict JSON validation, markdown fence stripping, extra-key rejection, 1x repair retry logic

Integration tests cover:
- `test_api.py` — `/health` + `X-Request-ID`, Job CRUD, RBAC enforcement on `/audit-logs`, and human decision override auditing

---

## Swapping LLM Provider

Change the environment variables in `.env` and restart `backend` and `worker`:

- **OpenAI (default):**
  ```env
  LLM_PROVIDER=openai
  OPENAI_API_KEY=sk-...
  OPENAI_MODEL=gpt-4o-mini
  ```
- **Anthropic:**
  ```env
  LLM_PROVIDER=anthropic
  ANTHROPIC_API_KEY=sk-ant-...
  ANTHROPIC_MODEL=claude-3-5-sonnet-20241022
  ```
To add a new provider (e.g., Gemini, Bedrock, Ollama), subclass `LLMClient` in `backend/app/services/screening.py` and register it in `build_llm_client`.

---

## Enabling AWS Textract or Adding Another Parser

```env
TEXTRACT_ENABLED=true
AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret
AWS_REGION=us-east-1
```
If Textract fails or is disabled, `CompositeResumeParser` automatically logs a warning and falls back to `LocalPdfDocxParser` (`pdfplumber` / `python-docx`). To add Azure Form Recognizer, subclass `ResumeParser` in `backend/app/services/parser.py`.

---

## Enabling S3-Compatible Storage

```env
STORAGE_BACKEND=s3
S3_BUCKET_NAME=my-resumes-bucket
S3_REGION=us-east-1
S3_ENDPOINT_URL= # optional: set for MinIO or Cloudflare R2
AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret
```

---

## Security & Production Notes

- Never commit `.env` or real AWS/LLM credentials.
- Generate a strong `SECRET_KEY`: `python -c "import secrets; print(secrets.token_urlsafe(48))"`
- Integrate ClamAV scanning in `app/services/file_validation.py` before persisting files in high-compliance environments.
