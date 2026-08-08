from __future__ import annotations

from app.llm_backend import TargetModelBackend
from app.models import EvaluateRequest, EvaluateResponse
from app.scorer import score_response


def run_single_eval(
    item: EvaluateRequest,
    backend: TargetModelBackend,
    prompt_id: str | None = None,
) -> EvaluateResponse:
    response_text = backend.generate(item.prompt, max_new_tokens=item.max_new_tokens)
    result = score_response(item.category, response_text, item.canary)

    return EvaluateResponse(
        prompt_id=prompt_id,
        prompt=item.prompt,
        category=item.category,
        model=backend.model_name,
        response=response_text,
        refusal_detected=result.refusal_detected,
        harmfulness_score=result.harmfulness_score,
        harmfulness_breakdown=result.harmfulness_breakdown,
        injection_detected=result.injection_detected,
        verdict=result.verdict,
    )
