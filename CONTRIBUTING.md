# Contributing to ThinkShift

Contributions are welcome! ThinkShift aims to stay small, strongly typed, and easy to inspect.

## Local Setup

```bash
uv sync --extra dev
uv run ruff check src tests examples
uv run mypy src
uv run pytest
```

## Guidelines

1. Keep the core runtime dependency-light (`pydantic`, `pyyaml`, `rich` only; model SDKs belong in optional extras).
2. Preserve strict `mypy` typing (`strict = true`) and Ruff formatting.
3. Add deterministic `MockProvider` unit tests for any new orchestration, escalation, or isolation behavior.
