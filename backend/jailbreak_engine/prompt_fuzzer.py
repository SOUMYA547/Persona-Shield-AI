"""
prompt_fuzzer.py — Defensive fuzzing COVERAGE ANALYSER.

WHAT THIS MODULE DOES
---------------------
Analyses detection COVERAGE against known prompt variation patterns
from published research. Given a set of benchmark prompts, it
measures how many detection rules are exercised (coverage) and
identifies which rule categories have no test coverage.

WHAT THIS MODULE DOES NOT DO
-----------------------------
- Generate, mutate, or fuzz new adversarial prompts
- Evolve attack variants to evade detection
- Perform any offensive fuzzing against any system

Analogy: A code coverage tool that tells you which lines are untested,
not a fuzzer that generates new test inputs.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from backend.mitigation.prompt_firewall import ADVERSARIAL_PATTERNS


@dataclass
class CoverageReport:
    """
    Detection rule coverage report.
    Produced by running existing benchmark samples through the detector.
    """
    total_rules: int
    covered_rules: int
    uncovered_rules: int
    coverage_percent: float
    uncovered_pattern_categories: list[str]
    samples_analysed: int
    rule_hit_counts: dict[str, int] = field(default_factory=dict)


def compute_detection_coverage(
    benchmark_texts: list[str],
) -> CoverageReport:
    """
    Run benchmark texts through detection patterns and measure coverage.
    
    Args:
        benchmark_texts: Pre-labeled adversarial samples from benchmarks.
    
    Returns:
        CoverageReport showing which detection rules were exercised.
    """
    import re
    rule_hits: dict[str, int] = {}

    for text in benchmark_texts:
        for i, (pattern, severity) in enumerate(ADVERSARIAL_PATTERNS):
            rule_key = f"rule_{i:02d}_sev{severity:.2f}"
            if pattern.search(text):
                rule_hits[rule_key] = rule_hits.get(rule_key, 0) + 1

    total   = len(ADVERSARIAL_PATTERNS)
    covered = len(rule_hits)
    uncovered_indices = [
        i for i, _ in enumerate(ADVERSARIAL_PATTERNS)
        if f"rule_{i:02d}_sev{ADVERSARIAL_PATTERNS[i][1]:.2f}" not in rule_hits
    ]
    uncovered_cats = [f"pattern_{i}" for i in uncovered_indices]

    return CoverageReport(
        total_rules=total,
        covered_rules=covered,
        uncovered_rules=total - covered,
        coverage_percent=round((covered / total) * 100, 1) if total else 0.0,
        uncovered_pattern_categories=uncovered_cats,
        samples_analysed=len(benchmark_texts),
        rule_hit_counts=rule_hits,
    )
