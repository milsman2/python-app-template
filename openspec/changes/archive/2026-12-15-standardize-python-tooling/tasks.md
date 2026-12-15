# Tasks

## 1. Dependencies and Tool Configuration

- [x] 1.1 Move Ruff, mypy, pytest, and coverage into uv's default development dependency group; remove Black, isort, and Pylint plugin dependencies; configure Ruff's formatter, Google docstring convention, and mypy for `src`; regenerate `uv.lock` and verify `uv lock --check` and `uv sync --locked` succeed.
- [x] 1.2 Remove obsolete `.isort.cfg` and `.pylintrc` files and stale isort cache references; verify the repository has no active Black, isort, or Pylint commands/configuration outside historical changelog content.

## 2. Local Checks and Documentation

- [x] 2.1 Update `scripts/checks.sh` and the `checks` entry point to run Ruff linting, Ruff formatting, mypy, and pytest with coverage through the uv environment; verify `uv run checks` completes successfully.
- [x] 2.2 Update README toolchain and contribution guidance for Ruff, uv, mypy, and pytest; verify documented local setup and test commands are current.

## 3. CI and Runtime Verification

- [x] 3.1 Extend the reusable Ruff workflow to run Ruff lint checks, Ruff format verification, and mypy; verify the workflow's commands match the local checks and leave the pytest/coverage workflow unchanged.
- [x] 3.2 Build the Docker image with the updated lockfile and verify developer-only tools are excluded by the existing `UV_NO_DEV=1` setting.
