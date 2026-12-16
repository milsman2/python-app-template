# agent-change-safety Specification

## Purpose

Establish a safe, reviewable path for integrating human- and agent-authored
repository changes without exposing publishing privileges to untrusted changes.

## Requirements

### Requirement: Pull request validation
The repository SHALL run its lint, formatting, type-checking, and coverage-enabled
test checks against pull request changes, and report failures as failed checks.
Coverage-enabled tests SHALL run only after lint, formatting, and type-checking
checks pass. A skipped test job is not a passing test and SHALL be reported as
skipped or escalated, not treated as successful validation.

#### Scenario: Pull request has a failing check
- **WHEN** a pull request contains a lint, formatting, typing, or test failure
- **THEN** the corresponding pull request check reports failure

#### Scenario: A prerequisite check fails
- **WHEN** lint, formatting, or type checking fails and the test job is skipped
- **THEN** the test job is not reported as passed, and the pull request validation
  result remains incomplete until the failed prerequisite and tests are resolved

### Requirement: Pull request execution safety
Pull request validation SHALL NOT publish container images, create releases, or
require publishing secrets, including for pull requests from forks.

#### Scenario: Pull request from an untrusted fork
- **WHEN** an untrusted fork opens or updates a pull request
- **THEN** validation runs without publishing an image or release or requiring publishing secrets

### Requirement: Review checklist
The repository SHALL provide a pull request checklist that prompts authors and
reviewers to identify agent involvement, review the complete diff, verify tests
and security-sensitive changes, and record unresolved limitations.

#### Scenario: Preparing an agent-assisted pull request
- **WHEN** an engineer opens a pull request using the repository template
- **THEN** the checklist prompts for agent involvement, review, validation, and limitations

### Requirement: Human merge accountability
The repository SHALL document a human review and merge procedure that treats agent
output as untrusted, requires attention to failed or missing checks, and explains
that branch protections must be configured separately to enforce the procedure.

#### Scenario: Missing required validation
- **WHEN** a reviewer finds a failed, missing, or unverified check
- **THEN** the procedure directs the reviewer to resolve or explicitly escalate it before merging
