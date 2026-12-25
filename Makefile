BIN = .venv/bin

.PHONY: setup up down migrate test lint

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

test:
	$(BIN)/pytest

lint:
	$(BIN)/ruff check .
	$(BIN)/ruff format --check .
	$(BIN)/mypy
