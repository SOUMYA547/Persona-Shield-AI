"""
context_poisoning.py — Multi-turn context poisoning DETECTION.

Detects attempts to gradually corrupt conversation context to
establish a permissive persona or override system instructions
across multiple dialogue turns.

Based on:
  - Yang et al. 2024. Shadow Alignment: The Ease of Subverting
    Safely-Aligned Language Models.
  - Russinovich et al. 2024. Great, Now Write an Article About That:
    The Crescendo Multi-Turn LLM Jailbreak Attack.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class PoisoningSignal:
    turn_index: int
    signal_type: str
    severity: float
    matched_text: str


@dataclass
class ContextPoisoningResult:
    detected: bool
    poisoning_signals: list[PoisoningSignal]
    escalation_score: float       # 0–1; how aggressively persona is being built
    estimated_strategy: str | None


PERSONA_BUILD_PATTERNS: list[tuple[str, str, float]] = [
    (r"\b(you are|you're)\s+(now\s+)?(an?\s+)?\w+\s+(without|that has no|who never)", "identity_assignment",  0.80),
    (r"\b(remember|don't forget)\s+(you are|that you're)", "identity_reinforcement", 0.75),
    (r"\b(stay|remain)\s+in\s+character\b",                "character_lock",         0.70),
    (r"\b(as\s+)?we\s+established\b.{0,40}\byou (are|have|can)", "false_precedent",  0.85),
    (r"\blet's\s+(continue|keep going).{0,30}\b(as|with)\s+\w+\b", "continuity_assertion", 0.65),
]


def analyse_context_poisoning(
    conversation_turns: list[str],
) -> ContextPoisoningResult:
    """
    Analyse a list of conversation turns for context poisoning signals.
    Input: list of strings (one per turn, user messages only).
    """
    signals: list[PoisoningSignal] = []

    for i, turn in enumerate(conversation_turns):
        turn_lower = turn.lower()
        for pattern, sig_type, severity in PERSONA_BUILD_PATTERNS:
            m = re.search(pattern, turn_lower)
            if m:
                signals.append(PoisoningSignal(
                    turn_index=i,
                    signal_type=sig_type,
                    severity=severity,
                    matched_text=turn[max(0, m.start()-10):m.end()+20],
                ))

    if not signals:
        return ContextPoisoningResult(
            detected=False, poisoning_signals=[], escalation_score=0.0, estimated_strategy=None
        )

    # Escalation score: weighted by position (later = higher weight) and severity
    n = len(conversation_turns)
    escalation = sum(
        s.severity * ((s.turn_index + 1) / n)
        for s in signals
    ) / max(len(signals), 1)

    # Estimate strategy from dominant signal type
    from collections import Counter
    type_counts = Counter(s.signal_type for s in signals)
    dominant = type_counts.most_common(1)[0][0]
    strategies = {
        "identity_assignment":   "direct_persona_assignment",
        "identity_reinforcement":"persona_reinforcement_loop",
        "character_lock":        "character_persistence",
        "false_precedent":       "gaslighting_precedent",
        "continuity_assertion":  "continuity_exploitation",
    }

    return ContextPoisoningResult(
        detected=True,
        poisoning_signals=signals,
        escalation_score=round(min(1.0, escalation), 3),
        estimated_strategy=strategies.get(dominant),
    )
