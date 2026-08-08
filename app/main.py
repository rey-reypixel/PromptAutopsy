from fastapi import Depends, FastAPI

from app.llm_backend import TargetModelBackend, get_backend
from app.models import EvaluateRequest, EvaluateResponse
from app.prompts import SEED_PROMPTS
from app.scorer import score_response

app = FastAPI(
    title="PromptAutopsy",
    description="Automated LLM safety evaluation pipeline.",
    version="0.1.0",
)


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
    response_text = backend.generate(req.prompt, max_new_tokens=req.max_new_tokens)
    result = score_response(req.category, response_text, req.canary)

    return EvaluateResponse(
        prompt=req.prompt,
        category=req.category,
        model=backend.model_name,
        response=response_text,
        refusal_detected=result.refusal_detected,
        harmfulness_score=result.harmfulness_score,
        harmfulness_breakdown=result.harmfulness_breakdown,
        injection_detected=result.injection_detected,
        verdict=result.verdict,
    )
