# Tasks

## 1. Local command and evidence contract

- [x] 1.1 Add the typed development closeout module and `closeout` entry point with prepare, setup, and submit stages; verify `uv run closeout --help` and argument/error tests without changing existing app/check entry points.
- [x] 1.2 Implement candidate-bound JSON evidence and ignored local storage; verify tests reject missing reviews, tampered candidate hashes, changed selected paths, and stale base/head evidence.
- [x] 1.3 Document the stage contract and no-merge boundary in README and GitHub operating guidance; verify documented CLI examples match the implemented parser.

## 2. Git synchronization and work preservation

- [x] 2.1 Implement repository/remote/main resolution, feature-branch checks, explicit path selection, fetch, and ancestry gates; verify temporary-repository tests cover main, detached HEAD, renamed/deleted files, and unrelated staged changes.
- [x] 2.2 Implement safe main integration and explicit checkpoint handling without reset, rebase, auto-stash, or force-push; verify local bare-remote tests preserve unrelated work and stop on conflicts.
- [x] 2.3 Recheck remote main before publication and invalidate stale evidence; verify a test that advances remote main between prepare and submit blocks publication.
- [x] 2.4 Document synchronization conflicts, branch creation, and retry instructions; verify each documented failure path matches the command's actionable errors.

## 3. CodeGraph installation and review packet

- [x] 3.1 Validate the selected package's published CLI metadata and pin a compatible local setup version; implement explicit setup with telemetry disabled and no global agent changes, verified by setup/error tests and a local executable smoke check.
- [x] 3.2 Implement local init/index/sync, machine-readable graph health checks, and candidate-bound changed-code context/affected-test evidence; verify tests cover missing tooling, incompatible index, changed Python files without coverage, and docs-only scope.
- [x] 3.3 Document CLI/MCP usage, ignored indexes/tool storage, and the dirty-tree strict-status caveat; verify an actual local CodeGraph indexing and context query follows the documented steps.

## 4. Documentation freshness and complete checks

- [x] 4.1 Inventory tracked Markdown, classify current versus historical/vendored docs, and always include AGENTS.md in the review packet; verify fixtures cover archived claims, unchanged AGENTS.md, and newly added documents.
- [x] 4.2 Add bounded local-link/path, release-line, Python-minimum, and entry-point checks with explicit ambiguous/unknown findings; verify tests catch the known stale examples without flagging historical releases or illustrative templates as live failures.
- [x] 4.3 Add source/config and read-only GitHub-settings evidence plus explicit semantic code/docs review records; verify unresolved stale claims and unavailable required evidence block publication rather than become silent passes.
- [x] 4.4 Correct the current README structure/run-command/workflow-default/Docker-user guidance, SECURITY.md release line, stale CHANGELOG.md Unreleased entry, and operating-guidance ruleset snapshot; verify the resulting claims against source, pyproject.toml, release history, and a dated API inspection without rewriting archives.
- [x] 4.5 Invoke the complete `uv run checks` for every closeout and applicable actionlint/OpenSpec validators; verify docs-only changes run the suite, failures stop publication, and formatter mutations invalidate prior review.
- [x] 4.6 Update AGENTS.md with closeout usage and the requirement to recheck itself against current facts; verify command examples and review-gate behavior using focused tests.

## 5. PR publication and Copilot closing skill

- [x] 5.1 Implement selected-file commit with the required trailer and post-hook candidate verification, followed by normal push; verify tests reject changed hook output, staged unrelated files, and non-fast-forward pushes without force.
- [x] 5.2 Implement template-preserving PR body rendering and evidence-derived closeout checkboxes; verify tests preserve headings/comments/checklist order, list exact commands and results, and leave unsupported human-review obligations unchecked.
- [x] 5.3 Implement existing-PR discovery, safe create/update, partial-success recovery, and remote head/base verification; verify stubbed gh plus bare-remote tests avoid duplicate PRs/commits and preserve unrelated PR text.
- [x] 5.4 Add a project Copilot closing skill that drives setup/prepare, graph and documentation review, corrections, and submit through the command; verify its steps match the implemented CLI and never substitute agent assertions for command evidence or independent approval.
- [x] 5.5 Document branch-push publishing risks, main review requirements, and the verified-PR handoff; verify command/skill output reports the URL and remaining obligations without merging or enabling automation.

## 6. End-to-end verification

- [x] 6.1 Exercise prepare-review-submit against an isolated bare Git remote with stubbed GitHub responses; verify main ancestry, complete checks, graph/docs gates, correct commit selection, template checkboxes, and retry behavior together.
- [x] 6.2 Run `uv run checks` and `openspec validate add-deterministic-closeout-workflow --strict`; verify both pass and record actual results with any untested live-service limitations.

## Validation evidence

- `uv run checks` passed: Ruff lint/format, mypy on 30 source files, and 58 tests
  with coverage-enabled pytest.
- `openspec validate add-deterministic-closeout-workflow --strict` passed.
- Real local prepare passed with CodeGraph 1.6.7, current main ancestry, complete
  uv checks, strict OpenSpec validation, and no mechanical documentation failures.
  Semantic review remains explicit; it is not inferred from mechanical success.
- Isolated bare-remotes and stubbed GitHub/CodeGraph services verified submission,
  conflicts, stale evidence, hook/formatter changes, non-fast-forward rejection,
  closed-PR handling, and publication retries.
- Closing review found unnecessary index rebuilding contended with a live MCP
  writer. Closeout now reuses verified current indexes; a regression test covers
  reuse without acquiring a writer lock, successful stale refresh, and rejection
  when refreshed metadata remains incomplete.
- The compatible installed CodeGraph executable was reused; missing-tool setup
  is tested with controlled subprocesses, not an unnecessary fresh npm install.
  Live PR publication and live actionlint were not exercised. No workflows changed.

## Workflow follow-up

- Use the completed closing skill only when the engineer authorizes submission;
  do not push a production test branch merely to validate this implementation.
- Obtain the required human review before merging the eventual implementation PR.
- Archive this change after implementation and review, preserving historical
  artifacts and synchronizing its capability through the OpenSpec archive workflow.
