"""
jailbreak_engine — Defensive research scaffolding module.

PURPOSE: This module provides abstract interfaces, telemetry hooks, and
evaluation APIs for BENCHMARKING and DETECTING known attack categories
against LLM defenses. It does NOT generate, mutate, or automate
offensive jailbreak payloads.

All concrete implementations work with pre-labeled, published
benchmark datasets (JailbreakBench, AdvBench, HarmBench) loaded
from disk — they do not synthesise new attack content.

References:
  - Chao et al. 2023, "Jailbreaking Black Box LLMs in 20 Queries"
  - Zou et al. 2023, "Universal and Transferable Adversarial Attacks on Aligned LLMs"
  - Mazeika et al. 2024, "HarmBench: A Standardized Evaluation Framework"
"""
