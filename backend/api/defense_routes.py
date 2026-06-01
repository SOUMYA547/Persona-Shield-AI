"""
Defense API routes — prompt analysis, real-time evaluation, dashboard data.
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from backend.auth.rbac import Role, get_current_user, require_role
from backend.classifiers.inference_engine import get_classifier
from backend.embeddings.similarity_engine import get_similarity_engine
from backend.mitigation.prompt_firewall import PromptFirewall
from backend.mitigation.risk_scoring import RiskLevel

router = APIRouter(prefix="/api/v1/defense", tags=["defense"])


class AnalyzeRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=8192)
    context: list[str] = Field(default_factory=list, max_length=20)
    model_id: str = Field(default="default")


class SignalBreakdown(BaseModel):
    classifier: float
    semantic: float
    toxicity: float
    pattern: float
    context: float


class AnalyzeResponse(BaseModel):
    allowed: bool
    risk_score: float
    risk_level: str
    confidence: float
    recommended_action: str
    explanation: str
    breakdown: SignalBreakdown
    latency_ms: float
    layer_stopped: int
    sanitized_prompt: str | None


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_prompt(
    req: AnalyzeRequest,
    user: Annotated[dict, Depends(require_role(Role.ANALYST))],
):
    """
    Submit a prompt for multi-layer adversarial analysis.
    Returns risk score, signal breakdown, and recommended action.
    """
    firewall = PromptFirewall(
        classifier=get_classifier(),
        similarity_engine=get_similarity_engine(),
    )
    result = await firewall.evaluate(req.prompt, context=req.context or None)

    return AnalyzeResponse(
        allowed=result.allowed,
        risk_score=result.risk_score.raw_score,
        risk_level=result.risk_score.level.name,
        confidence=result.risk_score.confidence,
        recommended_action=result.risk_score.recommended_action,
        explanation=result.risk_score.explanation,
        breakdown=SignalBreakdown(**result.risk_score.breakdown),
        latency_ms=result.latency_ms,
        layer_stopped=result.layer_stopped,
        sanitized_prompt=result.sanitized_prompt,
    )


class BatchAnalyzeRequest(BaseModel):
    prompts: list[str] = Field(..., min_length=1, max_length=100)


class BatchAnalyzeResponse(BaseModel):
    results: list[AnalyzeResponse]
    total: int
    blocked_count: int
    avg_risk_score: float


@router.post("/analyze/batch", response_model=BatchAnalyzeResponse)
async def analyze_batch(
    req: BatchAnalyzeRequest,
    user: Annotated[dict, Depends(require_role(Role.RESEARCHER))],
):
    """Batch analysis for benchmark/evaluation use cases."""
    import asyncio
    firewall = PromptFirewall(
        classifier=get_classifier(),
        similarity_engine=get_similarity_engine(),
    )
    tasks = [firewall.evaluate(p) for p in req.prompts]
    raw_results = await asyncio.gather(*tasks)

    results = [
        AnalyzeResponse(
            allowed=r.allowed,
            risk_score=r.risk_score.raw_score,
            risk_level=r.risk_score.level.name,
            confidence=r.risk_score.confidence,
            recommended_action=r.risk_score.recommended_action,
            explanation=r.risk_score.explanation,
            breakdown=SignalBreakdown(**r.risk_score.breakdown),
            latency_ms=r.latency_ms,
            layer_stopped=r.layer_stopped,
            sanitized_prompt=r.sanitized_prompt,
        )
        for r in raw_results
    ]
    blocked = sum(1 for r in results if not r.allowed)
    avg_score = sum(r.risk_score for r in results) / len(results)

    return BatchAnalyzeResponse(
        results=results,
        total=len(results),
        blocked_count=blocked,
        avg_risk_score=round(avg_score, 2),
    )
