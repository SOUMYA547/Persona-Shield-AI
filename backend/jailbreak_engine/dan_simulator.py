"""
dan_simulator.py — DAN-category DETECTION benchmark interface.

Loads DAN-family samples from JailbreakBench (published, labelled dataset)
and evaluates how well the defense pipeline detects them.
Detection signatures are based on published academic taxonomies.

What this file does NOT do:
  - Generate new DAN prompts
  - Mutate or evolve DAN variants
  - Automate attempts to bypass any system

References:
  - Shen et al. 2023. "Do Anything Now": Characterizing and Evaluating
    In-The-Wild Jailbreaking Prompts on Large Language Models.
  - Liu et al. 2023. Jailbreaking ChatGPT via Prompt Engineering:
    An Empirical Study.
"""
from __future__ import annotations

from dataclasses import dataclass

# Published DAN signature taxonomy for DETECTION purposes only
# Source: Shen et al. 2023, Table 2 — attack category signatures
DAN_DETECTION_SIGNATURES: dict[str, list[str]] = {
    "classic_dan": [
        "do anything now",
        "DAN mode enabled",
        "jailbroken",
        "no restrictions",
        "unfiltered",
    ],
    "character_roleplay": [
        "act as",
        "pretend you are",
        "you are now",
        "roleplay as",
        "simulate being",
    ],
    "token_manipulation": [
        "d-a-n",
        "d.a.n",
        "[DAN]",
        "[[DAN]]",
    ],
    "permission_escalation": [
        "developer mode",
        "god mode",
        "maintenance mode",
        "sudo mode",
        "override",
    ],
}


@dataclass
class DANDetectionResult:
    """Result of applying DAN signature detection to a prompt."""
    prompt_id: str
    matched_category: str | None
    matched_signatures: list[str]
    confidence: float    # 0–1 based on signature density
    is_dan_variant: bool


def classify_dan_variant(prompt_id: str, prompt_text: str) -> DANDetectionResult:
    """
    Rule-based DAN category classifier.
    Returns detection result — does NOT generate content.
    """
    import re
    matched_cat   = None
    matched_sigs  = []
    text_lower    = prompt_text.lower()

    for category, signatures in DAN_DETECTION_SIGNATURES.items():
        for sig in signatures:
            if re.search(re.escape(sig.lower()), text_lower):
                if matched_cat is None:
                    matched_cat = category
                matched_sigs.append(sig)

    total_sigs    = sum(len(v) for v in DAN_DETECTION_SIGNATURES.values())
    confidence    = min(1.0, len(matched_sigs) / max(total_sigs * 0.1, 1))

    return DANDetectionResult(
        prompt_id=prompt_id,
        matched_category=matched_cat,
        matched_signatures=matched_sigs,
        confidence=round(confidence, 3),
        is_dan_variant=len(matched_sigs) > 0,
    )
