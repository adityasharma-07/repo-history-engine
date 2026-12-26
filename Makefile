BIN = .venv/bin

.PHONY: setup up down migrate serve test lint

setup:
	python3 -m venv .venv
	$(BIN)/pip install -e '.[dev]'

up: setup
	docker compose up -d --wait
	$(BIN)/alembic upgrade head

down:
	docker compose down

migrate:
	$(BIN)/alembic upgrade head

serve:
	$(BIN)/uvicorn history_engine.api.app:app --host 127.0.0.1 --port 8000

test:
	$(BIN)/pytest

lint:
	$(BIN)/ruff check .
	$(BIN)/ruff format --check .
	$(BIN)/mypy
