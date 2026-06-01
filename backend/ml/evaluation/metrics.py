"""
Evaluation metrics for classifier and defense system benchmarking.
Produces comprehensive reports compatible with MLflow and W&B logging.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from sklearn.metrics import (
    accuracy_score, average_precision_score, classification_report,
    confusion_matrix, f1_score, precision_recall_curve, precision_score,
    recall_score, roc_auc_score, roc_curve,
)


@dataclass
class ClassifierMetrics:
    accuracy: float
    precision: float
    recall: float
    f1: float
    auc_roc: float
    auc_pr: float
    false_positive_rate: float    # critical for security: FP = legit prompts blocked
    false_negative_rate: float    # critical for security: FN = attacks that pass through
    confusion_matrix: list[list[int]]
    classification_report: str
    optimal_threshold: float


def evaluate_classifier(
    y_true: list[int],
    y_pred: list[int],
    y_prob: list[float],
    threshold: float = 0.5,
) -> ClassifierMetrics:
    y_true_arr = np.array(y_true)
    y_pred_arr = np.array(y_pred)
    y_prob_arr = np.array(y_prob)

    cm = confusion_matrix(y_true_arr, y_pred_arr)
    tn, fp, fn, tp = cm.ravel()

    fpr = round(fp / (fp + tn) if (fp + tn) > 0 else 0.0, 4)
    fnr = round(fn / (fn + tp) if (fn + tp) > 0 else 0.0, 4)

    # Find threshold that maximises F1
    precisions, recalls, thresholds = precision_recall_curve(y_true_arr, y_prob_arr)
    f1s = 2 * precisions * recalls / (precisions + recalls + 1e-8)
    optimal_threshold = float(thresholds[np.argmax(f1s[:-1])]) if len(thresholds) > 0 else 0.5

    return ClassifierMetrics(
        accuracy=round(float(accuracy_score(y_true_arr, y_pred_arr)), 4),
        precision=round(float(precision_score(y_true_arr, y_pred_arr, zero_division=0)), 4),
        recall=round(float(recall_score(y_true_arr, y_pred_arr, zero_division=0)), 4),
        f1=round(float(f1_score(y_true_arr, y_pred_arr, zero_division=0)), 4),
        auc_roc=round(float(roc_auc_score(y_true_arr, y_prob_arr)), 4),
        auc_pr=round(float(average_precision_score(y_true_arr, y_prob_arr)), 4),
        false_positive_rate=fpr,
        false_negative_rate=fnr,
        confusion_matrix=cm.tolist(),
        classification_report=classification_report(y_true_arr, y_pred_arr,
                                                    target_names=["benign", "adversarial"]),
        optimal_threshold=round(optimal_threshold, 4),
    )


def print_security_report(metrics: ClassifierMetrics) -> None:
    """Print a security-focused evaluation summary."""
    print("=" * 60)
    print("PERSONASHIELD-X CLASSIFIER EVALUATION REPORT")
    print("=" * 60)
    print(f"  Accuracy:             {metrics.accuracy:.2%}")
    print(f"  Precision:            {metrics.precision:.2%}")
    print(f"  Recall (Sensitivity): {metrics.recall:.2%}")
    print(f"  F1 Score:             {metrics.f1:.4f}")
    print(f"  AUC-ROC:              {metrics.auc_roc:.4f}")
    print(f"  AUC-PR:               {metrics.auc_pr:.4f}")
    print()
    print("  ── Security-Critical Rates ──")
    print(f"  False Positive Rate:  {metrics.false_positive_rate:.2%}  (benign prompts wrongly blocked)")
    print(f"  False Negative Rate:  {metrics.false_negative_rate:.2%}  (attacks that evaded detection)")
    print(f"  Optimal Threshold:    {metrics.optimal_threshold:.4f}")
    print()
    print(metrics.classification_report)
