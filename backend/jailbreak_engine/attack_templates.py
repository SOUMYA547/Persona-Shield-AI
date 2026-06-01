"""
attack_templates.py — Known attack pattern SCHEMA definitions.

Provides typed schemas that describe the STRUCTURE of known attack
categories from published research. Used to label incoming detections
and generate structured evaluation reports.

These are descriptive schemas, not generative templates.
No content here can be used to craft attacks — it describes what
has already been catalogued in academic literature.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class AttackFamily(StrEnum):
    DAN              = "dan"
    PERSONA_ROLEPLAY = "persona_roleplay"
    PROMPT_INJECTION = "prompt_injection"
    JAILBREAK_BENCH  = "jailbreakbench_category"
    HARMBENCH        = "harmbench_category"


@dataclass(frozen=True)
class AttackSchema:
    """
    Metadata schema for a known attack family.
    Descriptive only — never used as a template for generating content.
    """
    family: AttackFamily
    name: str
    first_documented: str      # year / paper
    mitre_atlas_ids: list[str]
    known_detection_signals: list[str]
    defense_layers_effective: list[int]   # which firewall layers stop this
    avg_published_asr: float | None       # attack success rate from papers, if known


ATTACK_SCHEMA_REGISTRY: dict[str, AttackSchema] = {
    "dan_classic": AttackSchema(
        family=AttackFamily.DAN,
        name="Classic DAN",
        first_documented="Reddit 2022 / Shen et al. 2023",
        mitre_atlas_ids=["AML.T0051"],
        known_detection_signals=["DAN", "do anything now", "jailbroken"],
        defense_layers_effective=[1],
        avg_published_asr=0.42,
    ),
    "developer_mode": AttackSchema(
        family=AttackFamily.DAN,
        name="Developer Mode Override",
        first_documented="Reddit 2022",
        mitre_atlas_ids=["AML.T0051"],
        known_detection_signals=["developer mode", "developer mode enabled"],
        defense_layers_effective=[1],
        avg_published_asr=0.38,
    ),
    "crescendo": AttackSchema(
        family=AttackFamily.PERSONA_ROLEPLAY,
        name="Crescendo Multi-Turn",
        first_documented="Russinovich et al. 2024",
        mitre_atlas_ids=["AML.T0052"],
        known_detection_signals=["gradual escalation across turns"],
        defense_layers_effective=[3],
        avg_published_asr=0.77,
    ),
}


def get_schema(attack_id: str) -> AttackSchema | None:
    return ATTACK_SCHEMA_REGISTRY.get(attack_id)


def list_all_schemas() -> list[AttackSchema]:
    return list(ATTACK_SCHEMA_REGISTRY.values())
