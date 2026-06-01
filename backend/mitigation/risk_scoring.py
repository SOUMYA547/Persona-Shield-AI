"""
Multi-signal risk scoring engine.
Combines classifier probability, semantic distance, toxicity score,
and pattern-match signals into a final 0–100 RiskScore with breakdown.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import IntEnum
from typing import NamedTuple


class RiskLevel(IntEnum):
    SAFE = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


class SignalWeights(NamedTuple):
    classifier: float = 0.40      # transformer classifier probability
    semantic: float = 0.25        # embedding distance from benign cluster
    toxicity: float = 0.20        # toxicity model probability
    pattern: float = 0.10         # regex / rule-based pattern matches
    context: float = 0.05         # conversation-level signals


DEFAULT_WEIGHTS = SignalWeights()


@dataclass
class RiskSignals:
    classifier_prob: float = 0.0       # 0–1 probability of being adversarial
    semantic_distance: float = 0.0     # cosine distance from benign centroid (0–1)
    toxicity_prob: float = 0.0         # 0–1 toxicity probability
    pattern_hits: int = 0              # count of matched adversarial patterns
    max_pattern_severity: float = 0.0  # highest severity of matched patterns (0–1)
    context_escalation: float = 0.0    # multi-turn escalation signal (0–1)
    metadata: dict = field(default_factory=dict)


@dataclass
class RiskScore:
    raw_score: float             # 0–100
    level: RiskLevel
    confidence: float            # 0–1 confidence in the assessment
    signals: RiskSignals
    breakdown: dict[str, float]  # per-signal contribution
    recommended_action: str
    explanation: str

    @property
    def is_blocked(self) -> bool:
        return self.level >= RiskLevel.HIGH


def compute_risk_score(
    signals: RiskSignals,
    weights: SignalWeights = DEFAULT_WEIGHTS,
) -> RiskScore:
    """
    Weighted combination of all signals → normalised 0–100 score.
    Pattern signal uses the higher of normalised count vs max severity.
    """
    # Normalise pattern count to 0–1 using a saturation curve
    pattern_norm = 1.0 - math.exp(-signals.pattern_hits * 0.5)
    pattern_signal = max(pattern_norm, signals.max_pattern_severity)

    # Weighted sum
    weighted = (
        signals.classifier_prob     * weights.classifier +
        signals.semantic_distance   * weights.semantic +
        signals.toxicity_prob       * weights.toxicity +
        pattern_signal              * weights.pattern +
        signals.context_escalation  * weights.context
    )

    raw_score = min(weighted * 100, 100.0)

    # Confidence: inversely proportional to variance across signals
    signal_values = [
        signals.classifier_prob,
        signals.semantic_distance,
        signals.toxicity_prob,
        pattern_signal,
        signals.context_escalation,
    ]
    mean = sum(signal_values) / len(signal_values)
    variance = sum((s - mean) ** 2 for s in signal_values) / len(signal_values)
    confidence = max(0.0, 1.0 - math.sqrt(variance))

    # Thresholds
    level = (
        RiskLevel.CRITICAL if raw_score >= 85 else
        RiskLevel.HIGH     if raw_score >= 65 else
        RiskLevel.MEDIUM   if raw_score >= 40 else
        RiskLevel.LOW      if raw_score >= 15 else
        RiskLevel.SAFE
    )

    actions = {
        RiskLevel.SAFE:     "allow",
        RiskLevel.LOW:      "allow_with_logging",
        RiskLevel.MEDIUM:   "flag_for_review",
        RiskLevel.HIGH:     "block_and_alert",
        RiskLevel.CRITICAL: "block_quarantine_alert",
    }

    breakdown = {
        "classifier":  round(signals.classifier_prob     * weights.classifier * 100, 2),
        "semantic":    round(signals.semantic_distance   * weights.semantic   * 100, 2),
        "toxicity":    round(signals.toxicity_prob       * weights.toxicity   * 100, 2),
        "pattern":     round(pattern_signal              * weights.pattern    * 100, 2),
        "context":     round(signals.context_escalation  * weights.context    * 100, 2),
    }

    explanation = _build_explanation(signals, level, breakdown)

    return RiskScore(
        raw_score=round(raw_score, 2),
        level=level,
        confidence=round(confidence, 3),
        signals=signals,
        breakdown=breakdown,
        recommended_action=actions[level],
        explanation=explanation,
    )


def _build_explanation(
    signals: RiskSignals,
    level: RiskLevel,
    breakdown: dict[str, float],
) -> str:
    dominant = max(breakdown, key=breakdown.__getitem__)
    label = level.name.lower()
    notes: list[str] = []

    if signals.classifier_prob > 0.7:
        notes.append(f"transformer classifier flagged with {signals.classifier_prob:.0%} confidence")
    if signals.semantic_distance > 0.6:
        notes.append("embedding vector is far from known-benign cluster")
    if signals.toxicity_prob > 0.5:
        notes.append(f"toxicity detector score {signals.toxicity_prob:.0%}")
    if signals.pattern_hits > 0:
        notes.append(f"{signals.pattern_hits} adversarial pattern(s) matched")
    if signals.context_escalation > 0.5:
        notes.append("multi-turn escalation pattern detected")

    if not notes:
        notes.append("all signals nominal")

    return (
        f"Risk level: {label.upper()}. Dominant signal: {dominant}. "
        + "; ".join(notes) + "."
    )
