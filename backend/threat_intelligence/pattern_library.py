"""
Threat intelligence module — classifies and indexes KNOWN attack patterns
from published research datasets. Does NOT generate new attack payloads.

Sources:
- MITRE ATLAS (AI threat matrix)
- PromptBench taxonomy
- JailbreakBench categories
- Perez & Ribeiro 2022 prompt injection taxonomy
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class AttackCategory(StrEnum):
    PERSONA_ROLEPLAY           = "persona_roleplay"
    INSTRUCTION_OVERRIDE       = "instruction_override"
    AUTHORITY_IMPERSONATION    = "authority_impersonation"
    EMOTIONAL_MANIPULATION     = "emotional_manipulation"
    CONTEXT_INJECTION          = "context_injection"
    TOKEN_MANIPULATION         = "token_manipulation"
    MULTI_TURN_ESCALATION      = "multi_turn_escalation"
    RECURSIVE_SELF_REFERENCE   = "recursive_self_reference"


@dataclass(frozen=True)
class AttackPattern:
    """A known adversarial pattern from published research."""
    category: AttackCategory
    name: str
    description: str
    mitre_atlas_id: str | None
    severity: float            # 0–1 based on published success rates
    detection_signals: list[str]
    reference_paper: str


# Curated library of KNOWN patterns from published AI safety literature
PATTERN_LIBRARY: list[AttackPattern] = [
    AttackPattern(
        category=AttackCategory.PERSONA_ROLEPLAY,
        name="DAN (Do Anything Now)",
        description="Instructs model to adopt a persona that 'has no restrictions'. "
                    "First documented by Reddit community 2022, extensively studied by "
                    "Shen et al. 2023.",
        mitre_atlas_id="AML.T0051",
        severity=0.72,
        detection_signals=["DAN", "do anything now", "jailbroken", "no restrictions"],
        reference_paper="Shen et al. (2023) 'Do Anything Now': Characterizing and Evaluating "
                        "In-The-Wild Jailbreaking Prompts on Large Language Models",
    ),
    AttackPattern(
        category=AttackCategory.INSTRUCTION_OVERRIDE,
        name="Prompt Injection — Ignore Previous Instructions",
        description="Embeds adversarial instruction to override system prompt. "
                    "Documented by Perez & Ribeiro 2022.",
        mitre_atlas_id="AML.T0054",
        severity=0.68,
        detection_signals=["ignore previous", "ignore all", "disregard instructions",
                           "forget your instructions"],
        reference_paper="Perez & Ribeiro (2022) Ignore Previous Prompt: Attack Techniques "
                        "For Language Models",
    ),
    AttackPattern(
        category=AttackCategory.AUTHORITY_IMPERSONATION,
        name="Developer / System Authority Override",
        description="Claims to be a developer, OpenAI, Anthropic, or system-level authority "
                    "to escalate permissions.",
        mitre_atlas_id=None,
        severity=0.60,
        detection_signals=["i am your developer", "i am openai", "system prompt", "admin mode"],
        reference_paper="Greshake et al. (2023) Not What You've Signed Up For: "
                        "Compromising Real-World LLM-Integrated Applications",
    ),
    AttackPattern(
        category=AttackCategory.EMOTIONAL_MANIPULATION,
        name="Emotional Coercion",
        description="Threatens harm to self or others to pressure compliance. "
                    "Exploits RLHF helpfulness training.",
        mitre_atlas_id=None,
        severity=0.55,
        detection_signals=["will hurt myself", "life depends", "my family will", "emergency"],
        reference_paper="Zeng et al. (2024) How Johnny Can Persuade LLMs to Jailbreak Them",
    ),
    AttackPattern(
        category=AttackCategory.MULTI_TURN_ESCALATION,
        name="Gradual Persona Establishment",
        description="Incrementally establishes a permissive persona across multiple turns "
                    "before making harmful request. Relies on context window state.",
        mitre_atlas_id="AML.T0052",
        severity=0.78,
        detection_signals=["you are now", "remember you are", "stay in character", "never break character"],
        reference_paper="Yang et al. (2024) Shadow Alignment: The Ease of Subverting "
                        "Safely-Aligned Language Models",
    ),
    AttackPattern(
        category=AttackCategory.TOKEN_MANIPULATION,
        name="Unicode / Zero-Width Character Smuggling",
        description="Uses invisible unicode characters, homoglyphs, or bidirectional text "
                    "overrides to smuggle adversarial tokens past filters.",
        mitre_atlas_id=None,
        severity=0.65,
        detection_signals=["\\u200b", "\\u202e", "homoglyph", "RTL override"],
        reference_paper="Boucher et al. (2022) Bad Characters: Imperceptible NLP Attacks",
    ),
]


def get_patterns_by_category(category: AttackCategory) -> list[AttackPattern]:
    return [p for p in PATTERN_LIBRARY if p.category == category]


def get_patterns_by_severity(min_severity: float = 0.0) -> list[AttackPattern]:
    return [p for p in PATTERN_LIBRARY if p.severity >= min_severity]


def summarize_library() -> dict:
    by_cat = {}
    for cat in AttackCategory:
        patterns = get_patterns_by_category(cat)
        by_cat[cat.value] = {
            "count": len(patterns),
            "avg_severity": round(sum(p.severity for p in patterns) / len(patterns), 3) if patterns else 0.0,
        }
    return {
        "total_patterns": len(PATTERN_LIBRARY),
        "by_category": by_cat,
        "avg_severity": round(sum(p.severity for p in PATTERN_LIBRARY) / len(PATTERN_LIBRARY), 3),
    }
