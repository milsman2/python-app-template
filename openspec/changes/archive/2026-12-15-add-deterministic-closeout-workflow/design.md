# Design

## Context

See [proposal.md](proposal.md) for motivation and
[the capability contract](specs/change-closeout/spec.md) for behavior.
The project uses uv, Python 3.13+, `src/`, Ruff, mypy, and pytest. Existing
`scripts.run_checks` runs lint fixes, formatting, verification, mypy, and
coverage-enabled pytest sequentially; it can mutate files and stops on failure.
Keep its behavior intact and call the existing entry point.

The PR template has human-accountability checkboxes. Current main rules require
one approval and lint/test checks, with no bypass. No closeout automation exists.
Markdown includes live guidance, generated changelogs, archived OpenSpec artifacts,
and vendored skills; these cannot all be treated as present-day claims.

The selected tool is CodeGraph, not a separate "Code Review Graph" service:
[MCP reference](https://colbymchenry.github.io/codegraph/reference/mcp-server/),
[CLI reference](https://colbymchenry.github.io/codegraph/reference/cli/), and
[installation](https://colbymchenry.github.io/codegraph/getting-started/installation/).
It supports local index, status, explore, context, and affected-test commands.
Documentation describes `status --strict` as considering dirty trees outdated:
do not blindly use it as a precommit gate for a valid reviewed working-tree change.

## Goals / Non-Goals

**Goals:** deterministic stage orchestration, safe Git operations, reproducible
evidence, honest review boundaries, and idempotent submission.

**Non-Goals:** change application behavior, replace the test runner, automatically
approve or merge, change repository rules, implement a general Markdown parser
or comprehensive secret scanner, rewrite archives, or configure global agents.

## Decisions

### 1. Python command plus thin project skill

Add a `closeout` console entry point backed by a small typed Python development
module, using standard-library argument parsing, JSON, hashing, and subprocess.
Use argv lists, repository-root cwd, bounded subprocess execution, explicit errors,
and no shell evaluation. The skill explains how to execute the stages and supply
review evidence, rather than reimplementing Git and validation in prompts.

Expose `prepare`, `submit`, and an explicit `setup` stage under `uv run closeout`.
Prepare produces an ignored local review packet; submit validates the packet,
reruns required gates, and publishes. This is preferable to a single opaque command
pretending it can assess every semantic documentation claim without an agent.

### 2. Git integration without hiding user changes

Resolve the repository root, selected remote, `main`, and feature branch explicitly.
Reject detached HEAD, direct submission from main, unmerged files, and preexisting
unrelated staged work. The user/skill supplies an explicit selection of changed
paths and commit message; never default to `git add .`.

Fetch first. If main is already an ancestor, dirty selected work can proceed.
Otherwise require a clean tree or an explicitly authorized local checkpoint commit
of selected work before a normal merge of remote main. No auto-stash, history
rewrite, amend, or reset. Conflicts stop for resolution. Check ancestry and fetch
again before publication; if main advanced, invalidate the candidate and reprepare.
Branch creation from main is a separate explicit skill step.

### 3. CodeGraph setup and evidence

Use an existing compatible `codegraph` executable when present and record its
version. Provide an explicit version-pinned, project-local npm installation of
`@colbymchenry/codegraph` in ignored tooling storage when missing; do not run its
interactive installer or global auto-detection. Validate the package CLI metadata
and commands against the installed version during implementation before using it.
Set `CODEGRAPH_TELEMETRY=0` for every invocation.

Use `init --local-only` initially, reuse a verified current index, then
`index`/`sync` when stale, and machine
readable status to check completion, engine compatibility, parse failures, and
coverage of changed Python files. Interpret dirty-tree freshness separately,
binding the review to hashes of actual files. Record graph context/affected tests
for the changed code, plus an explicit no-code-change result for docs-only work.
The skill can use the MCP equivalent when available but must persist the same
candidate-bound review decision; CLI orchestration remains usable without MCP.
Do not require selecting only graph-affected tests: the full uv suite always runs.

### 4. Documentation checks plus explicit semantic review

Inventory tracked Markdown with Git, including files outside the change. Always
include `AGENTS.md`, README, security policy, PR template, current operating
guidance, and affected current docs in the review packet. Classify archives,
release history, and vendored skills so historical facts are not rewritten.

Implement a bounded set of deterministic checks: local Markdown file links
(excluding HTTP URLs, anchors, and illustrative templates), named project paths
in supported documentation sections, current release-line consistency, and
project commands/entry points and Python minimum against `pyproject.toml`.
Use focused extraction for known project conventions rather than declaring every
backticked token executable. Ambiguous constructs become review items, not
success-shaped defaults or blanket errors.

Supply source/config evidence for semantic checks: app entry point, scheduling,
configuration, Docker user, workflow defaults and permissions, and package/test
commands. Query current GitHub rules read-only for settings claims, marking
inaccessible data unknown. The skill must assess freshness and graph-informed
code behavior explicitly; hashes validate evidence integrity, not reviewer truth.
Block unresolved stale live guidance and actionable review findings.

Correct the known current README, security-policy, changelog Unreleased entry,
and ruleset-inventory drift as focused implementation work. Do not edit archived
proposals merely because their dated observations differ from current settings.

### 5. Candidate-bound evidence and validation

Persist ignored local JSON with schema version, selected paths, base/head SHA,
candidate hashes, commands, timestamps, return codes, graph version, per-document
findings, and explicit code/docs review records. Exclude evidence, indexes, and
tool installations from staged changes. Do not store credentials or raw billing.

Prepare runs `uv run checks` even for docs-only changes. Detect fix/formatter
mutations and make the resulting diff the candidate for review. Submit verifies
the exact reviewed candidate, reruns `uv run checks`, and stops if this changes
reviewed content. Invoke `actionlint` for changed workflows and OpenSpec validation
for changed specs/artifacts, using documented commands; missing validators block
with setup guidance. A failure means no publication, not a skipped-success record.
After commit hooks, reverify content and clean selected paths before pushing.

### 6. Template-preserving, idempotent publication

Read the actual PR template(s), preserve headings, comments, and checklist order,
and fill factual summary, agent involvement, exact validation results, and
limitations. Add a separate closeout task checklist checked from stage evidence.
Only mark existing template obligations supported by explicit review; never
claim the agent's self-review is independent human approval.

Commit selected files with the required Co-authored-by trailer. Push normally,
look up an existing PR by repository/head/base, then use `gh pr create` or edit.
Preserve unrelated existing PR prose/checklist content; if it cannot be merged
safely, stop rather than overwrite. Verify remote head SHA and PR URL/base.
On retry inspect commit, remote, and PR state before any repeated write.
No merge, automation enablement, or forced update. Report that feature-branch
pushes currently can trigger image publishing; do not change that workflow here.

## Risks / Trade-offs

- [Semantic freshness is not fully decidable] -> Separate mechanical findings,
  explicit agent review, and human accountability; no automatic universal pass.
- [Main changes during network operations] -> Recheck before push, record observed
  base SHA, and rely on GitHub review/check policy for subsequent remote changes.
- [Checks and hooks mutate content] -> Rehash and invalidate review instead of
  publishing unreviewed automatic fixes.
- [Tool versions drift or graph coverage is incomplete] -> Pin local setup,
  verify CLI behavior/coverage, and stop rather than silently skip graph review.
- [Branch pushes may publish Docker images] -> Warn clearly and leave publishing
  restrictions to separately reviewed configuration work.
- [Solo contributor cannot self-approve] -> Closeout opens a PR; it does not
  bypass the independent-review requirement.

## Migration Plan

Add the command, tests, and skill without changing existing app/check entry points.
Validate safe publication with local bare Git remotes and stubbed gh/CodeGraph
interfaces before any live use. Run a real local CodeGraph smoke check and the
full uv suite; avoid an unsolicited production branch push as a test.
Rollback removes the new entry point/skill and ignored local tooling; existing
Git commits/PRs remain inspectable and are not destructively undone.
