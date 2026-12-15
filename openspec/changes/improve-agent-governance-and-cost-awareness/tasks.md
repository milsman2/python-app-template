# Tasks

## 1. Safe pull request validation

- [x] 1.1 Make necessary event guards in the existing pipeline to prevent image
  publishing and releases on pull requests while preserving reusable workflow
  inputs, outputs, permissions, and non-PR behavior; verify the workflow diff.
- [x] 1.2 Validate workflow syntax and the trigger/job matrix for same-repository
  and fork PRs, branch and tag pushes, dispatch, and workflow calls; verify PRs
  run Ruff, formatting, mypy, and coverage-enabled tests without publishing
  credentials, and record any event cases not executable locally.
- [x] 1.3 Document how PR validation uses reusable workflows at `@main`, how to
  separately validate modified workflow definitions, and which check names an
  administrator must verify before configuring protections.

## 2. Review and agent practices

- [x] 2.1 Add a PR template covering agent involvement, full-diff review, tests,
  security-sensitive changes, and limitations; verify the template covers each.
- [x] 2.2 Write linked guidance for bounded agent tasks, relevant context,
  confidentiality, prompt injection, validation, human review, failed or missing
  checks, escalation, and merging; verify an engineer can follow a concrete example.
- [x] 2.3 Update the README to link to the guidance and accurately describe the
  PR and publishing workflows; review links and claims against the actual YAML.

## 3. GitHub configuration and forecasting

- [x] 3.1 Document a dated inventory of observed repository rules, Actions
  workflows and policy, and repository agent instructions; label unverified
  Copilot, bypass, organization, and billing settings as unknown and include
  read-only administrator verification steps.
- [x] 3.2 Document recommended ruleset, required check, review, bypass, Actions,
  and Copilot policy decisions, including permission and plan constraints; verify
  recommendations are distinguished from enforced settings.
- [x] 3.3 Create an itemized multi-period forecasting method with a worked
  illustrative baseline and growth scenario, units, allowances, overages,
  non-overlapping cost categories, current official source links and verification
  date; independently recompute the example totals and sensitivity.
- [x] 3.4 Explain how to substitute aggregated usage and rates without committing
  credentials or personal billing data; verify the example is labeled hypothetical
  and does not claim to represent actual charges.

## 4. Integration verification

- [x] 4.1 Run `uv run checks` and applicable workflow validation; report failures
  and any limitations, and verify documentation and task outcomes against both
  capability specifications.
