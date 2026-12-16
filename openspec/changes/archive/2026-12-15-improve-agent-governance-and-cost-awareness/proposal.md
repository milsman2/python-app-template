# Proposal

## Why

Agent-generated changes need the same accountable review and trustworthy checks as
human-authored work, but the repository lacks a documented end-to-end practice.
Maintainers also need a repeatable way to understand GitHub configuration and
forecast agent and automation costs without presenting assumptions as actual spend.

## What Changes

- Add repository-level review guidance and a pull request checklist for safely
  evaluating, testing, approving, and merging agent-generated changes.
- Strengthen the existing pull request CI workflow where needed so the documented
  checks run on the proposed changes without publishing images or releasing code.
- Document the observed Actions, ruleset, and Copilot-agent configuration, its
  verification limits, and actionable administrator recommendations.
- Provide a reusable, assumption-driven GitHub cost forecasting method with a worked
  example, sensitivity analysis, and directions for replacing illustrative inputs
  with current pricing and actual usage.
- Give engineers practical guidance for delegating work to agents, reviewing their
  output, handling sensitive information, and escalating uncertainty.

## Capabilities

### New Capabilities

- `agent-change-safety`: Safe pull request checks and review practices for
  agent-assisted repository changes.
- `github-operating-guidance`: Repository-specific configuration, adoption, and
  cost-forecasting guidance for GitHub and Copilot agents.

### Modified Capabilities

None.

## Impact

- Affects `.github/` workflows and pull request guidance, `README.md`, and
  repository documentation; application runtime behavior is out of scope.
- GitHub settings and billing data may require administrative access; the plan
  provides verification and recommendations, not unapproved remote changes or
  claims of actual charges.
- Existing reusable workflow consumers and release behavior must remain compatible;
  no new paid service or dependency is required.
