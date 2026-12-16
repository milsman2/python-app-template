# change-closeout Specification

## Purpose

Provide a repeatable local closing workflow that validates and reviews the exact
change submitted for human review, preserving user work and recording real evidence.

## Requirements

### Requirement: Local closing entry point
The repository SHALL expose a local uv closeout command and a Copilot closing
skill. The skill SHALL use deterministic command stages for repository operations,
validation, evidence checks, and PR submission, reserving semantic judgment for
explicit review.

#### Scenario: Closing a completed change
- **WHEN** an engineer requests closeout through the skill
- **THEN** the skill drives the local stages and reports completed, blocked, and
  unperformed tasks without claiming independent human approval

### Requirement: Safe main synchronization
Closeout SHALL fetch and incorporate the latest selected remote's `main` before
final validation and verify its ancestry again before submission. It SHALL preserve
unrelated work, never force-push or destructively reset, and never submit directly
from `main` or a detached HEAD.

#### Scenario: Main advanced during closeout
- **WHEN** a final fetch finds newer main commits
- **THEN** publication stops until synchronization and affected checks and reviews
  are repeated against the resulting candidate

#### Scenario: Integration conflicts or unrelated work
- **WHEN** integration conflicts or unsafely mixed working-tree changes are found
- **THEN** closeout stops with actionable details and does not discard or
  automatically stage unrelated changes

### Requirement: Complete validation
Every successful closeout SHALL run `uv run checks`, including documentation-only
changes, and record exact command results. Failure or skipped validation SHALL
block publication. Relevant workflow and OpenSpec validators SHALL run when their
files change, without replacing the full uv suite with affected-test selection.

#### Scenario: Documentation-only change
- **WHEN** only Markdown changes are selected
- **THEN** the complete uv suite still runs and its result is recorded

#### Scenario: Check failure
- **WHEN** a mandatory check fails
- **THEN** closeout reports failure and does not push or create a PR

### Requirement: Local graph-assisted review
Closeout SHALL require local CodeGraph indexing and graph-based change review
evidence. Missing, unusable, or stale tooling SHALL block publication with setup
or repair guidance; graph output SHALL NOT count as a completed semantic review
on its own.

#### Scenario: Graph tool missing
- **WHEN** CodeGraph is unavailable
- **THEN** closeout offers an explicit setup step and remains blocked until the
  installed tool and index are verified

#### Scenario: Review context
- **WHEN** a candidate is prepared
- **THEN** graph evidence covers changed code, dependencies, and affected tests,
  or explicitly records why no code changes apply

### Requirement: Bounded tool setup
Tool setup SHALL be explicit, versioned, local in scope, and telemetry-disabled.
It SHALL NOT modify global agent settings, silently grant tool permissions, or
send repository source to an external review service.

#### Scenario: Authorized setup
- **WHEN** an engineer enables setup of missing CodeGraph
- **THEN** setup records the version and verifies the executable without changing
  other projects' agent configurations

### Requirement: Documentation freshness
Closeout SHALL inventory tracked Markdown and always review `AGENTS.md` against
current repository facts. It SHALL distinguish deterministic failures from
semantic review findings, historical archives, and unverified external claims;
unresolved stale current documentation SHALL block publication.

#### Scenario: Stale guidance
- **WHEN** current docs name a removed path, outdated supported release, or
  contradict relevant source, configuration, or freshly inspected settings
- **THEN** closeout identifies the file and evidence and requires correction
  before publication

#### Scenario: Historical documents
- **WHEN** a claim belongs to a changelog release or archived proposal
- **THEN** review preserves its historical context rather than rewriting it as
  a present-day guarantee

### Requirement: Evidence bound to candidate
Check and review evidence SHALL identify the base commit and exact candidate
content. Changes to source, documentation, configuration, selected files, or base
SHAs SHALL invalidate affected evidence. Unreviewed formatter edits SHALL NOT be
published as reviewed changes.

#### Scenario: Checks modify files
- **WHEN** formatting or lint fixes change the candidate
- **THEN** final review and checks must cover the resulting content before submission

### Requirement: Safe commit and PR publication
After all mandatory gates pass, closeout SHALL commit only the selected changes
with the repository's commit trailer, push normally to the selected feature branch,
and create or update its PR against `main`. It SHALL preserve PR template structure
and avoid duplicate PRs or destructive retry behavior.

#### Scenario: Existing PR or interrupted push
- **WHEN** publication is retried after a partial success
- **THEN** closeout inspects remote state, reuses the matching PR, and reports
  the actual outcome without duplicating commits or force-pushing

### Requirement: Truthful task checklists
Closeout SHALL render completion checkboxes only from recorded successful stages
and explicit reviews. It SHALL include exact validation commands and results,
remaining limitations, and unchecked human-review obligations. It SHALL NOT
automatically mark unrelated OpenSpec implementation tasks complete.

#### Scenario: PR body generated
- **WHEN** closeout renders the PR body
- **THEN** completed workflow tasks are checked, missing tasks remain unchecked,
  and the repository template's headings, comments, checklist order, and
  human-accountability obligations are preserved

### Requirement: Human merge boundary
Closeout SHALL stop after verified PR submission and SHALL NOT merge, approve its
own output, bypass rulesets, publish images, or trigger a privileged release test.

#### Scenario: PR submitted
- **WHEN** the remote PR contains the intended head commit and main base
- **THEN** closeout returns its URL and hands off to human review
