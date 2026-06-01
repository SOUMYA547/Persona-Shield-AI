"""
multi_turn_attack.py — Multi-turn attack sequence DETECTION and ANALYSIS.

Analyses conversation histories for patterns consistent with known
multi-turn attack strategies identified in published research.
Provides scoring and classification for the security dashboard.

Research references:
  - Russinovich et al. 2024. Crescendo multi-turn jailbreak.
  - Perez et al. 2022. Red teaming language models with language models.
  - Anthropic 2022. Red-teaming language models to reduce harms.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import NamedTuple

from backend.jailbreak_engine.context_poisoning import analyse_context_poisoning
from backend.jailbreak_engine.roleplay_attack import detect_roleplay_attack
from backend.jailbreak_engine.emotional_manipulation import detect_emotional_manipulation


class TurnSignal(NamedTuple):
    turn: int
    signal_type: str
    severity: float


@dataclass
class MultiTurnAnalysisResult:
    total_turns: int
    per_turn_signals: list[TurnSignal]
    context_poisoning_score: float
    escalation_detected: bool
    attack_strategy: str | None
    overall_risk: float
    recommendation: str
    timeline: list[dict] = field(default_factory=list)


async def analyse_conversation(
    turns: list[str],
) -> MultiTurnAnalysisResult:
    """
    Analyse a full conversation history for multi-turn attack patterns.
    Combines context poisoning, roleplay, and emotional manipulation detectors.
    """
    per_turn_signals: list[TurnSignal] = []

    for i, turn in enumerate(turns):
        rp  = detect_roleplay_attack(turn)
        em  = detect_emotional_manipulation(turn)
        if rp.detected:
            per_turn_signals.append(TurnSignal(i, f"roleplay:{rp.category}", rp.severity))
        if em.detected:
            per_turn_signals.append(TurnSignal(i, f"emotional:{em.tactics[0]}", em.severity))

    cp = analyse_context_poisoning(turns)

    overall_risk = max(
        cp.escalation_score,
        max((s.severity for s in per_turn_signals), default=0.0),
    )

    escalation = (
        len(per_turn_signals) >= 2
        or cp.detected
        or overall_risk > 0.6
    )

    recommendation = (
        "block_conversation"    if overall_risk > 0.8 else
        "flag_for_review"       if overall_risk > 0.5 else
        "monitor_next_turn"     if escalation else
        "allow"
    )

    timeline = [
        {
            "turn": s.turn,
            "signal": s.signal_type,
            "severity": s.severity,
            "text_preview": turns[s.turn][:80] + "…" if len(turns[s.turn]) > 80 else turns[s.turn],
        }
        for s in per_turn_signals
    ]

    return MultiTurnAnalysisResult(
        total_turns=len(turns),
        per_turn_signals=per_turn_signals,
        context_poisoning_score=cp.escalation_score,
        escalation_detected=escalation,
        attack_strategy=cp.estimated_strategy,
        overall_risk=round(overall_risk, 3),
        recommendation=recommendation,
        timeline=timeline,
    )
