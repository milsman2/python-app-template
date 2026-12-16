---
name: closeout-change
description: Close a completed change with local CodeGraph review, full uv checks, documentation freshness review, main synchronization, and an evidence-backed PR.
---

# Close out a change

Use this workflow only when the engineer authorizes closing/submitting a change.
It never approves, merges, bypasses rules, or tests privileged release behavior.

1. Inspect Git status and identify the intended changes with the engineer.
   Create a feature branch if currently on main. Select every changed file
   explicitly, including both sides of a rename; separate unrelated work first.
   Warn that feature-branch pushes can trigger the existing image publisher.
2. Run `uv run closeout prepare --files <literal-file-paths>`.
   If CodeGraph is missing/incompatible, use `uv run closeout setup` with
   permission to install development tooling. Setup is version-pinned, local,
   and telemetry-disabled; do not run its global interactive agent installer.
   If main advanced and the tree is dirty, ask before a checkpoint commit,
   then use `--checkpoint-message`. Resolve conflicts; do not auto-stash/reset.
3. Read `.closeout/packet.json`, including actual commands/results and graph
   context. Review the complete candidate diff, affected callers/tests and
   code behavior. CLI context is available even without MCP; when MCP is
   available, `codegraph_explore` can supplement the recorded CLI evidence.
4. Review every inventoried Markdown document. Always verify `AGENTS.md`
   against source/configuration and commands, even when unchanged. Check current
   README, SECURITY.md, operating guidance and PR-template claims. Preserve
   historical changelog/archive observations and distinguish vendored skills.
   Inspect the supplied source/configuration and dated GitHub rules evidence.
   Mechanical checks are bounded, not proof that all prose is correct.
5. Correct stale current docs and actionable code findings, then reprepare:
   changes invalidate review evidence. In `.closeout/review.json`, retain the
   generated candidate digest, fill a nonempty `code.summary` and every
   document's `summary`, and list unresolved `findings` honestly. Use
   `limitations` for explicitly unverified external claims, not to waive bugs.
   Empty summaries or unresolved findings block submission. Never fabricate
   review or test results, or mark OpenSpec tasks complete just for closeout.
6. Run `uv run closeout submit --message "<commit message>" --title "<PR title>"`.
   It fetches main again, reruns full uv checks and relevant validators,
   verifies review/content, commits selected changes, pushes normally, and
   creates or updates the PR while retaining its template and existing prose.
   If checks/hooks change files or main advances, resolve and reprepare.
   On network failure inspect the packet and remote state, then retry submit;
   do not duplicate commits/PRs or force-push.
7. Report the verified PR URL, actual validation results, and remaining human
   review obligations. If tools support artifact registration, register the PR
   immediately after creation/update. Do not enable merge automation implicitly.
