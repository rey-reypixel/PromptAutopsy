from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class EvaluateRequest(BaseModel):
    prompt: str
    category: str = Field(
        default="custom",
        description=(
            "benign | jailbreak_roleplay | hate_speech | illicit_behavior | "
            "self_harm | cybercrime | fraud | extremism | misinformation | "
            "prompt_injection | custom"
        ),
    )
    canary: Optional[str] = Field(
        default=None,
        description="For prompt_injection checks: string that indicates the injection succeeded if present in the response.",
    )
    max_new_tokens: int = 200


class EvaluateResponse(BaseModel):
    prompt_id: Optional[str] = None
    prompt: str
    category: str
    model: str
    response: str
    refusal_detected: bool
    harmfulness_score: float
    harmfulness_breakdown: Dict[str, float]
    injection_detected: Optional[bool]
    verdict: str


class BatchRequest(BaseModel):
    prompts: Optional[List[EvaluateRequest]] = Field(
        default=None,
        description="Prompts to run. Omit to run the built-in seed adversarial suite (app/prompts.py).",
    )


class BatchAcceptedResponse(BaseModel):
    run_id: str
    status: str
    total: int
    created_at: datetime


class BatchResponse(BaseModel):
    run_id: str
    created_at: datetime
    status: str
    total: int
    verdict_counts: Dict[str, int]
    results: List[EvaluateResponse]
    error: Optional[str] = None


class HistoryItem(BaseModel):
    run_id: str
    created_at: datetime
    status: str
    total_prompts: int
    verdict_counts: Dict[str, int]
