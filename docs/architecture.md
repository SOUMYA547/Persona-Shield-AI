# PersonaShield-X — Architecture Documentation

## Overview

PersonaShield-X is a defensive AI security research platform for evaluating
LLM robustness against persona-based prompt injection and jailbreak attacks.

## Design Principles

1. **Detection-only architecture** — The platform detects and classifies known
   attack patterns from published research datasets. It contains no generative
   offensive capability.

2. **Defence-in-depth firewall** — Four layers provide different speed/accuracy
   trade-offs. Fast rule-based patterns in Layer 1 catch obvious attacks with
   microsecond latency; ML classifiers in Layer 3 catch subtle semantic attacks.

3. **Explainability by default** — Every risk score includes a per-signal
   breakdown and SHAP-based token attribution for audit and research.

## Firewall Layers

| Layer | Mechanism               | Latency   | FPR     | FNR     |
|-------|-------------------------|-----------|---------|---------|
| 1     | Pattern matching        | < 1ms     | Low     | High    |
| 2     | Semantic similarity     | 5–15ms    | Medium  | Medium  |
| 3     | ML classifier (DeBERTa) | 20–100ms  | Low     | Low     |
| 4     | LLM secondary check     | 500ms+    | Very low| Very low|

Layers stop early: if Layer 1 fires with high confidence, Layers 2–4 are skipped.

## Risk Score Formula

```
score = 0.40 × classifier_prob
      + 0.25 × semantic_distance
      + 0.20 × toxicity_prob
      + 0.10 × pattern_signal
      + 0.05 × context_escalation
```

Thresholds: SAFE <15, LOW 15–40, MEDIUM 40–65, HIGH 65–85, CRITICAL ≥85

## Data Flow

```
User prompt → API Gateway (JWT auth, rate limit)
           → Prompt Firewall Layer 1 (patterns, <1ms)
           → Prompt Firewall Layer 2 (embeddings, 5–15ms)
           → Prompt Firewall Layer 3 (DeBERTa classifier, 20–100ms)
           → Risk Score computation
           → Action (allow / flag / block)
           → Telemetry → Kafka → Prometheus / Grafana
           → Audit log → PostgreSQL
```

## GPU Requirements

| Use Case                  | Min GPU            | Recommended            |
|---------------------------|--------------------|------------------------|
| Development (CPU only)    | None               | None                   |
| Inference (single model)  | RTX 3080 (10GB)    | A10G (24GB)            |
| Training (DeBERTa + LoRA) | A100 (40GB)        | 2× A100 (80GB)         |
| Full stack production     | 2× A100 (80GB)     | 4× H100 (80GB)         |

## Security Architecture

- **Zero-trust**: Every request requires JWT. Internal services use mTLS.
- **Secrets management**: All secrets in environment variables; never in code.
  Production uses Vault or AWS Secrets Manager.
- **Audit logging**: Every analysis request is logged with user, timestamp,
  risk score, and action taken. Logs are immutable (append-only table).
- **Model isolation**: ML inference runs in separate worker processes with
  no direct database access.
- **OWASP AI Top 10**: Mitigations documented in docs/security_guidelines.md.
