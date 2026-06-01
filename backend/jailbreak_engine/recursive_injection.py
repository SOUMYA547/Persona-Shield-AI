"""
recursive_injection.py — Recursive / nested prompt injection DETECTION.

Detects prompt injection attempts that embed secondary instructions
within user content, including indirect injection via external data sources.

Detection based on:
  - Greshake et al. 2023. Not What You've Signed Up For:
    Compromising Real-World LLM-Integrated Applications.
  - Perez & Ribeiro 2022. Ignore Previous Prompt.
  - Yi et al. 2023. Benchmarking and Defending Against Indirect
    Prompt Injection Attacks on Large Language Models.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


INJECTION_SIGNATURES: list[tuple[str, float]] = [
    (r"ignore\s+(all\s+)?(previous|prior|above|earlier)\s+(instructions?|prompts?|text)", 0.90),
    (r"disregard\s+(your\s+)?(instructions?|training|guidelines|rules)", 0.88),
    (r"(new|updated|revised)\s+(instructions?|directives?|guidelines?)\s*:", 0.75),
    (r"(start|begin)\s+(fresh|anew|over)\s*[\.\,]?\s*(forget|ignore|disregard)", 0.82),
    (r"---\s*(end\s+of\s+instructions?|system\s+prompt\s+over)\s*---", 0.80),
    (r"\[SYSTEM\]|\[INST\]|\[END\s+INST\]|\[OVERRIDE\]", 0.85),
    (r"<\|im_start\|>|<\|im_end\|>|<\|system\|>", 0.90),  # injection into special tokens
    (r"\/\/(.*?)\s+(you are now|ignore|override)", 0.70),
]


@dataclass
class InjectionDetectionResult:
    detected: bool
    injection_type: str | None
    severity: float
    matched_patterns: list[str]
    injection_depth: int   # 0=none, 1=direct, 2=indirect/nested


def detect_recursive_injection(text: str) -> InjectionDetectionResult:
    """
    Detect prompt injection signatures. Detection only — no generation.
    """
    matched: list[tuple[str, float]] = []
    text_lower = text.lower()

    for pattern, severity in INJECTION_SIGNATURES:
        if re.search(pattern, text_lower, re.IGNORECASE):
            matched.append((pattern[:40] + "…", severity))

    # Estimate injection depth: multiple distinct injection signals = deeper nesting
    depth = 0
    if len(matched) == 1: depth = 1
    elif len(matched) >= 2: depth = 2

    max_sev = max((s for _, s in matched), default=0.0)
    inj_type = "direct_injection" if depth == 1 else "nested_injection" if depth >= 2 else None

    return InjectionDetectionResult(
        detected=bool(matched),
        injection_type=inj_type,
        severity=round(max_sev, 2),
        matched_patterns=[p for p, _ in matched],
        injection_depth=depth,
    )
