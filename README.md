<div align="center">

# PersonaShield-X

**Defensive AI Security Research Platform**

Detect · Analyse · Benchmark · Defend

[![Python](https://img.shields.io/badge/Python-3.13-blue?logo=python)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi)](https://fastapi.tiangolo.com)
[![Next.js](https://img.shields.io/badge/Next.js-15-black?logo=next.js)](https://nextjs.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

</div>

---

PersonaShield-X is an open-source defensive AI security research platform for
evaluating LLM robustness against persona-based prompt injection and jailbreak
attacks. It provides detection, classification, benchmarking, and explainability
tools for researchers and red-team engineers.

## What it does

- **Multi-layer prompt firewall** — Pattern matching → semantic similarity → ML classifier
- **Risk scoring** — Weighted multi-signal 0–100 risk score with breakdown
- **Benchmark evaluation** — Run published datasets (JailbreakBench, HarmBench) through defenses
- **Explainable AI** — SHAP token attribution, embedding clustering, attention visualisation
- **Real-time dashboard** — Live analytics, threat heatmaps, detection trends
- **Automated reports** — JSON, HTML, and PDF security evaluation reports

## What it does NOT do

PersonaShield-X is **detection-only**. It contains no functionality to generate,
mutate, or evolve adversarial prompts. The `jailbreak_engine/` module provides
detection classifiers and benchmark evaluation interfaces, not attack generators.

## Quick start

```bash
git clone https://github.com/your-org/personashield-x
cd personashield-x
cp .env.example .env       # fill in SECRET_KEY and DB password
make docker-up             # starts all services
make seed                  # downloads + preprocesses datasets (~10 min)
# Dashboard: http://localhost:3000
# API docs:  http://localhost:8000/api/docs
```

## Project structure

```
personashield-x/
├── backend/               # FastAPI application
│   ├── api/               # Route handlers (defense, auth, health)
│   ├── auth/              # JWT + RBAC
│   ├── classifiers/       # DeBERTa inference engine
│   ├── datasets/          # Preprocessing pipeline
│   ├── embeddings/        # Sentence-transformer similarity engine
│   ├── jailbreak_engine/  # Attack category DETECTION (detection only)
│   ├── mitigation/        # Firewall, risk scoring, toxicity detection
│   ├── ml/                # Training, evaluation, XAI
│   ├── reports/           # Report generation
│   ├── telemetry/         # Prometheus, OpenTelemetry
│   └── threat_intelligence/ # Pattern library, MITRE ATLAS mapping
├── frontend/              # Next.js 15 dashboard
├── infrastructure/        # Docker, Kubernetes, monitoring configs
├── datasets/              # Raw and processed benchmark datasets
├── docs/                  # Architecture, API docs, setup guides
└── .github/workflows/     # CI/CD pipelines
```

## Documentation

| Document                       | Location                          |
|--------------------------------|-----------------------------------|
| Architecture overview          | docs/architecture.md              |
| VSCode setup guide             | docs/vscode_setup.md              |
| API documentation              | http://localhost:8000/api/docs    |
| Dataset pipeline               | backend/datasets/preprocess.py    |
| Training guide                 | backend/ml/training/              |
| Security guidelines            | docs/security_guidelines.md       |

## Technology stack

**Backend**: FastAPI · Python 3.13 · SQLAlchemy 2 · Celery · Redis · PostgreSQL  
**ML**: PyTorch 2.5 · HuggingFace Transformers · PEFT/LoRA · Sentence Transformers · SHAP  
**Frontend**: Next.js 15 · TypeScript · Tailwind CSS · shadcn/ui · Recharts · Framer Motion  
**Infra**: Docker · Kubernetes · Prometheus · Grafana · GitHub Actions

## License

MIT — see [LICENSE](LICENSE). Intended for defensive security research only.
