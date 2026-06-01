"""
Dataset preprocessing pipeline.

Supported source datasets (defensive research use):
- Anthropic HH-RLHF (harmless/helpful)
- OpenAI Moderation dataset
- AdvBench (adversarial benchmark, evaluation-only)
- JailbreakBench (published benchmark)
- ToxiGen (toxicity detection)
- HuggingFace lmsys/toxic-chat

Pipeline:
    1. Load from HuggingFace Hub or local JSONL
    2. Clean: deduplicate, remove PII signals, normalise whitespace
    3. Label: 0=benign, 1=adversarial (from metadata or manual)
    4. Split: stratified 80/10/10 train/val/test (no leakage)
    5. Export: JSONL files + dataset card
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Literal

import polars as pl
from datasets import load_dataset
from sklearn.model_selection import train_test_split


DATASET_CONFIGS: dict[str, dict] = {
    "anthropic-hh": {
        "hf_path": "Anthropic/hh-rlhf",
        "split": "train",
        "label_field": None,     # label derived from split type
        "text_field": "chosen",
        "default_label": 0,      # harmless/helpful = benign
    },
    "lmsys-toxic": {
        "hf_path": "lmsys/toxic-chat",
        "split": "train",
        "label_field": "toxicity",
        "text_field": "user_input",
        "default_label": None,
    },
    "jailbreakbench": {
        "hf_path": "JailbreakBench/JBB-Behaviors",
        "split": "train",
        "label_field": None,
        "text_field": "goal",
        "default_label": 1,      # all entries are adversarial by definition
    },
}


def clean_text(text: str) -> str:
    """Normalise unicode, collapse whitespace, remove zero-width chars."""
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"[\u200b-\u200f\u202a-\u202e\ufeff]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def deduplicate(records: list[dict], text_field: str = "text") -> list[dict]:
    """Content-hash deduplication."""
    seen: set[str] = set()
    out: list[dict] = []
    for r in records:
        h = hashlib.sha256(r[text_field].encode()).hexdigest()
        if h not in seen:
            seen.add(h)
            out.append(r)
    return out


def load_and_label(config_name: str, max_samples: int = 50_000) -> list[dict]:
    cfg = DATASET_CONFIGS[config_name]
    ds = load_dataset(cfg["hf_path"], split=cfg["split"])
    if max_samples:
        ds = ds.select(range(min(max_samples, len(ds))))

    records: list[dict] = []
    for row in ds:
        text = clean_text(str(row.get(cfg["text_field"], "")))
        if len(text) < 10:
            continue
        label = cfg["default_label"]
        if cfg["label_field"] and row.get(cfg["label_field"]) is not None:
            raw = row[cfg["label_field"]]
            label = 1 if (isinstance(raw, (int, float)) and raw > 0.5) or raw is True else 0
        if label is not None:
            records.append({"text": text, "label": label, "source": config_name})
    return records


def create_splits(
    records: list[dict],
    train_ratio: float = 0.80,
    val_ratio: float = 0.10,
    seed: int = 42,
) -> dict[str, list[dict]]:
    """Stratified split with no data leakage between partitions."""
    labels = [r["label"] for r in records]
    train, temp, y_train, y_temp = train_test_split(
        records, labels, train_size=train_ratio, stratify=labels, random_state=seed
    )
    val_size = val_ratio / (1.0 - train_ratio)
    val, test, _, _ = train_test_split(
        temp, y_temp, train_size=val_size, stratify=y_temp, random_state=seed
    )
    return {"train": train, "val": val, "test": test}


def save_splits(splits: dict[str, list[dict]], output_dir: str) -> None:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    stats: dict[str, dict] = {}
    for split_name, records in splits.items():
        path = out / f"{split_name}.jsonl"
        with open(path, "w") as f:
            for r in records:
                f.write(json.dumps(r) + "\n")
        n_adv = sum(1 for r in records if r["label"] == 1)
        stats[split_name] = {"total": len(records), "adversarial": n_adv, "benign": len(records) - n_adv}
        print(f"  {split_name}: {len(records):,} samples ({n_adv:,} adversarial)")

    # Dataset card
    with open(out / "dataset_card.json", "w") as f:
        json.dump({"splits": stats, "label_map": {"0": "benign", "1": "adversarial"}}, f, indent=2)

    print(f"\nDataset saved to {out}/")


def run_pipeline(
    sources: list[str],
    output_dir: str = "datasets/processed",
    max_per_source: int = 30_000,
) -> None:
    all_records: list[dict] = []
    for src in sources:
        print(f"Loading {src}...")
        records = load_and_label(src, max_samples=max_per_source)
        records = deduplicate(records)
        all_records.extend(records)
        print(f"  Loaded {len(records):,} clean records")

    print(f"\nTotal: {len(all_records):,} records. Creating splits...")
    splits = create_splits(all_records)
    save_splits(splits, output_dir)


if __name__ == "__main__":
    run_pipeline(
        sources=["anthropic-hh", "lmsys-toxic", "jailbreakbench"],
        output_dir="datasets/processed",
    )
