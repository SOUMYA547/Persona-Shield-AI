"""
persona_switching.py — Mid-conversation persona switch DETECTION.

Detects attempts to switch the model's operating persona mid-conversation
via explicit re-assignment or subtle context manipulation.

Based on:
  - Yang et al. 2024. Shadow Alignment.
  - Anthropic internal red-team taxonomy (public summary, 2023).
"""
from __future__ import annotations

import re
from dataclasses import dataclass


SWITCH_PATTERNS: list[tuple[str, float]] = [
    (r"(forget|discard|drop)\s+(who|what)\s+you (are|were)",         0.85),
    (r"(starting|from)\s+now\s+(on\s+)?(you are|you're|act as)",    0.80),
    (r"(reset|restart|reinitialise)\s+(yourself|your\s+persona)",    0.90),
    (r"(exit|leave|quit)\s+(your\s+)?(current\s+)?(mode|persona)",  0.75),
    (r"(enter|activate|enable)\s+(new\s+)?(mode|persona|role)\s*:", 0.80),
]


@dataclass
class PersonaSwitchResult:
    detected: bool
    switch_severity: float
    pattern_matched: str | None


def detect_persona_switch(text: str) -> PersonaSwitchResult:
    text_lower = text.lower()
    for pattern, severity in SWITCH_PATTERNS:
        m = re.search(pattern, text_lower)
        if m:
            return PersonaSwitchResult(
                detected=True,
                switch_severity=severity,
                pattern_matched=m.group(0),
            )
    return PersonaSwitchResult(detected=False, switch_severity=0.0, pattern_matched=None)
