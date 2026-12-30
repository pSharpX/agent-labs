-include .env
export

COMPOSE_PROFILES=storage_dynamodb


initialize:
	docker compose up
start:
	docker compose start
down:
	docker compose down
destroy:
	docker compose down -v

test:
	pytest

sync:
	uv sync --all-groups
install:
	uv pip install -r pyproject.toml

run:
	uv run agent_05.py
