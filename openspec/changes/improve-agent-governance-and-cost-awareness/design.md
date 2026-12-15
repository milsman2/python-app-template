# Design

## Context

The top-level GitHub Actions workflow runs on pushes, pull requests, manual
dispatches, and reusable workflow calls. Its lint and test jobs call reusable
workflows at `@main`; image build/push runs on pushes and workflow calls, and
release depends on the image job. The reusable image workflow pushes before its
Trivy scan. The README describes these workflows, while `AGENTS.md` contains
local development instructions. No main OpenSpec capabilities currently exist.

On 2026-12-15, read-only GitHub API queries showed a public repository with
Actions enabled and all actions allowed, an active repository ruleset named
`no-direct-main`, and effective `main` rules for deletion and non-fast-forward
updates. The branch-protection endpoint returned 404. These observations do not
establish a pull request or status-check requirement, bypass settings, organization
policy, Copilot entitlements, or billing arrangements.

## Goals / Non-Goals

**Goals:**
- Keep validation of pull request code separated from privileged publishing.
- Make the review, configuration inventory, and forecast usable by maintainers
  without assuming administrator access or current billing information.
- Preserve existing reusable workflow interfaces and intended push/release paths.

**Non-Goals:**
- Automatically changing rulesets, organization policies, Copilot settings, or budgets.
- Automatically merging changes or treating an agent review as human approval.
- Creating a billing integration, collecting user-level usage, or asserting actual costs.

## Decisions

### Pull request validation and privilege boundary

Retain the existing lint and coverage-enabled test jobs and explicitly guard
publishing/release jobs against pull request events. Keep pull request validation
on `pull_request`, read-only permissions, and without publishing secrets or
`pull_request_target` execution of untrusted code. Verify that PR code, including
fork contributions, is checked. Because reusable workflows are referenced at
`@main`, changes to those workflow definitions in a PR do not necessarily exercise
the proposed definitions; document and validate those changes separately. Do not
blindly replace reusable references with local references: caller-relative lookup
can break external consumers. Alternatives are a separate PR-only workflow or
changing reusable-workflow resolution, but either needs evidence it preserves
existing callers and named checks.

### Repository guidance and administration

Add a PR template and linked maintainer documentation rather than embedding policy
solely in agent instructions. Cover review responsibilities, provenance, scope,
tests, prompt-injection and secret handling, escalation, and examples of bounded
delegation. Include a dated, refreshable inventory with sources, observations,
unknowns, and manual instructions for an administrator to inspect and, if desired,
configure PR approvals, checks, bypasses, and Copilot policy. Recommendations are
not enforcement, and available controls vary with plan and permissions.

### Transparent cost model

Use a documented table and formulas rather than a new service or dependency.
For each month, calculate seat cost by product, and usage overage by metered
category after applying the applicable allowance and unit price; add other
explicitly scoped charges and sum periods. Include an illustrative baseline and
growth/sensitivity case with intermediate calculations. State assumptions about
public/private repository eligibility, runner type, included minutes, storage,
Copilot seats, premium requests, possible agent usage, billing periods, and
overlapping entitlements so costs are not counted twice. Link to official billing
and pricing sources, date verification, and require users to confirm current
rates and replace hypothetical quantities with aggregated data. Do not suggest
committing credentials or individual-level billing exports.

## Risks / Trade-offs

- [Settings are mutable or inaccessible] → Date observations and identify unknowns;
  document how an administrator refreshes them.
- [A green check is not independent proof of a safe diff] → Require human review
  and separately explain ruleset enforcement and bypasses.
- [PR CI may not exercise modified reusable workflow definitions] → Validate
  workflow changes separately and explicitly document the limitation.
- [Guard changes disrupt callers or releases] → Test a trigger matrix including
  push, tag, dispatch, workflow call, and pull request before merging.
- [Pricing changes or allowance assumptions skew estimates] → Provide sourced,
  dated inputs, per-category formulas, and sensitivity scenarios.

## Migration Plan

Add documentation and checklist, make only necessary workflow adjustments, then
validate PR and non-PR trigger behavior. An administrator can separately review
recommended protections; no remote setting changes are part of apply. Roll back
repository changes through a normal reviewed revert, and independently reverse
any administrator-applied configuration according to its change procedure.
