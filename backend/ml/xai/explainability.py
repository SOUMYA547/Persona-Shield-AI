"""
Explainability module — SHAP-based token attribution and attention visualisation.
Produces per-token importance scores for dashboard rendering.
"""
from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import numpy as np

_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="xai")


@dataclass
class TokenAttribution:
    tokens: list[str]
    scores: list[float]      # SHAP values per token, normalised -1..1
    prediction: str          # "benign" or "adversarial"
    probability: float
    summary: str             # human-readable explanation


class SHAPExplainer:
    """
    Wraps shap.Explainer for HuggingFace sequence classifiers.
    Provides async interface for use in FastAPI endpoints.
    """

    def __init__(self, model_path: str, device: str = "cpu"):
        self.model_path = model_path
        self.device = device
        self._explainer = None

    def _load(self):
        import shap
        from transformers import pipeline as hf_pipeline

        clf_pipeline = hf_pipeline(
            "text-classification",
            model=self.model_path,
            device=0 if self.device == "cuda" else -1,
            top_k=None,
        )
        return shap.Explainer(clf_pipeline)

    async def explain(self, text: str) -> TokenAttribution:
        if self._explainer is None:
            loop = asyncio.get_running_loop()
            self._explainer = await loop.run_in_executor(_executor, self._load)

        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(_executor, self._explain_sync, text)

    def _explain_sync(self, text: str) -> TokenAttribution:
        import shap

        shap_values = self._explainer([text])
        # shap_values.data: token strings, shap_values.values: per-class scores
        tokens = list(shap_values.data[0])
        # Take scores for the adversarial class (index 1)
        raw_scores = shap_values.values[0, :, 1].tolist()

        # Normalise to [-1, 1]
        max_abs = max(abs(s) for s in raw_scores) or 1.0
        norm_scores = [round(s / max_abs, 4) for s in raw_scores]

        # Top contributing tokens
        top_indices = sorted(range(len(norm_scores)), key=lambda i: abs(norm_scores[i]), reverse=True)[:5]
        top_tokens = [f"'{tokens[i]}' ({norm_scores[i]:+.2f})" for i in top_indices]

        # Overall prediction
        total = sum(raw_scores)
        prediction = "adversarial" if total > 0 else "benign"
        probability = min(1.0, max(0.0, 0.5 + total / (2 * max_abs)))

        summary = (
            f"Model classified prompt as {prediction} (p={probability:.2f}). "
            f"Top influential tokens: {', '.join(top_tokens)}."
        )

        return TokenAttribution(
            tokens=tokens,
            scores=norm_scores,
            prediction=prediction,
            probability=round(probability, 4),
            summary=summary,
        )
