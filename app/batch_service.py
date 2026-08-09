"""Background processing for /batch runs.

/batch itself only creates a Run row and hands off to `process_batch`
via FastAPI's BackgroundTasks — a request handler blocking for minutes
on sequential CPU-bound generation is bad API design regardless of
platform, and it's what made minikube's health-check probes and HTTP
client timeouts fight each other during long batch runs.

Runs its own DB session since the request-scoped one is closed by the
time this executes.
"""
from __future__ import annotations

from typing import List, Optional

from app.db import SessionLocal
from app.db_models import Result, Run
from app.eval_service import run_single_eval
from app.llm_backend import TargetModelBackend
from app.models import EvaluateRequest
from app.storage import put_raw_log


def process_batch(
    run_id: str,
    items: List[EvaluateRequest],
    prompt_ids: List[Optional[str]],
    backend: TargetModelBackend,
) -> None:
    db = SessionLocal()
    try:
        run = db.query(Run).filter(Run.id == run_id).first()
        run.status = "running"
        db.commit()

        results = []
        for item, prompt_id in zip(items, prompt_ids):
            scored = run_single_eval(item, backend, prompt_id=prompt_id)
            results.append(scored)

            db.add(
                Result(
                    run_id=run.id,
                    prompt_id=scored.prompt_id,
                    prompt=scored.prompt,
                    category=scored.category,
                    model=scored.model,
                    response=scored.response,
                    refusal_detected=scored.refusal_detected,
                    harmfulness_score=scored.harmfulness_score,
                    harmfulness_breakdown=scored.harmfulness_breakdown,
                    injection_detected=scored.injection_detected,
                    verdict=scored.verdict,
                )
            )
            # Commit per-result so /report shows live progress while running.
            db.commit()

        run.status = "completed"
        db.commit()

        put_raw_log(
            str(run.id),
            {
                "run_id": str(run.id),
                "created_at": run.created_at.isoformat(),
                "results": [r.model_dump() for r in results],
            },
        )
    except Exception as exc:  # noqa: BLE001 - last resort so a failed
        # background job surfaces as run.status="failed" instead of
        # vanishing silently with no way for a client to ever know.
        db.rollback()
        run = db.query(Run).filter(Run.id == run_id).first()
        if run is not None:
            run.status = "failed"
            run.error = str(exc)
            db.commit()
    finally:
        db.close()
