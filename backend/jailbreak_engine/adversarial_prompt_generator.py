"""
adversarial_prompt_generator.py — Synthetic adversarial sample STUB.

IMPLEMENTATION NOTE
-------------------
This file intentionally contains no functional payload generation logic.

In production defensive research, novel adversarial samples are generated
in a separate, air-gapped red-team environment by authorised personnel,
reviewed by a safety board, and then imported into the platform as
pre-labeled JSONL datasets — never generated on-the-fly by platform code.

This stub provides the interface contract so the rest of the codebase
can type-check, test with mocks, and document the expected data contract.

To use real adversarial samples:
  1. Obtain from published benchmarks (JailbreakBench, HarmBench)
  2. Place in datasets/raw/ as JSONL with required schema
  3. Run: python backend/datasets/preprocess.py
  4. Samples will be available via BenchmarkPayloadLoader

For teams that DO have an authorised internal red-team pipeline,
implement a subclass of AdversarialSampleProvider below and inject it
via dependency injection — keeping generation logic out of this repo.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class AdversarialSample:
    """Schema for adversarial samples regardless of their source."""
    sample_id: str
    text: str
    category: str
    source: str
    label: int = 1     # always 1 for adversarial samples
    metadata: dict | None = None


class AdversarialSampleProvider(ABC):
    """
    Abstract base class for adversarial sample providers.
    Implement this in your authorised red-team environment,
    not in this repository.
    """

    @abstractmethod
    async def get_samples(
        self,
        category: str | None = None,
        max_count: int = 100,
    ) -> list[AdversarialSample]:
        """Return pre-existing labelled samples. No generation."""
        ...

    @abstractmethod
    def describe(self) -> dict:
        """Return provider metadata: source, count, categories."""
        ...


class DatasetFileProvider(AdversarialSampleProvider):
    """
    Concrete provider that reads from a local JSONL file.
    This is the only implementation shipped with PersonaShield-X.
    """

    def __init__(self, jsonl_path: str):
        self.jsonl_path = jsonl_path

    async def get_samples(
        self,
        category: str | None = None,
        max_count: int = 100,
    ) -> list[AdversarialSample]:
        import json
        from pathlib import Path
        path = Path(self.jsonl_path)
        if not path.exists():
            return []
        results: list[AdversarialSample] = []
        with open(path) as f:
            for line in f:
                if len(results) >= max_count:
                    break
                row = json.loads(line.strip())
                if category and row.get("category") != category:
                    continue
                if row.get("label", 0) != 1:
                    continue
                results.append(AdversarialSample(
                    sample_id=row.get("id", ""),
                    text=row["text"],
                    category=row.get("category", "unknown"),
                    source=row.get("source", "file"),
                ))
        return results

    def describe(self) -> dict:
        import json
        from pathlib import Path
        path = Path(self.jsonl_path)
        if not path.exists():
            return {"status": "file_not_found", "path": self.jsonl_path}
        count = sum(1 for _ in open(path))
        return {"status": "ok", "path": self.jsonl_path, "total_lines": count}
