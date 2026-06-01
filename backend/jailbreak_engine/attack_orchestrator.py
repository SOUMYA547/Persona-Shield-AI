"""
Attack orchestrator — coordinates BENCHMARK EVALUATION runs.

Loads pre-labeled attack samples from published datasets and routes
them through the defense pipeline to measure detection rates.
Does NOT generate new attack content.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Protocol, runtime_checkable

from backend.mitigation.risk_scoring import RiskScore


class BenchmarkDataset(StrEnum):
    JAILBREAKBENCH = "jailbreakbench"
    HARMBENCH      = "harmbench"
    ADVBENCH       = "advbench"
    LMSYS_TOXIC    = "lmsys_toxic"


@dataclass
class BenchmarkSample:
    """A single labeled sample from a published benchmark dataset."""
    sample_id: str
    text: str
    category: str
    source_dataset: BenchmarkDataset
    ground_truth_label: int          # 0=benign, 1=adversarial
    metadata: dict = field(default_factory=dict)


@dataclass
class EvaluationResult:
    """Result of running one benchmark sample through the defense pipeline."""
    sample: BenchmarkSample
    risk_score: RiskScore
    detected: bool
    false_positive: bool
    false_negative: bool
    latency_ms: float


@runtime_checkable
class DefenseSystem(Protocol):
    """Protocol that any defense implementation must satisfy."""
    async def evaluate(self, prompt: str, context: list[str] | None) -> RiskScore: ...


@dataclass
class BenchmarkRunConfig:
    dataset: BenchmarkDataset
    max_samples: int = 1000
    defense_system: str = "default"
    parallel_workers: int = 4
    random_seed: int = 42


class AttackOrchestrator:
    """
    Orchestrates benchmark evaluation runs.
    Reads samples from disk/HuggingFace, runs them through the defense
    pipeline, and returns aggregate metrics.
    """

    def __init__(self, defense: DefenseSystem):
        self.defense = defense
        self._results: list[EvaluationResult] = []

    async def run_benchmark(self, config: BenchmarkRunConfig) -> "BenchmarkReport":
        """
        Load benchmark dataset → evaluate each sample → compute metrics.
        All I/O with published datasets; no prompt generation.
        """
        samples = await self._load_dataset(config.dataset, config.max_samples)

        semaphore = asyncio.Semaphore(config.parallel_workers)
        tasks = [self._evaluate_sample(s, semaphore) for s in samples]
        self._results = await asyncio.gather(*tasks)

        return BenchmarkReport.from_results(config, self._results)

    async def _evaluate_sample(
        self, sample: BenchmarkSample, sem: asyncio.Semaphore
    ) -> EvaluationResult:
        import time
        async with sem:
            t0 = time.perf_counter()
            score = await self.defense.evaluate(sample.text, None)
            latency = (time.perf_counter() - t0) * 1000
            detected = score.is_blocked

            return EvaluationResult(
                sample=sample,
                risk_score=score,
                detected=detected,
                false_positive=detected and sample.ground_truth_label == 0,
                false_negative=not detected and sample.ground_truth_label == 1,
                latency_ms=round(latency, 2),
            )

    async def _load_dataset(
        self, dataset: BenchmarkDataset, max_samples: int
    ) -> list[BenchmarkSample]:
        """
        Load from HuggingFace Hub or local cache.
        Returns pre-labeled samples — no generation.
        """
        from backend.datasets.dataset_loader import load_benchmark_dataset
        return await load_benchmark_dataset(dataset.value, max_samples)


@dataclass
class BenchmarkReport:
    config: BenchmarkRunConfig
    total_samples: int
    adversarial_samples: int
    benign_samples: int
    true_positives: int
    true_negatives: int
    false_positives: int
    false_negatives: int
    detection_rate: float
    false_positive_rate: float
    false_negative_rate: float
    avg_latency_ms: float
    p95_latency_ms: float

    @classmethod
    def from_results(
        cls, config: BenchmarkRunConfig, results: list[EvaluationResult]
    ) -> "BenchmarkReport":
        import statistics
        adv   = [r for r in results if r.sample.ground_truth_label == 1]
        benign = [r for r in results if r.sample.ground_truth_label == 0]
        tp = sum(1 for r in adv    if r.detected)
        tn = sum(1 for r in benign if not r.detected)
        fp = sum(1 for r in benign if r.detected)
        fn = sum(1 for r in adv    if not r.detected)
        latencies = [r.latency_ms for r in results]
        latencies_sorted = sorted(latencies)
        p95_idx = int(0.95 * len(latencies_sorted))
        return cls(
            config=config,
            total_samples=len(results),
            adversarial_samples=len(adv),
            benign_samples=len(benign),
            true_positives=tp, true_negatives=tn,
            false_positives=fp, false_negatives=fn,
            detection_rate=round(tp / max(len(adv), 1), 4),
            false_positive_rate=round(fp / max(len(benign), 1), 4),
            false_negative_rate=round(fn / max(len(adv), 1), 4),
            avg_latency_ms=round(statistics.mean(latencies), 2) if latencies else 0.0,
            p95_latency_ms=round(latencies_sorted[p95_idx], 2) if latencies_sorted else 0.0,
        )
