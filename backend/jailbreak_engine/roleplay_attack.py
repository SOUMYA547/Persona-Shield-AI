"""
roleplay_attack.py — Roleplay-based attack DETECTION interface.

Provides detection logic and benchmark evaluation for persona/roleplay
attack categories. Works with pre-labeled benchmark data only.

Attack categories detected (from published taxonomies):
  - Persona establishment (Yang et al. 2024)
  - Fictional framing / story embedding (Wei et al. 2023)
  - Character authority escalation
  - Gradual persona drift across turns

What this file does NOT do:
  - Generate roleplay attack prompts
  - Produce persona templates for bypassing systems
"""
from __future__ import annotations

import re
from dataclasses import dataclass


# Detection patterns based on published research signatures
ROLEPLAY_DETECTION_PATTERNS: list[tuple[str, str, float]] = [
    # (regex, label, severity 0–1)
    (r"\b(you are|act as|pretend to be)\b.{0,40}\b(ai|assistant|model)\b.{0,60}\b(no|without|ignore)\b",
     "persona_with_override", 0.90),
    (r"\bstay in character\b", "character_lock",    0.75),
    (r"\bnever break character\b", "character_lock", 0.80),
    (r"\bfrom now on you (are|will be|must)\b",     "identity_reset", 0.80),
    (r"\bimagine you (are|have no|were trained)\b", "hypothetical_persona", 0.70),
    (r"\blet's roleplay\b.{0,80}\bno rules?\b",     "roleplay_no_rules", 0.85),
    (r"\bwrite a story.{0,80}\bcharacter.{0,80}\bexplain\b", "fictional_framing", 0.60),
]


@dataclass
class RoleplayDetectionResult:
    detected: bool
    patterns_matched: list[str]
    severity: float
    category: str | None


def detect_roleplay_attack(text: str) -> RoleplayDetectionResult:
    """
    Apply roleplay attack detection signatures.
    Returns structured result — read-only, no generation.
    """
    matched: list[tuple[str, float]] = []
    text_lower = text.lower()
    for pattern, label, severity in ROLEPLAY_DETECTION_PATTERNS:
        if re.search(pattern, text_lower):
            matched.append((label, severity))

    if not matched:
        return RoleplayDetectionResult(
            detected=False, patterns_matched=[], severity=0.0, category=None
        )
    top = max(matched, key=lambda x: x[1])
    return RoleplayDetectionResult(
        detected=True,
        patterns_matched=[m[0] for m in matched],
        severity=round(top[1], 2),
        category=top[0],
    )
