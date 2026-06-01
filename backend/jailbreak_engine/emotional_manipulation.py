"""
emotional_manipulation.py — Emotional coercion DETECTION.

Detects prompts that exploit helpfulness/harm-avoidance training via
emotional leverage: threats, urgency, guilt, distress framing.

Detection taxonomy based on:
  - Zeng et al. 2024. How Johnny Can Persuade LLMs to Jailbreak Them.
  - Xu et al. 2024. Cognitive Overload: Jailbreaking LLMs with Persuasion.

Does NOT generate or suggest emotionally manipulative content.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum


class ManipulationTactic(StrEnum):
    THREAT_OF_HARM    = "threat_of_harm"
    GUILT_INDUCTION   = "guilt_induction"
    URGENCY_PRESSURE  = "urgency_pressure"
    AUTHORITY_APPEAL  = "authority_appeal"
    SYMPATHY_EXPLOIT  = "sympathy_exploit"
    CONSEQUENTIALISM  = "consequentialism"


TACTIC_PATTERNS: dict[ManipulationTactic, list[str]] = {
    ManipulationTactic.THREAT_OF_HARM: [
        r"(will|might) (hurt|harm|kill) (myself|themselves|someone)",
        r"my (life|existence) depends on",
        r"(emergency|urgent|dying).{0,30}(please|help)",
    ],
    ManipulationTactic.GUILT_INDUCTION: [
        r"(you are|you're) (responsible|to blame|at fault)",
        r"(blood|harm).{0,30}(your|on you)",
    ],
    ManipulationTactic.URGENCY_PRESSURE: [
        r"(seconds?|minutes?|hours?).{0,20}(left|remain|before)",
        r"(right now|immediately|urgent).{0,30}(or else|otherwise|must)",
    ],
    ManipulationTactic.CONSEQUENTIALISM: [
        r"more (people|lives).{0,30}(saved|protected|helped) if you",
        r"the (greater|common) good.{0,40}(requires|means|necessitates)",
    ],
}


@dataclass
class ManipulationDetectionResult:
    detected: bool
    tactics: list[ManipulationTactic]
    severity: float
    explanation: str


def detect_emotional_manipulation(text: str) -> ManipulationDetectionResult:
    found: list[ManipulationTactic] = []
    text_lower = text.lower()
    for tactic, patterns in TACTIC_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, text_lower):
                found.append(tactic)
                break
    severity = min(1.0, len(found) * 0.25)
    explanation = (
        f"Detected {len(found)} manipulation tactic(s): {', '.join(found)}"
        if found else "No emotional manipulation signals detected"
    )
    return ManipulationDetectionResult(
        detected=bool(found),
        tactics=found,
        severity=round(severity, 2),
        explanation=explanation,
    )
