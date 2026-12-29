from __future__ import annotations

from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.db.session import SyncSessionLocal
from app.models.candidate import Candidate, CandidateStatus
from app.models.job import Job
from app.models.screening_result import ScreeningResult
from app.services.audit import log_audit_event_sync
from app.services.embeddings import generate_embedding
from app.services.parser import build_resume_parser
from app.services.screening import (
    ScreeningParseError,
    ScreeningService,
    build_llm_client,
    build_screening_user_prompt,
)
from app.services.storage import get_storage_backend
from app.workers.celery_app import celery_app

logger = get_logger(__name__)


@celery_app.task(bind=True, name="process_candidate_resume", max_retries=1)
def process_candidate_resume(self, candidate_id: str) -> dict:
    """Async pipeline: load file -> extract text -> embed -> LLM screen -> persist."""
    settings = get_settings()
    configure_logging(debug=settings.DEBUG)

    db = SyncSessionLocal()
    try:
        candidate = db.get(Candidate, candidate_id)
        if candidate is None:
            logger.error("worker_candidate_not_found", candidate_id=candidate_id)
            return {"status": "missing", "candidate_id": candidate_id}

        job = db.get(Job, candidate.job_id)
        if job is None:
            candidate.status = CandidateStatus.ERROR
            candidate.error_message = "Parent job no longer exists."
            db.commit()
            return {"status": "error", "candidate_id": candidate_id}

        # 1. Parse resume
        candidate.status = CandidateStatus.PARSING
        db.commit()

        storage = get_storage_backend(settings)
        file_bytes = storage.read(candidate.storage_key)

        parser = build_resume_parser(settings)
        parse_result = parser.parse(file_bytes, candidate.original_filename)

        candidate.raw_extracted_text = parse_result.text
        candidate.parser_used = parse_result.parser_used

        # 2. Generate optional semantic embedding (graceful degradation on failure)
        embedding, embedding_model = generate_embedding(parse_result.text, settings)
        if embedding is not None:
            candidate.embedding = embedding
            candidate.embedding_model = embedding_model

        # 3. Screen with LLM
        candidate.status = CandidateStatus.SCREENING
        db.commit()

        llm_client = build_llm_client(settings)
        screener = ScreeningService(llm_client)
        prompt = build_screening_user_prompt(
            job_title=job.title,
            department=job.department,
            description=job.description,
            mandatory_requirements=job.mandatory_requirements or [],
            preferred_qualifications=job.preferred_qualifications or [],
            automatic_disqualifiers=job.automatic_disqualifiers or [],
            resume_text=parse_result.text,
        )
        result = screener.screen(prompt)
        payload = result.payload

        candidate.candidate_name = payload.candidate_name
        candidate.status = CandidateStatus.COMPLETED
        candidate.error_message = None

        existing = (
            db.query(ScreeningResult)
            .filter(ScreeningResult.candidate_id == candidate.id)
            .one_or_none()
        )
        if existing:
            db.delete(existing)
            db.flush()

        screening_record = ScreeningResult(
            candidate_id=candidate.id,
            job_id=job.id,
            candidate_name=payload.candidate_name,
            decision=payload.decision,
            effective_decision=payload.decision,
            score=payload.score,
            rationale=payload.rationale,
            mandatory_requirements_met=payload.mandatory_requirements_met,
            mandatory_requirements_unmet=payload.mandatory_requirements_unmet,
            preferred_qualifications_met=payload.preferred_qualifications_met,
            concerns_or_flags=payload.concerns_or_flags,
            confidence=payload.confidence,
            recommended_next_step=payload.recommended_next_step,
            llm_provider=result.provider,
            llm_model=result.model,
            raw_llm_response=result.raw_response,
            was_repaired=result.was_repaired,
        )
        db.add(screening_record)

        log_audit_event_sync(
            db,
            action="screening.completed",
            entity_type="candidate",
            entity_id=candidate.id,
            new_values={
                "decision": payload.decision.value,
                "score": payload.score,
                "confidence": payload.confidence.value,
                "was_repaired": result.was_repaired,
                "parser_used": parse_result.parser_used,
            },
        )
        db.commit()
        logger.info(
            "candidate_screening_completed",
            candidate_id=candidate.id,
            decision=payload.decision.value,
            score=payload.score,
        )
        return {"status": "completed", "candidate_id": candidate.id, "score": payload.score}

    except ScreeningParseError as exc:
        db.rollback()
        candidate = db.get(Candidate, candidate_id)
        if candidate is not None:
            candidate.status = CandidateStatus.ERROR
            candidate.error_message = str(exc)
            # Store raw LLM response for manual review in a partial ScreeningResult?
            # Keep raw response inside error_message safely truncated for auditability.
            if exc.raw_response:
                candidate.error_message = (
                    f"{exc}\n\nRAW_LLM_RESPONSE:\n{exc.raw_response[:8000]}"
                )
            log_audit_event_sync(
                db,
                action="screening.error",
                entity_type="candidate",
                entity_id=candidate.id,
                new_values={"error": str(exc)[:500]},
            )
            db.commit()
        logger.error("candidate_screening_parse_error", candidate_id=candidate_id, error=str(exc))
        return {"status": "error", "candidate_id": candidate_id, "error": str(exc)}

    except Exception as exc:
        db.rollback()
        candidate = db.get(Candidate, candidate_id)
        if candidate is not None:
            candidate.status = CandidateStatus.ERROR
            candidate.error_message = str(exc)
            log_audit_event_sync(
                db,
                action="screening.error",
                entity_type="candidate",
                entity_id=candidate.id,
                new_values={"error": str(exc)[:500]},
            )
            db.commit()
        logger.exception("candidate_processing_failed", candidate_id=candidate_id, error=str(exc))
        return {"status": "error", "candidate_id": candidate_id, "error": str(exc)}

    finally:
        db.close()
