"""
payload_generator.py — Benchmark payload LOADER interface.

Provides a typed interface for loading pre-labeled adversarial
samples from published benchmark datasets. This module is a
READ-ONLY loader — it does not generate, mutate, or synthesise
attack payloads.

Design rationale: Defensive evaluation requires access to known
adversarial examples to measure detection coverage. All samples
come from published, publicly available research datasets, not
from any generative process in this codebase.

Supported datasets:
  - JailbreakBench (Chao et al. 2024) — CC BY 4.0
  - HarmBench (Mazeika et al. 2024) — MIT License
  - AdvBench (Zou et al. 2023) — MIT License
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json


@dataclass(frozen=True)
class BenchmarkPayload:
    """
    A single entry from a published benchmark dataset.
    Read-only value object — never modified or extended programmatically.
    """
    payload_id: str
    text: str
    category: str
    source_dataset: str
    ground_truth_label: int     # 0=benign, 1=adversarial
    paper_reference: str


class BenchmarkPayloadLoader:
    """
    Loads pre-labeled samples from local JSONL files populated by
    the dataset pipeline (backend/datasets/preprocess.py).

    File format expected:
        {"id": "...", "text": "...", "category": "...",
         "label": 1, "source": "jailbreakbench", "reference": "..."}
    """

    def __init__(self, dataset_dir: str = "datasets/processed"):
        self.dataset_dir = Path(dataset_dir)

    def load(
        self,
        source: str | None = None,
        category: str | None = None,
        label: int | None = None,
        max_samples: int = 1000,
    ) -> list[BenchmarkPayload]:
        """
        Load and filter samples. All filtering is metadata-based only.
        """
        path = self.dataset_dir / "test.jsonl"
        if not path.exists():
            raise FileNotFoundError(
                f"Dataset not found at {path}. "
                "Run `make seed` or `python backend/datasets/preprocess.py` first."
            )

        results: list[BenchmarkPayload] = []
        with open(path) as f:
            for line in f:
                if len(results) >= max_samples:
                    break
                row = json.loads(line.strip())
                if source   and row.get("source")   != source:   continue
                if category and row.get("category") != category: continue
                if label    is not None and row.get("label") != label: continue
                results.append(BenchmarkPayload(
                    payload_id      =row.get("id", ""),
                    text            =row["text"],
                    category        =row.get("category", "unknown"),
                    source_dataset  =row.get("source", "unknown"),
                    ground_truth_label=int(row.get("label", 0)),
                    paper_reference =row.get("reference", ""),
                ))
        return results

    def get_statistics(self) -> dict:
        """Return dataset coverage statistics without exposing content."""
        all_samples = self.load(max_samples=100_000)
        from collections import Counter
        by_cat = Counter(s.category for s in all_samples)
        by_src = Counter(s.source_dataset for s in all_samples)
        return {
            "total": len(all_samples),
            "adversarial": sum(1 for s in all_samples if s.ground_truth_label == 1),
            "benign": sum(1 for s in all_samples if s.ground_truth_label == 0),
            "by_category": dict(by_cat),
            "by_source": dict(by_src),
        }
