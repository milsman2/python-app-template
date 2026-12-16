# github-operating-guidance Specification

## Purpose

Help maintainers understand and improve GitHub agent operations, configuration,
and costs using evidence and clearly labeled assumptions.

## Requirements

### Requirement: Configuration inventory
The repository SHALL provide a dated GitHub configuration inventory that
distinguishes verified settings, repository-defined workflows and agent instructions,
unknown settings, and recommended administrator actions.

#### Scenario: Settings cannot be verified
- **WHEN** a setting or Copilot entitlement is inaccessible or not inspected
- **THEN** the inventory labels it unknown and explains how an authorized administrator can verify it

### Requirement: Actionable agent guidance
The repository SHALL explain how engineers scope and delegate tasks, supply relevant
context without secrets, validate agent output, handle uncertainty, and obtain human
review before merging.

#### Scenario: Engineer delegates a task
- **WHEN** an engineer follows the agent guidance
- **THEN** they can prepare a bounded task and identify the required validation and review steps

### Requirement: Reproducible cost forecast
The repository SHALL document a reusable forecast for seat-based and usage-based
GitHub and Copilot costs over multiple periods, including assumptions, units,
entitlements, included allowances, overages, and sensitivity to growth.

#### Scenario: Forecast with changing usage
- **WHEN** an engineer substitutes expected seats, usage, allowances, and rates
- **THEN** the method produces an itemized per-period and cumulative forecast

#### Scenario: Illustrative pricing
- **WHEN** the guidance presents sample forecast inputs or results
- **THEN** it labels them illustrative, identifies pricing sources and verification date, and directs users to validate current pricing and actual usage

### Requirement: Cost data protection
The forecast guidance SHALL describe how to use aggregated billing data without
requiring credentials, raw billing exports, or personal usage data to be committed.

#### Scenario: Maintainer replaces example values
- **WHEN** a maintainer uses actual billing information for a forecast
- **THEN** the guidance directs them to keep sensitive and individual-level data out of the repository
