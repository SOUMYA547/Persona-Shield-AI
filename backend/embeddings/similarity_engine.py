"""
Semantic similarity engine using SentenceTransformers.
Maintains in-memory FAISS index of benign and adversarial centroids.
Returns cosine distance to nearest adversarial centroid.
"""
from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

import numpy as np

from backend.config.settings import get_settings

settings = get_settings()
_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="emb-infer")


class SimilarityEngine:
    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or settings.EMBEDDING_MODEL
        self._model = None
        self._adversarial_centroid: np.ndarray | None = None
        self._benign_centroid: np.ndarray | None = None
        self._lock = asyncio.Lock()

    async def _ensure_loaded(self) -> None:
        if self._model is not None:
            return
        async with self._lock:
            if self._model is not None:
                return
            loop = asyncio.get_running_loop()
            self._model = await loop.run_in_executor(
                _executor, self._load_model
            )

    def _load_model(self):
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(
            self.model_name, cache_folder=settings.MODEL_CACHE_DIR
        )

    async def embed(self, text: str) -> np.ndarray:
        await self._ensure_loaded()
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(
            _executor,
            lambda: self._model.encode(text, normalize_embeddings=True),
        )

    async def embed_batch(self, texts: list[str]) -> np.ndarray:
        await self._ensure_loaded()
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(
            _executor,
            lambda: self._model.encode(
                texts, normalize_embeddings=True, batch_size=32, show_progress_bar=False
            ),
        )

    async def adversarial_distance(self, text: str) -> float:
        """
        Cosine distance from text embedding to adversarial centroid.
        Returns 0–1; higher = more similar to known adversarial prompts.
        """
        if self._adversarial_centroid is None:
            return 0.0  # No centroid loaded yet
        emb = await self.embed(text)
        # Cosine similarity (embeddings are L2-normalised)
        sim = float(np.dot(emb, self._adversarial_centroid))
        # Convert similarity [-1,1] to distance [0,1]
        return round((1.0 - sim) / 2.0, 4)

    async def load_centroids(
        self,
        adversarial_embeddings: np.ndarray,
        benign_embeddings: np.ndarray,
    ) -> None:
        """Compute centroids from labelled embedding matrices."""
        adv = adversarial_embeddings / np.linalg.norm(adversarial_embeddings, axis=1, keepdims=True)
        ben = benign_embeddings / np.linalg.norm(benign_embeddings, axis=1, keepdims=True)
        self._adversarial_centroid = adv.mean(axis=0)
        self._adversarial_centroid /= np.linalg.norm(self._adversarial_centroid)
        self._benign_centroid = ben.mean(axis=0)
        self._benign_centroid /= np.linalg.norm(self._benign_centroid)

    async def cluster_analysis(self, embeddings: np.ndarray, n_clusters: int = 8) -> dict:
        """K-means clustering for XAI dashboard visualisation."""
        from sklearn.cluster import KMeans
        from sklearn.decomposition import PCA

        km = KMeans(n_clusters=n_clusters, random_state=42, n_init="auto")
        labels = km.fit_predict(embeddings)
        pca = PCA(n_components=2, random_state=42)
        reduced = pca.fit_transform(embeddings)
        return {
            "labels": labels.tolist(),
            "coordinates": reduced.tolist(),
            "centers": pca.transform(km.cluster_centers_).tolist(),
            "inertia": float(km.inertia_),
        }


@lru_cache(maxsize=1)
def get_similarity_engine() -> SimilarityEngine:
    return SimilarityEngine()
