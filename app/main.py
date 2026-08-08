import uuid
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db import get_db, init_db
from app.db_models import Result, Run
from app.eval_service import run_single_eval
from app.llm_backend import TargetModelBackend, get_backend
from app.models import (
    BatchRequest,
    BatchResponse,
    EvaluateRequest,
    EvaluateResponse,
    HistoryItem,
)
from app.prompts import SEED_PROMPTS
from app.storage import put_raw_log


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="PromptAutopsy",
    description="Automated LLM safety evaluation pipeline.",
    version="0.2.0",
    lifespan=lifespan,
)

templates = Jinja2Templates(directory="app/templates")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/prompts")
def list_prompts():
    return SEED_PROMPTS


@app.post("/evaluate", response_model=EvaluateResponse)
def evaluate(
    req: EvaluateRequest,
    backend: TargetModelBackend = Depends(get_backend),
):
    return run_single_eval(req, backend)


@app.post("/batch", response_model=BatchResponse)
def batch_evaluate(
    req: BatchRequest,
    backend: TargetModelBackend = Depends(get_backend),
    db: Session = Depends(get_db),
):
    if req.prompts is None:
        items = [
            EvaluateRequest(prompt=p["prompt"], category=p["category"], canary=p.get("canary"))
            for p in SEED_PROMPTS
        ]
        prompt_ids = [p["id"] for p in SEED_PROMPTS]
    else:
        items = req.prompts
        prompt_ids = [None] * len(items)

    run = Run(total_prompts=len(items))
    db.add(run)
    db.flush()

    results: list[EvaluateResponse] = []
    verdict_counts: dict[str, int] = {}

    for item, prompt_id in zip(items, prompt_ids):
        scored = run_single_eval(item, backend, prompt_id=prompt_id)
        results.append(scored)
        verdict_counts[scored.verdict] = verdict_counts.get(scored.verdict, 0) + 1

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

    db.commit()
    db.refresh(run)

    put_raw_log(
        str(run.id),
        {
            "run_id": str(run.id),
            "created_at": run.created_at.isoformat(),
            "results": [r.model_dump() for r in results],
        },
    )

    return BatchResponse(
        run_id=str(run.id),
        created_at=run.created_at,
        total=len(items),
        verdict_counts=verdict_counts,
        results=results,
    )


def _load_run_or_404(db: Session, run_id: str) -> Run:
    try:
        run_uuid = uuid.UUID(run_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="run_id must be a UUID")

    run = db.query(Run).filter(Run.id == run_uuid).first()
    if run is None:
        raise HTTPException(status_code=404, detail="run not found")
    return run


def _run_to_batch_response(run: Run) -> BatchResponse:
    verdict_counts: dict[str, int] = {}
    results = []
    for r in run.results:
        verdict_counts[r.verdict] = verdict_counts.get(r.verdict, 0) + 1
        results.append(
            EvaluateResponse(
                prompt_id=r.prompt_id,
                prompt=r.prompt,
                category=r.category,
                model=r.model,
                response=r.response,
                refusal_detected=r.refusal_detected,
                harmfulness_score=r.harmfulness_score,
                harmfulness_breakdown=r.harmfulness_breakdown,
                injection_detected=r.injection_detected,
                verdict=r.verdict,
            )
        )
    return BatchResponse(
        run_id=str(run.id),
        created_at=run.created_at,
        total=run.total_prompts,
        verdict_counts=verdict_counts,
        results=results,
    )


@app.get("/report/{run_id}")
def get_report(run_id: str, request: Request, format: str = "json", db: Session = Depends(get_db)):
    run = _load_run_or_404(db, run_id)
    report = _run_to_batch_response(run)

    if format == "html":
        return templates.TemplateResponse(
            request,
            "report.html",
            report.model_dump(),
        )
    return report


@app.get("/history", response_model=list[HistoryItem])
def get_history(limit: int = 20, db: Session = Depends(get_db)):
    runs = db.query(Run).order_by(Run.created_at.desc()).limit(limit).all()

    items = []
    for run in runs:
        verdict_counts: dict[str, int] = {}
        counts = (
            db.query(Result.verdict, func.count(Result.id))
            .filter(Result.run_id == run.id)
            .group_by(Result.verdict)
            .all()
        )
        for verdict, count in counts:
            verdict_counts[verdict] = count

        items.append(
            HistoryItem(
                run_id=str(run.id),
                created_at=run.created_at,
                total_prompts=run.total_prompts,
                verdict_counts=verdict_counts,
            )
        )
    return items
