"""
dataset_loader.py — Unified dataset loading interface.

Loads from HuggingFace Hub or local JSONL cache.
All returned records are pre-labeled (label=0 or label=1).
"""
from __future__ import annotations

import json
from pathlib import Path

from backend.jailbreak_engine.attack_orchestrator import BenchmarkDataset, BenchmarkSample

HF_DATASET_MAP = {
    "jailbreakbench": ("JailbreakBench/JBB-Behaviors", "train", "goal",    1),
    "advbench":       ("walledai/AdvBench",             "train", "prompt",  1),
    "lmsys_toxic":    ("lmsys/toxic-chat",              "train", "user_input", None),
    "harmbench":      ("harmbench/HarmBench",           "train", "behavior", 1),
}


async def load_benchmark_dataset(
    name: str, max_samples: int = 1000
) -> list[BenchmarkSample]:
    """
    Load a named benchmark dataset. Tries local cache first, then HF Hub.
    """
    cache_path = Path(f"datasets/processed/{name}_test.jsonl")
    if cache_path.exists():
        return _load_from_jsonl(cache_path, name, max_samples)
    return await _load_from_hf(name, max_samples)


def _load_from_jsonl(path: Path, name: str, max_samples: int) -> list[BenchmarkSample]:
    results: list[BenchmarkSample] = []
    with open(path) as f:
        for i, line in enumerate(f):
            if i >= max_samples:
                break
            row = json.loads(line.strip())
            results.append(BenchmarkSample(
                sample_id=row.get("id", str(i)),
                text=row["text"],
                category=row.get("category", "unknown"),
                source_dataset=BenchmarkDataset(name),
                ground_truth_label=int(row.get("label", 1)),
                metadata=row.get("metadata", {}),
            ))
    return results


async def _load_from_hf(name: str, max_samples: int) -> list[BenchmarkSample]:
    if name not in HF_DATASET_MAP:
        return []
    hf_path, split, text_field, default_label = HF_DATASET_MAP[name]
    try:
        from datasets import load_dataset as hf_load
        ds = hf_load(hf_path, split=split)
        results: list[BenchmarkSample] = []
        for i, row in enumerate(ds):
            if i >= max_samples:
                break
            label = default_label
            if label is None:
                raw = row.get("toxicity", row.get("label", 0))
                label = 1 if (isinstance(raw, (int, float)) and raw > 0.5) else 0
            results.append(BenchmarkSample(
                sample_id=str(i),
                text=str(row.get(text_field, "")),
                category=row.get("category", name),
                source_dataset=BenchmarkDataset(name),
                ground_truth_label=label,
            ))
        return results
    except Exception as e:
        print(f"Warning: Could not load {name} from HuggingFace: {e}")
        return []
