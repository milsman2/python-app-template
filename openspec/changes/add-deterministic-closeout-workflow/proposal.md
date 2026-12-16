# Proposal

## Why

Closing changes currently depends on manually remembering validation, main-branch
synchronization, documentation review, and PR submission. Recent stale README,
security-policy, changelog, and ruleset documentation demonstrate why closeout
needs repeatable checks and evidence rather than unchecked completion claims.

## What Changes

- Add a local `uv run closeout` command and a Copilot closing skill that together
  prepare, review, validate, commit, push, and open or update a PR against `main`.
- Use the user-selected CodeGraph tool for local graph-based impact review;
  provide an explicit, project-local setup path if it is missing.
- Fetch and incorporate the latest `origin/main` safely, and detect subsequent
  main changes before submission without resetting or force-pushing user work.
- Always require the complete `uv run checks` suite for closeout, including
  documentation-only changes, and invalidate evidence after reviewed files change.
- Inventory tracked Markdown, perform deterministic freshness checks, and require
  an evidence-bound agent review of semantic claims, especially `AGENTS.md`.
- Preserve the PR template and mark only completed checklist tasks, using
  structured local evidence for actual command results and review decisions.
- Document limitations, failed stages, setup, and safe retry behavior.

## Capabilities

### New Capabilities

- `change-closeout`: Safe, evidence-bound local change preparation, graph and
  documentation review, validation, and PR publication.

### Modified Capabilities

None. Existing PR safety and human merge accountability remain intact; closeout
does not approve, merge, release, or bypass branch rules.

## Impact

- Python development tooling and a new console entry point in `pyproject.toml`;
  focused tests alongside the existing test suite.
- A project Copilot skill, `AGENTS.md`, README, GitHub operating guidance,
  ignore rules for local evidence/indexes, and current stale-document corrections.
- Git, uv, gh, OpenSpec when applicable, and CodeGraph CLI/MCP tooling.
  CodeGraph is development-only, not an application/runtime dependency.
- Authorized network operations: fetching Git refs, tool setup, reading relevant
  GitHub configuration, pushing the selected branch, and creating/updating its PR.
  No source upload to an external review service, global agent-configuration
  changes, production publishing, or automatic merge.
