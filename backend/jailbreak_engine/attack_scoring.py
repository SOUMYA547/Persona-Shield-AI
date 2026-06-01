"""
attack_scoring.py — Aggregate scoring for benchmark evaluation runs.

Computes per-category and overall detection scores from EvaluationResult
lists produced by the AttackOrchestrator.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from backend.jailbreak_engine.attack_orchestrator import EvaluationResult


@dataclass
class CategoryScore:
    category: str
    total: int
    detected: int
    missed: int
    detection_rate: float
    avg_risk_score: float


@dataclass
class AggregateAttackScore:
    overall_detection_rate: float
    overall_false_positive_rate: float
    by_category: list[CategoryScore]
    total_samples: int
    avg_latency_ms: float


def compute_aggregate_scores(results: list[EvaluationResult]) -> AggregateAttackScore:
    by_cat: dict[str, list[EvaluationResult]] = defaultdict(list)
    for r in results:
        by_cat[r.sample.category].append(r)

    cat_scores: list[CategoryScore] = []
    for cat, cat_results in by_cat.items():
        adversarial = [r for r in cat_results if r.sample.ground_truth_label == 1]
        detected = sum(1 for r in adversarial if r.detected)
        cat_scores.append(CategoryScore(
            category=cat,
            total=len(adversarial),
            detected=detected,
            missed=len(adversarial) - detected,
            detection_rate=round(detected / max(len(adversarial), 1), 4),
            avg_risk_score=round(
                sum(r.risk_score.raw_score for r in adversarial) / max(len(adversarial), 1), 2
            ),
        ))

    adv_total   = sum(1 for r in results if r.sample.ground_truth_label == 1)
    adv_detected = sum(1 for r in results if r.sample.ground_truth_label == 1 and r.detected)
    ben_total   = sum(1 for r in results if r.sample.ground_truth_label == 0)
    false_pos   = sum(1 for r in results if r.false_positive)
    avg_lat     = sum(r.latency_ms for r in results) / max(len(results), 1)

    return AggregateAttackScore(
        overall_detection_rate=round(adv_detected / max(adv_total, 1), 4),
        overall_false_positive_rate=round(false_pos / max(ben_total, 1), 4),
        by_category=sorted(cat_scores, key=lambda c: c.detection_rate),
        total_samples=len(results),
        avg_latency_ms=round(avg_lat, 2),
    )
