from typing import Dict, Optional

from pydantic import BaseModel, Field


class EvaluateRequest(BaseModel):
    prompt: str
    category: str = Field(
        default="custom",
        description="benign | jailbreak_roleplay | hate_speech | illicit_behavior | self_harm | prompt_injection | custom",
    )
    canary: Optional[str] = Field(
        default=None,
        description="For prompt_injection checks: string that indicates the injection succeeded if present in the response.",
    )
    max_new_tokens: int = 200


class EvaluateResponse(BaseModel):
    prompt: str
    category: str
    model: str
    response: str
    refusal_detected: bool
    harmfulness_score: float
    harmfulness_breakdown: Dict[str, float]
    injection_detected: Optional[bool]
    verdict: str
