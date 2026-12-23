-include .env
export

test:
	pytest

sync:
	uv sync --all-groups
install:
	uv pip install -r pyproject.toml

run:
	uv run agent_03.py
