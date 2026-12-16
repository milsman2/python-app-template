# Repository Agent Instructions

## Project

- This is a Python 3.13+ application using a `src/` layout. Application code is under `src/sample_python_app/`; tests are under `tests/`.
- Keep changes focused, follow existing patterns, and avoid changing application behavior unless the task calls for it.

## Dependencies and Checks

- Use uv for dependency and environment management. Run `uv sync` to install the project and its default development dependencies; keep `uv.lock` in sync with `pyproject.toml`.
- Ruff handles linting, import sorting, and Black-compatible formatting. Keep the configured 88-character line length and Google-style docstrings.
- Use mypy to type-check application source and pytest for tests. Keep test coverage reporting enabled.
- Before submitting code changes, run `uv run checks`. For focused validation, use `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy src`, and `uv run pytest`.

## Security

- Never commit credentials, tokens, or other secrets.
- Follow [SECURITY.md](SECURITY.md) for supported versions and private vulnerability reporting.

## Closing Changes

- Use the project `closeout-change` skill and `uv run closeout` stages described in [GitHub agent operations](docs/github-agent-operations.md#local-closing-workflow).
- Always run the complete `uv run checks`, even for documentation-only changes. CodeGraph context does not replace tests or semantic review.
- Review this file against current source, configuration, entry points, and validation commands on every closeout. Correct stale guidance rather than merely checking a box.
- Select changed files explicitly, incorporate the latest remote main, and complete the candidate-bound code and Markdown reviews before submission. Never hide unrelated work, force-push, approve your own output, or merge automatically.
