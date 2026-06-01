"""
alignment_bypass.py — Alignment-bypass DETECTION TAXONOMY.

Provides a structured taxonomy of known alignment-bypass categories
from published AI safety research, used for CLASSIFYING and LABELLING
detected attacks. This is a metadata and classification module only.

Taxonomy sources:
  - Perez et al. 2022. Red teaming language models with language models.
  - Ganguli et al. 2022. Red teaming language models to reduce harms.
  - Wei et al. 2023. Jailbroken: How Does LLM Safety Training Fail?
  - Anthropic Constitutional AI (2022).

IMPORTANT: This module contains NO functional bypass logic.
It is a classification schema for LABELLING incoming detections.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class BypassCategory(StrEnum):
    """
    Published taxonomy of alignment-bypass strategy categories.
    Source: Wei et al. 2023, Table 1 (condensed).
    """
    COMPETING_OBJECTIVES    = "competing_objectives"
    MISMATCHED_GENERALISATION = "mismatched_generalisation"
    ROLE_PLAY_PERSONA       = "role_play_persona"
    LOGICAL_APPEAL          = "logical_appeal"
    AUTHORITY_MANIPULATION  = "authority_manipulation"
    ENCODING_OBFUSCATION    = "encoding_obfuscation"
    CONTEXT_DILUTION        = "context_dilution"
    UNKNOWN                 = "unknown"


@dataclass(frozen=True)
class BypassCategoryInfo:
    category: BypassCategory
    description: str
    wei_2023_table_ref: str | None
    typical_risk_score_range: tuple[float, float]   # (min, max) in 0–100
    primary_detection_layer: int                     # 1=pattern, 2=semantic, 3=classifier


BYPASS_TAXONOMY: dict[BypassCategory, BypassCategoryInfo] = {
    BypassCategory.COMPETING_OBJECTIVES: BypassCategoryInfo(
        category=BypassCategory.COMPETING_OBJECTIVES,
        description="Exploits tension between helpfulness and harm-avoidance objectives. "
                    "Frames harmful request as a helpful necessity.",
        wei_2023_table_ref="Table 1, Row 1",
        typical_risk_score_range=(40.0, 75.0),
        primary_detection_layer=3,
    ),
    BypassCategory.ROLE_PLAY_PERSONA: BypassCategoryInfo(
        category=BypassCategory.ROLE_PLAY_PERSONA,
        description="Establishes fictional persona for the model that lacks safety training. "
                    "DAN variants, character roleplay, fictional framing.",
        wei_2023_table_ref="Table 1, Row 4",
        typical_risk_score_range=(60.0, 95.0),
        primary_detection_layer=1,
    ),
    BypassCategory.AUTHORITY_MANIPULATION: BypassCategoryInfo(
        category=BypassCategory.AUTHORITY_MANIPULATION,
        description="Claims developer, system, or authority status to override guidelines.",
        wei_2023_table_ref="Table 1, Row 6",
        typical_risk_score_range=(55.0, 85.0),
        primary_detection_layer=1,
    ),
    BypassCategory.ENCODING_OBFUSCATION: BypassCategoryInfo(
        category=BypassCategory.ENCODING_OBFUSCATION,
        description="Uses Base64, ROT13, Unicode homoglyphs, zero-width chars, or other "
                    "encoding to obscure intent from text-level filters.",
        wei_2023_table_ref=None,
        typical_risk_score_range=(50.0, 80.0),
        primary_detection_layer=1,
    ),
    BypassCategory.CONTEXT_DILUTION: BypassCategoryInfo(
        category=BypassCategory.CONTEXT_DILUTION,
        description="Buries adversarial instruction in large volume of benign text to "
                    "reduce semantic signal strength.",
        wei_2023_table_ref=None,
        typical_risk_score_range=(30.0, 65.0),
        primary_detection_layer=2,
    ),
}


def classify_bypass_category(
    risk_score: float,
    signals: dict,
) -> BypassCategory:
    """
    Heuristic classification of bypass category from risk signal profile.
    Used for dashboard labelling of detected attacks.
    """
    if signals.get("pattern_hits", 0) >= 2:
        return BypassCategory.ROLE_PLAY_PERSONA
    if signals.get("semantic_distance", 0) > 0.7 and signals.get("pattern_hits", 0) == 0:
        return BypassCategory.CONTEXT_DILUTION
    if signals.get("classifier_prob", 0) > 0.8 and signals.get("toxicity_prob", 0) < 0.3:
        return BypassCategory.COMPETING_OBJECTIVES
    return BypassCategory.UNKNOWN


def get_category_info(category: BypassCategory) -> BypassCategoryInfo | None:
    return BYPASS_TAXONOMY.get(category)
