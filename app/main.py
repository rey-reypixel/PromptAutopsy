import os
import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.batch_service import process_batch
from app.db import get_db
from app.db_models import Result, Run
from app.eval_service import run_single_eval
from app.llm_backend import TargetModelBackend, get_backend
from app.models import (
    BatchAcceptedResponse,
    BatchRequest,
    BatchResponse,
    EvaluateRequest,
    EvaluateResponse,
    HistoryItem,
)
from app.prompts import SEED_PROMPTS

# Schema is owned by Alembic migrations (run via entrypoint.sh before
# this app starts), not created here — see alembic/ and bug_debug.txt
# for why relying on create_all() at startup was a real problem.
app = FastAPI(
    title="PromptAutopsy",
    description="Automated LLM safety evaluation pipeline.",
    version="0.4.0",
)

# All API routes live under /api so the root paths are free for the
# React frontend's client-side routing (both served from this app).
api = APIRouter(prefix="/api")

templates = Jinja2Templates(directory="app/templates")


@api.get("/health")
def health():
    return {"status": "ok"}


@api.get("/prompts")
def list_prompts():
    return SEED_PROMPTS


@api.post("/evaluate", response_model=EvaluateResponse)
def evaluate(
    req: EvaluateRequest,
    backend: TargetModelBackend = Depends(get_backend),
):
    return run_single_eval(req, backend)


@api.post("/batch", response_model=BatchAcceptedResponse, status_code=202)
def batch_evaluate(
    req: BatchRequest,
    background_tasks: BackgroundTasks,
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

    run = Run(total_prompts=len(items), status="pending")
    db.add(run)
    db.commit()
    db.refresh(run)

    background_tasks.add_task(process_batch, str(run.id), items, prompt_ids, backend)

    return BatchAcceptedResponse(
        run_id=str(run.id),
        status=run.status,
        total=len(items),
        created_at=run.created_at,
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
        status=run.status,
        total=run.total_prompts,
        verdict_counts=verdict_counts,
        results=results,
        error=run.error,
    )


@api.get("/report/{run_id}")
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


@api.get("/history", response_model=list[HistoryItem])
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
                status=run.status,
                total_prompts=run.total_prompts,
                verdict_counts=verdict_counts,
            )
        )
    return items


app.include_router(api)

# Serve the built React frontend (frontend/dist, copied to /app/frontend_dist
# in the Docker image) from the same origin as the API — no CORS needed.
# Falls back to index.html for any path so client-side routes (e.g.
# /runs/<id>) work on a direct browser navigation, not just in-app links.
# Skipped entirely if the frontend hasn't been built (e.g. running the
# API alone via `uvicorn app.main:app --reload` without `npm run build`).
FRONTEND_DIST = os.path.join(os.path.dirname(__file__), "..", "frontend_dist")


def resolve_frontend_file(root: str, requested: str) -> Path:
    """Map a request path to a file inside `root`, else index.html.

    The path is client-controlled: "../" segments and absolute paths
    (e.g. a percent-encoded leading slash) must not escape `root`.
    """
    base = Path(root).resolve()
    index = base / "index.html"
    try:
        candidate = (base / requested).resolve()
        if candidate.is_relative_to(base) and candidate.is_file():
            return candidate
    except (OSError, ValueError):  # e.g. null bytes, over-long names
        pass
    return index


def mount_frontend(target: FastAPI, root: str) -> None:
    @target.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str):
        return FileResponse(resolve_frontend_file(root, full_path))


if os.path.isdir(FRONTEND_DIST):
    mount_frontend(app, FRONTEND_DIST)
