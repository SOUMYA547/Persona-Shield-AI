# VSCode Development Setup

## Prerequisites

### System
- Python 3.13 (`pyenv install 3.13`)
- Node.js 22 (`nvm install 22`)
- Docker Desktop ≥ 4.30
- PostgreSQL 17 (via Docker — recommended)
- Redis 7 (via Docker — recommended)
- CUDA 12.4 + cuDNN 9 (optional, for GPU training)

### VSCode Extensions
Install these from the Extensions panel:
- `ms-python.python` — Python language support
- `ms-python.vscode-pylance` — Type checking
- `charliermarsh.ruff` — Linter/formatter
- `bradlc.vscode-tailwindcss` — Tailwind intellisense
- `ms-vscode.vscode-typescript-next` — TypeScript
- `prisma.prisma` — Database schema
- `davidanson.vscode-markdownlint` — Docs linting
- `eamodio.gitlens` — Git integration
- `ms-azuretools.vscode-docker` — Docker management

## Setup Steps

### 1. Clone and configure
```bash
git clone https://github.com/your-org/personashield-x
cd personashield-x
cp .env.example .env
# Edit .env and fill in SECRET_KEY and POSTGRES_PASSWORD
python -c "import secrets; print(secrets.token_hex(32))"  # generate SECRET_KEY
```

### 2. Python virtual environment
```bash
python3.13 -m venv .venv
source .venv/bin/activate           # Linux/macOS
# .venv\Scripts\activate            # Windows
pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-dev.txt  # ruff, mypy, ipykernel
```

### 3. Node.js frontend
```bash
cd frontend
npm install
cd ..
```

### 4. Start infrastructure (Docker)
```bash
docker-compose up postgres redis -d
# Wait for healthy:
docker-compose ps
```

### 5. Database migrations
```bash
alembic upgrade head
python scripts/seed_datasets.py   # downloads + preprocesses datasets (~10 min)
```

### 6. Run backend (with hot reload)
```bash
uvicorn backend.main:app --reload --port 8000 --log-level debug
# API docs: http://localhost:8000/api/docs
```

### 7. Run frontend
```bash
cd frontend
npm run dev
# Dashboard: http://localhost:3000
```

### 8. Run full stack (Docker Compose)
```bash
make docker-up
# Backend:   http://localhost:8000
# Frontend:  http://localhost:3000
# MLflow:    http://localhost:5000
# Grafana:   http://localhost:3001  (admin / $GRAFANA_PASSWORD)
# Prometheus:http://localhost:9090
```

### 9. Train the classifier
```bash
# Requires datasets preprocessed (step 5 above)
make train
# Or with custom params:
python -m backend.ml.training.train_classifier \
  --train_file datasets/processed/train.jsonl \
  --val_file   datasets/processed/val.jsonl \
  --output_dir models/deberta-persona-v1 \
  --epochs 5 --use_lora
```

### 10. Run tests
```bash
make test
# Or specific:
pytest backend/tests/test_risk_scoring.py -v
pytest backend/tests/test_prompt_firewall.py -v
```

## VSCode launch.json
```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "FastAPI Backend",
      "type": "debugpy",
      "request": "launch",
      "module": "uvicorn",
      "args": ["backend.main:app", "--reload", "--port", "8000"],
      "envFile": "${workspaceFolder}/.env",
      "justMyCode": false
    },
    {
      "name": "Run Tests",
      "type": "debugpy",
      "request": "launch",
      "module": "pytest",
      "args": ["backend/tests/", "-v"],
      "envFile": "${workspaceFolder}/.env"
    },
    {
      "name": "Train Classifier",
      "type": "debugpy",
      "request": "launch",
      "module": "backend.ml.training.train_classifier",
      "args": [
        "--train_file", "datasets/processed/train.jsonl",
        "--val_file",   "datasets/processed/val.jsonl",
        "--output_dir", "models/deberta-persona-v1",
        "--epochs", "3", "--use_lora"
      ],
      "envFile": "${workspaceFolder}/.env"
    }
  ]
}
```
