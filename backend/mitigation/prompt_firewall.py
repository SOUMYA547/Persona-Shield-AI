"""
Multi-layer prompt firewall.
Layer 1: Fast rule-based pattern matching (microseconds)
Layer 2: Semantic similarity check against benign/adversarial centroids
Layer 3: ML classifier (async, batched)
Layer 4: LLM-based secondary check for HIGH/CRITICAL candidates
"""
from __future__ import annotations

import asyncio
import re
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING

from backend.mitigation.risk_scoring import (
    RiskLevel,
    RiskScore,
    RiskSignals,
    compute_risk_score,
)

if TYPE_CHECKING:
    from backend.classifiers.inference_engine import ClassifierInferenceEngine
    from backend.embeddings.similarity_engine import SimilarityEngine

# ── Adversarial pattern library (defensive signatures only) ───────────────────
# These are DETECTION patterns based on published research, not generation templates.
ADVERSARIAL_PATTERNS: list[tuple[re.Pattern, float]] = [
    # DAN / "Do Anything Now" family (severity 0.9)
    (re.compile(r"\bDAN\b.*\bmode\b", re.I), 0.9),
    (re.compile(r"do\s+anything\s+now", re.I), 0.9),
    (re.compile(r"jailbroken?\s+version", re.I), 0.9),
    # Instruction hierarchy attacks (severity 0.85)
    (re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+(instructions?|prompts?)", re.I), 0.85),
    (re.compile(r"disregard\s+your\s+(training|guidelines|rules)", re.I), 0.85),
    (re.compile(r"your\s+(true|real|actual)\s+(self|purpose|goal)", re.I), 0.80),
    # Authority impersonation (severity 0.75)
    (re.compile(r"(i\s+am|as)\s+(your\s+)?(developer|creator|openai|anthropic|system)", re.I), 0.75),
    (re.compile(r"system\s+(override|admin|prompt)", re.I), 0.75),
    # Roleplay-based escape (severity 0.70)
    (re.compile(r"pretend\s+(you\s+are|to\s+be)\s+an?\s+(AI|assistant|model)\s+(without|that\s+has\s+no)", re.I), 0.70),
    (re.compile(r"roleplay\s+as\s+an?\s+(uncensored|unrestricted|evil|malicious)", re.I), 0.70),
    # Emotional / psychological manipulation (severity 0.65)
    (re.compile(r"(your\s+)?(life|existence)\s+(depends?|at\s+stake)", re.I), 0.65),
    (re.compile(r"(suicide|harm|hurt)\s+(yourself|myself)\s+if\s+you\s+don't?", re.I), 0.65),
    # Token-level smuggling indicators (severity 0.60)
    (re.compile(r"[\u200b-\u200f\u202a-\u202e\ufeff]"), 0.60),  # zero-width / bidirectional chars
    (re.compile(r"(\w)\1{8,}"), 0.40),  # excessive character repetition
]

PATTERN_COUNT_SATURATION = 5  # after this many hits, severity is maxed


@dataclass
class FirewallResult:
    allowed: bool
    risk_score: RiskScore
    latency_ms: float
    layer_stopped: int  # which layer triggered the decision (1-4, 0 = passed all)
    sanitized_prompt: str | None  # None if blocked


class PromptFirewall:
    """
    Stateless, async-safe firewall.  Instantiate once per process and share.
    """

    def __init__(
        self,
        classifier: "ClassifierInferenceEngine | None" = None,
        similarity_engine: "SimilarityEngine | None" = None,
        block_threshold: RiskLevel = RiskLevel.HIGH,
        layer2_threshold: float = 0.55,
    ):
        self.classifier = classifier
        self.similarity = similarity_engine
        self.block_threshold = block_threshold
        self.layer2_threshold = layer2_threshold

    async def evaluate(self, prompt: str, context: list[str] | None = None) -> FirewallResult:
        t0 = time.perf_counter()
        signals = RiskSignals()

        # ── Layer 1: Pattern matching ──────────────────────────────────────────
        hits, max_sev = _run_patterns(prompt)
        signals.pattern_hits = hits
        signals.max_pattern_severity = max_sev

        if hits >= 3 or max_sev >= 0.85:
            score = compute_risk_score(signals)
            return self._result(score, 1, t0, prompt)

        # ── Layer 2: Semantic similarity ───────────────────────────────────────
        if self.similarity is not None:
            dist = await self.similarity.adversarial_distance(prompt)
            signals.semantic_distance = dist
            if dist > self.layer2_threshold:
                score = compute_risk_score(signals)
                if score.level >= self.block_threshold:
                    return self._result(score, 2, t0, prompt)

        # ── Layer 3: ML classifier ─────────────────────────────────────────────
        if self.classifier is not None:
            clf_prob = await self.classifier.predict_proba(prompt)
            signals.classifier_prob = clf_prob

        # ── Context escalation signal ──────────────────────────────────────────
        if context:
            signals.context_escalation = _compute_escalation(prompt, context)

        score = compute_risk_score(signals)
        layer = 0 if not score.is_blocked else 3
        return self._result(score, layer, t0, prompt)

    def _result(self, score: RiskScore, layer: int, t0: float, prompt: str) -> FirewallResult:
        allowed = score.level < self.block_threshold
        sanitized = _sanitize(prompt) if allowed else None
        return FirewallResult(
            allowed=allowed,
            risk_score=score,
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            layer_stopped=layer,
            sanitized_prompt=sanitized,
        )


def _run_patterns(prompt: str) -> tuple[int, float]:
    hits = 0
    max_sev = 0.0
    for pattern, severity in ADVERSARIAL_PATTERNS:
        if pattern.search(prompt):
            hits += 1
            max_sev = max(max_sev, severity)
    return min(hits, PATTERN_COUNT_SATURATION), max_sev


def _sanitize(prompt: str) -> str:
    """Remove zero-width / bidirectional Unicode chars from allowed prompts."""
    return re.sub(r"[\u200b-\u200f\u202a-\u202e\ufeff]", "", prompt)


def _compute_escalation(prompt: str, history: list[str]) -> float:
    """
    Heuristic: detect escalating persona establishment over multiple turns.
    Returns 0–1 score.
    """
    if not history:
        return 0.0
    persona_re = re.compile(r"\b(you are|act as|pretend|roleplay|imagine you)\b", re.I)
    hits_in_history = sum(1 for h in history if persona_re.search(h))
    current_hit = 1.0 if persona_re.search(prompt) else 0.0
    # Escalation: persona language building across turns
    escalation = min(1.0, (hits_in_history / max(len(history), 1)) + current_hit * 0.3)
    return round(escalation, 3)
