.PHONY: help setup install dev test lint format docker-up docker-down train evaluate migrate seed

help:
	@echo "PersonaShield-X — Development Commands"
	@echo ""
	@echo "  make setup       — Full environment setup"
	@echo "  make install     — Install Python + Node dependencies"
	@echo "  make dev         — Start all services in dev mode"
	@echo "  make test        — Run all tests with coverage"
	@echo "  make lint        — Run ruff + mypy"
	@echo "  make format      — Auto-format with ruff"
	@echo "  make docker-up   — Start Docker Compose stack"
	@echo "  make docker-down — Stop Docker Compose stack"
	@echo "  make train       — Fine-tune the classifier"
	@echo "  make evaluate    — Run evaluation pipeline"
	@echo "  make migrate     — Run Alembic DB migrations"
	@echo "  make seed        — Seed datasets"

setup:
	cp -n .env.example .env || true
	python -m venv .venv
	.venv/bin/pip install --upgrade pip
	.venv/bin/pip install -r requirements.txt
	cd frontend && npm ci

install:
	pip install -r requirements.txt
	cd frontend && npm ci

dev:
	@echo "Starting PersonaShield-X dev stack..."
	docker-compose up postgres redis -d
	uvicorn backend.main:app --reload --port 8000 &
	cd frontend && npm run dev

test:
	pytest backend/tests/ -v --cov=backend --cov-report=html

lint:
	ruff check backend/
	mypy backend/ --ignore-missing-imports

format:
	ruff check --fix backend/
	ruff format backend/

docker-up:
	docker-compose up --build -d

docker-down:
	docker-compose down -v

train:
	python -m backend.ml.training.train_classifier \
		--train_file datasets/processed/train.jsonl \
		--val_file datasets/processed/val.jsonl \
		--output_dir models/deberta-persona-v1 \
		--epochs 5 --use_lora

evaluate:
	python scripts/evaluate_model.py \
		--model_dir models/deberta-persona-v1 \
		--test_file datasets/processed/test.jsonl

migrate:
	alembic upgrade head

seed:
	python backend/datasets/preprocess.py
