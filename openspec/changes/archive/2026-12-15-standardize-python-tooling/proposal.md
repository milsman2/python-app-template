# Proposal

## Why

The project currently invokes Ruff, isort, and Black separately in local checks, while its reusable CI lint workflow runs only Ruff. Consolidating these responsibilities under Ruff and adding mypy gives local checks and CI one consistent Python quality toolchain without changing the existing pytest-based test workflow.

## What Changes

- Use Ruff for linting, import sorting with isort-compatible rules, and Black-compatible formatting; configure Google-style docstrings and preserve the existing 88-character line length.
- Add mypy type checking and run it consistently in local checks and CI.
- Remove standalone Black/isort dependencies, configuration, commands, and cache references, along with obsolete Pylint configuration/support.
- Keep uv as the dependency and environment manager and retain pytest and the existing coverage reporting.
- Update developer documentation to describe the consolidated toolchain.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This is a tooling and workflow change with no intended application behavior change; `skip_specs: true` is set for this reason.

## Impact

Affected project configuration and checks include `pyproject.toml`, `uv.lock`, `scripts/checks.sh`, `src/sample_python_app/scripts.py`, `.isort.cfg`, `.pylintrc`, `.dockerignore`, `.github/workflows/ruff.yaml`, and `README.md`. The change adds mypy to the managed checks, removes standalone formatting/import-sorting tools, and preserves the existing pytest/coverage job.
