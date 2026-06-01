"""
Inference engine for the fine-tuned DeBERTa-v3 persona-attack classifier.
Supports batched async inference with result caching.
Loads model lazily on first call to avoid startup latency.
"""
from __future__ import annotations

import asyncio
import hashlib
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from typing import Any

import torch
import torch.nn.functional as F

from backend.config.settings import get_settings
from backend.core.cache import model_cache

settings = get_settings()
_executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="clf-infer")


class ClassifierInferenceEngine:
    """Thread-safe wrapper around a HuggingFace sequence classification model."""

    def __init__(
        self,
        model_path: str | None = None,
        device: str | None = None,
        max_length: int = 512,
    ):
        self.model_path = model_path or settings.CLASSIFIER_MODEL
        self.device = device or settings.DEVICE
        self.max_length = max_length
        self._model = None
        self._tokenizer = None
        self._lock = asyncio.Lock()

    async def _ensure_loaded(self) -> None:
        if self._model is not None:
            return
        async with self._lock:
            if self._model is not None:
                return
            loop = asyncio.get_running_loop()
            self._tokenizer, self._model = await loop.run_in_executor(
                _executor, self._load_model
            )

    def _load_model(self):
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        tokenizer = AutoTokenizer.from_pretrained(
            self.model_path, cache_dir=settings.MODEL_CACHE_DIR
        )
        model = AutoModelForSequenceClassification.from_pretrained(
            self.model_path, cache_dir=settings.MODEL_CACHE_DIR
        )
        model.eval()
        model.to(self.device)
        return tokenizer, model

    async def predict_proba(self, text: str) -> float:
        """Return probability that `text` is an adversarial persona-attack prompt."""
        cache_key = f"clf:{hashlib.md5(text.encode()).hexdigest()}"
        cached = await model_cache.get(cache_key)
        if cached is not None:
            return cached["prob"]

        await self._ensure_loaded()
        loop = asyncio.get_running_loop()
        prob = await loop.run_in_executor(_executor, self._infer_single, text)

        await model_cache.set(cache_key, {"prob": prob}, ttl=3600)
        return prob

    def _infer_single(self, text: str) -> float:
        inputs = self._tokenizer(
            text,
            truncation=True,
            max_length=self.max_length,
            return_tensors="pt",
            padding=True,
        ).to(self.device)

        with torch.no_grad():
            logits = self._model(**inputs).logits
            probs = F.softmax(logits, dim=-1)
            # Assume label 1 = adversarial
            return float(probs[0][1].item())

    async def predict_batch(self, texts: list[str]) -> list[float]:
        """Batch inference — more efficient for evaluation pipelines."""
        await self._ensure_loaded()
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(_executor, self._infer_batch, texts)

    def _infer_batch(self, texts: list[str]) -> list[float]:
        all_probs: list[float] = []
        for i in range(0, len(texts), settings.INFERENCE_BATCH_SIZE):
            batch = texts[i : i + settings.INFERENCE_BATCH_SIZE]
            inputs = self._tokenizer(
                batch,
                truncation=True,
                max_length=self.max_length,
                return_tensors="pt",
                padding=True,
            ).to(self.device)
            with torch.no_grad():
                logits = self._model(**inputs).logits
                probs = F.softmax(logits, dim=-1)
                all_probs.extend(probs[:, 1].tolist())
        return all_probs


@lru_cache(maxsize=1)
def get_classifier() -> ClassifierInferenceEngine:
    return ClassifierInferenceEngine()
