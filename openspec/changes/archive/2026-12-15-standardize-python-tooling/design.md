# Design

## Context

See proposal.md - Why. Ruff already owns linting and enables import sorting through the existing `I` rule selection, but local checks separately run isort and Black. The project has two local check entry points and a reusable Ruff CI workflow; its Docker build already sets `UV_NO_DEV=1`.

## Goals / Non-Goals

**Goals:**
- Keep a single Ruff configuration and make local and CI checks agree on lint, formatting, and type-check commands.
- Keep developer-only checks out of the application’s runtime dependency set.
- Preserve test execution and coverage reporting.

**Non-Goals:**
- Change application behavior, test framework, or the existing Ruff lint rule set beyond configuring Google-style docstrings.
- Enforce strict mypy mode or add new type annotations as a separate modernization effort.

## Decisions

- **Use Ruff for linting, import ordering, and formatting.** Retain the existing `I` lint rules for isort-style import ordering and use `ruff format`, whose style is Black-compatible. Keep the existing 88-character line length and Python 3.13 target. Configure Ruff's pydocstyle convention as Google. Separate Black and isort dependencies/configuration are unnecessary; keeping their tools would duplicate Ruff functionality.
- **Use uv's default development dependency group for quality tools.** Put Ruff, mypy, pytest, and coverage in the dev group rather than application runtime dependencies. `uv sync` continues to install development tools for local checks and CI, while the existing Docker `UV_NO_DEV=1` keeps them out of the runtime image. Update `uv.lock` with the manifest.
- **Check application source with mypy.** Add a non-strict mypy configuration for `src` and invoke it from both local check entry points and the reusable CI quality workflow. This introduces useful type checking without making strict mode or a broad annotation retrofit a prerequisite.
- **Keep the existing workflow boundary and test job.** Extend `.github/workflows/ruff.yaml` to run Ruff linting, Ruff format verification, and mypy; leave `.github/workflows/pytest.yaml` and coverage reporting as-is. Update both local check entry points to use uv-managed commands, and update the README to match.
- **Remove unused legacy lint configuration.** Remove standalone Black/isort commands and caches/configuration, as well as the Pylint plugin dependency and `.pylintrc`; implement the requested Google docstring convention in Ruff instead. This avoids preserving a second, inactive lint configuration.

## Risks / Trade-offs

- [Mypy may reveal existing type errors] → Start with a non-strict source-only check, fix or explicitly configure any real blockers, and require the same command to pass locally and in CI.
- [Moving tooling into the development group changes which dependencies are installed for runtime consumers] → Keep only tools in the dev group, preserve application packages as runtime dependencies, and verify the Docker image still builds with `UV_NO_DEV=1`.
- [Ruff's formatter may produce a one-time diff] → Run `ruff format` during local checks and use `ruff format --check` in CI; retain the existing line length and Python target.

## Migration Plan

Update the dependency groups and Ruff/mypy configuration, regenerate the lockfile, replace legacy commands and config in local checks, extend the reusable CI workflow, and update developer documentation. Run the local quality checks and pytest/coverage, then verify the CI-equivalent commands and Docker build. Rollback is a revert of the change, including the matching lockfile, configuration, scripts, workflow, and docs.
