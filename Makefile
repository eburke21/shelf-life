.DEFAULT_GOAL := help
SHELL := /bin/bash

BACKEND := backend
FRONTEND := frontend
DB_FILES := $(BACKEND)/data/shelflife.db $(BACKEND)/data/shelflife.db-shm $(BACKEND)/data/shelflife.db-wal

.PHONY: help install dev dev-backend dev-frontend docker \
        test test-backend test-frontend \
        lint lint-backend lint-frontend format typecheck \
        reset-db seed reset-and-seed \
        build-frontend clean

help: ## Show available commands
	@awk 'BEGIN {FS = ":.*?## "; printf "\nShelfLife commands:\n\n"} \
	      /^[a-zA-Z_-]+:.*?## / {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}' \
	      $(MAKEFILE_LIST)
	@echo ""

## ── Setup ──────────────────────────────────────────────────────────

install: ## Install backend (uv) and frontend (npm) dependencies
	cd $(BACKEND) && uv sync
	cd $(FRONTEND) && npm install

## ── Dev servers ────────────────────────────────────────────────────

dev-backend: ## Start backend with auto-reload on :8000
	cd $(BACKEND) && uv run uvicorn app.main:app --reload --port 8000

dev-frontend: ## Start frontend dev server on :5173
	cd $(FRONTEND) && npm run dev

docker: ## Start full stack with Docker Compose
	docker compose up

## ── Tests ──────────────────────────────────────────────────────────

test: test-backend test-frontend ## Run all tests (backend + frontend)

test-backend: ## Run backend pytest suite
	cd $(BACKEND) && uv run pytest -v

test-frontend: ## Run frontend vitest suite
	cd $(FRONTEND) && npm test

## ── Code quality ───────────────────────────────────────────────────

lint: lint-backend lint-frontend ## Lint and typecheck both services

lint-backend: ## ruff check + ruff format check + mypy
	cd $(BACKEND) && uv run ruff check app/ tests/
	cd $(BACKEND) && uv run ruff format --check app/ tests/
	cd $(BACKEND) && uv run mypy app/

lint-frontend: ## eslint + tsc --noEmit
	cd $(FRONTEND) && npm run lint
	cd $(FRONTEND) && npx tsc --noEmit

format: ## Auto-fix backend formatting + lint issues
	cd $(BACKEND) && uv run ruff format app/ tests/
	cd $(BACKEND) && uv run ruff check --fix app/ tests/

typecheck: ## Run mypy (backend) + tsc (frontend)
	cd $(BACKEND) && uv run mypy app/
	cd $(FRONTEND) && npx tsc --noEmit

## ── Database ───────────────────────────────────────────────────────

reset-db: ## Delete SQLite DB (stop backend first — file is held open when running)
	rm -f $(DB_FILES)
	@echo "DB wiped. Next backend start will auto-seed."

seed: ## Seed the current DB (idempotent; skips duplicates)
	cd $(BACKEND) && uv run python -m app.services.seed_service

reset-and-seed: reset-db seed ## Wipe DB then seed immediately (no server needed)

## ── Build / cleanup ────────────────────────────────────────────────

build-frontend: ## Production build the frontend
	cd $(FRONTEND) && npm run build

clean: ## Remove build artifacts, caches, node_modules, .venv
	rm -rf $(FRONTEND)/node_modules $(FRONTEND)/dist
	rm -rf $(BACKEND)/.venv
	find $(BACKEND) -type d -name __pycache__ -prune -exec rm -rf {} +
	find $(BACKEND) -type d -name .pytest_cache -prune -exec rm -rf {} +
	find $(BACKEND) -type d -name .mypy_cache -prune -exec rm -rf {} +
	find $(BACKEND) -type d -name .ruff_cache -prune -exec rm -rf {} +
