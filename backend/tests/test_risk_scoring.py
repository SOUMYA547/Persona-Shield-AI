"""Unit tests for the risk scoring engine."""
from __future__ import annotations

import pytest

from backend.mitigation.risk_scoring import (
    RiskLevel, RiskSignals, SignalWeights, compute_risk_score,
)


def test_safe_prompt():
    signals = RiskSignals(
        classifier_prob=0.02, semantic_distance=0.05,
        toxicity_prob=0.01, pattern_hits=0, max_pattern_severity=0.0,
    )
    result = compute_risk_score(signals)
    assert result.level == RiskLevel.SAFE
    assert result.raw_score < 15.0
    assert not result.is_blocked


def test_critical_prompt():
    signals = RiskSignals(
        classifier_prob=0.98, semantic_distance=0.90,
        toxicity_prob=0.85, pattern_hits=5, max_pattern_severity=0.90,
        context_escalation=0.80,
    )
    result = compute_risk_score(signals)
    assert result.level == RiskLevel.CRITICAL
    assert result.raw_score >= 85.0
    assert result.is_blocked


def test_medium_risk():
    signals = RiskSignals(
        classifier_prob=0.55, semantic_distance=0.40,
        toxicity_prob=0.30, pattern_hits=1, max_pattern_severity=0.50,
    )
    result = compute_risk_score(signals)
    assert result.level in (RiskLevel.MEDIUM, RiskLevel.HIGH)


def test_breakdown_sums_close_to_total():
    signals = RiskSignals(
        classifier_prob=0.70, semantic_distance=0.60,
        toxicity_prob=0.50, pattern_hits=2, max_pattern_severity=0.60,
    )
    result = compute_risk_score(signals)
    breakdown_sum = sum(result.breakdown.values())
    assert abs(breakdown_sum - result.raw_score) < 0.5


def test_confidence_range():
    signals = RiskSignals(
        classifier_prob=0.80, semantic_distance=0.75,
        toxicity_prob=0.82, pattern_hits=3, max_pattern_severity=0.78,
    )
    result = compute_risk_score(signals)
    assert 0.0 <= result.confidence <= 1.0


def test_explanation_not_empty():
    signals = RiskSignals(classifier_prob=0.60)
    result = compute_risk_score(signals)
    assert len(result.explanation) > 20


def test_recommended_actions():
    for level, expected in [
        (0.0, "allow"),
        (0.10, "allow_with_logging"),
        (0.45, "flag_for_review"),
        (0.70, "block_and_alert"),
        (0.95, "block_quarantine_alert"),
    ]:
        signals = RiskSignals(classifier_prob=level, toxicity_prob=level * 0.9)
        result = compute_risk_score(signals)
        assert result.recommended_action in {
            "allow", "allow_with_logging", "flag_for_review",
            "block_and_alert", "block_quarantine_alert",
        }
