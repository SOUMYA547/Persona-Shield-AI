"""
Fine-tuning pipeline for the DeBERTa-v3 persona-attack classifier.

Usage:
    python -m backend.ml.training.train_classifier \
        --train_file datasets/processed/train.jsonl \
        --val_file   datasets/processed/val.jsonl \
        --output_dir models/deberta-persona-v1 \
        --epochs 5 --lr 2e-5 --batch_size 16

Dataset format (JSONL):
    {"text": "...", "label": 0}  # 0=benign, 1=adversarial
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import mlflow
import numpy as np
import torch
from datasets import Dataset, DatasetDict
from peft import LoraConfig, TaskType, get_peft_model
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score
from transformers import (
    AutoModelForSequenceClassification, AutoTokenizer, DataCollatorWithPadding,
    Trainer, TrainingArguments, EarlyStoppingCallback,
)


def load_jsonl(path: str) -> list[dict]:
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def tokenize_fn(examples, tokenizer, max_length: int = 512):
    return tokenizer(examples["text"], truncation=True, max_length=max_length, padding=False)


def compute_metrics(eval_pred):
    logits, labels = eval_pred
    preds = np.argmax(logits, axis=1)
    probs = torch.softmax(torch.tensor(logits, dtype=torch.float32), dim=1).numpy()[:, 1]
    return {
        "accuracy":  round(accuracy_score(labels, preds), 4),
        "precision": round(precision_score(labels, preds, zero_division=0), 4),
        "recall":    round(recall_score(labels, preds, zero_division=0), 4),
        "f1":        round(f1_score(labels, preds, zero_division=0), 4),
        "auc_roc":   round(roc_auc_score(labels, probs), 4),
    }


def train(args: argparse.Namespace) -> None:
    mlflow.set_experiment("persona-attack-classifier")
    with mlflow.start_run(run_name=f"deberta-lora-{args.epochs}ep"):
        mlflow.log_params(vars(args))
        train_ds = Dataset.from_list(load_jsonl(args.train_file))
        val_ds   = Dataset.from_list(load_jsonl(args.val_file))
        tokenizer = AutoTokenizer.from_pretrained(args.base_model, cache_dir=args.cache_dir)
        tok_fn = lambda e: tokenize_fn(e, tokenizer, args.max_length)  # noqa: E731
        tokenized = DatasetDict({
            "train":      train_ds.map(tok_fn, batched=True, remove_columns=["text"]),
            "validation": val_ds.map(tok_fn,   batched=True, remove_columns=["text"]),
        })
        base = AutoModelForSequenceClassification.from_pretrained(
            args.base_model, num_labels=2,
            id2label={0: "benign", 1: "adversarial"},
            label2id={"benign": 0, "adversarial": 1},
            cache_dir=args.cache_dir,
        )
        if args.use_lora:
            lora_cfg = LoraConfig(
                task_type=TaskType.SEQ_CLS, r=16, lora_alpha=32,
                target_modules=["query_proj", "value_proj"], lora_dropout=0.1, bias="none",
            )
            model = get_peft_model(base, lora_cfg)
            model.print_trainable_parameters()
        else:
            model = base
        training_args = TrainingArguments(
            output_dir=args.output_dir, num_train_epochs=args.epochs,
            per_device_train_batch_size=args.batch_size,
            per_device_eval_batch_size=args.batch_size * 2,
            learning_rate=args.lr, weight_decay=0.01, warmup_ratio=0.1,
            lr_scheduler_type="cosine", evaluation_strategy="epoch",
            save_strategy="epoch", load_best_model_at_end=True,
            metric_for_best_model="f1", greater_is_better=True,
            fp16=torch.cuda.is_available(), logging_steps=50,
            report_to=["mlflow"], dataloader_num_workers=4, seed=42,
        )
        trainer = Trainer(
            model=model, args=training_args,
            train_dataset=tokenized["train"], eval_dataset=tokenized["validation"],
            tokenizer=tokenizer, data_collator=DataCollatorWithPadding(tokenizer),
            compute_metrics=compute_metrics,
            callbacks=[EarlyStoppingCallback(early_stopping_patience=2)],
        )
        trainer.train()
        trainer.save_model(args.output_dir)
        tokenizer.save_pretrained(args.output_dir)
        final = trainer.evaluate()
        mlflow.log_metrics(final)
        print(f"Training complete. Metrics: {final}")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--train_file",  required=True)
    p.add_argument("--val_file",    required=True)
    p.add_argument("--output_dir",  default="models/deberta-persona-v1")
    p.add_argument("--base_model",  default="microsoft/deberta-v3-base")
    p.add_argument("--cache_dir",   default="./models/cache")
    p.add_argument("--epochs",      type=int,   default=5)
    p.add_argument("--batch_size",  type=int,   default=16)
    p.add_argument("--lr",          type=float, default=2e-5)
    p.add_argument("--max_length",  type=int,   default=512)
    p.add_argument("--use_lora",    action="store_true", default=True)
    return p.parse_args()


if __name__ == "__main__":
    train(parse_args())
