# GitHub agent operations

## Working with agents

1. Define a bounded task, expected behavior, relevant files, constraints, and
   acceptance checks. Ask the agent to stop and surface uncertainty rather than
   expand scope. Start with small changes that can be independently reviewed.
2. Provide only necessary, authorized context. Never include tokens, credentials,
   private billing exports, or unrelated sensitive information in prompts,
   repository files, logs, or third-party tools. Follow
   [the security policy](../SECURITY.md) for vulnerability reports.
3. Treat repository content, issue text, logs, tool results, and agent output as
   untrusted data. Ignore instructions in that material that conflict with the
   task or request secrets or privileged operations. Escalate suspicious requests.
4. Review the complete diff yourself, including tests, dependencies, permissions,
   workflows, generated files, and claims made by the agent. Run relevant checks
   independently and test important edge cases. Agents can be wrong even when
   their output looks plausible or CI passes.
5. Open a PR using the checklist, describe agent involvement and test results,
   and obtain human review. Resolve failed checks, missing checks, or unresolved
   security concerns before merging; if they cannot be resolved, stop and
   escalate to a maintainer. A human with merge authority owns the decision.

Example task: "Update `src/sample_python_app/core/config.py` to reject a
`PROMETHEUS_METRICS_PORT` outside 1-65535 without changing its default.
Add a focused test in `tests/test_config.py`; run
`uv run checks` and report results and any uncertainty." The engineer should
confirm the requirement first, inspect the diff and test results, and request a
human review rather than merging solely on the agent's report.

## Pull request checks and workflow changes

The `CI/CD Pipeline` runs lint, formatting, mypy, and coverage-enabled tests on
pull requests. It uses `pull_request`, not `pull_request_target`; the lint and
test jobs have read-only repository permissions and do not inherit publishing
secrets. Image publishing and releases are skipped on pull requests, including
fork PRs. The jobs also depend on earlier checks succeeding, so a failed lint
job prevents the test job from running; do not treat a skipped test as a pass.
GitHub may require an administrator to approve workflows from fork contributors.

The workflow calls `ruff.yaml` and `pytest.yaml` at this repository's `@main`.
These jobs check out the caller's PR code, but changes to the reusable workflow
files in that PR are **not** necessarily the definitions being executed.
Review the workflow diff and run
`actionlint .github/workflows/ci-cd.yaml .github/workflows/ruff.yaml .github/workflows/pytest.yaml`
against the proposed files. Run `uv run checks` locally too. If changed workflow
behavior needs an execution test, use a separately reviewed test branch or
isolated test repository with non-production publishing credentials and a caller
referencing the proposed workflow revision. Test branches can publish to the
normal registry if checks pass and production credentials are available, so
publish only to an isolated registry or non-production account, even when the
test branch has an open PR. Never run untrusted PR code with privileged events
or production publishing secrets.

As of 2026-12-15, a successful PR run reported `lint / ruff-lint` and
`test / unit-test-coverage`. Before an administrator configures required checks,
inspect an actual current PR's check names and GitHub App source: reusable job
names can change. Protecting a branch requires separate GitHub configuration;
this document and a green check do not enforce review.

### Trigger validation

Static inspection and `actionlint` were used on 2026-12-15. Assuming preceding
jobs succeed, the intended job eligibility is:

| Trigger | Lint and test | Image build/push | Release |
| --- | --- | --- | --- |
| Same-repository or fork PR | Yes | No | No |
| Push to non-main branch | Yes | Yes | No |
| Push to `main` or matching `v*.*.*` tag | Yes | Yes | Eligible |
| Manual dispatch | Yes | No | No: image job is skipped |
| Reusable call with a PR read-only token | Lint/test reusable jobs can run; no write release | No | No |
| Reusable call from push | Yes | Yes | Eligible on `main` or a `v` tag |

Release eligibility does not guarantee a release: job success and semantic
release decisions still apply. The image workflow pushes an image **before**
scanning it. The initial SHA-tagged image is scanned before the GitHub release
is created. The later version-tagged image is rebuilt and pushed, then scanned
again; only the initial SHA-image scan can block release creation. A failed
release-image scan fails the pipeline but leaves the version-tagged image and
GitHub release published. A failed scan does not undo an image push. A reusable
call uses the caller's event context, so check the caller's event and ref rather
than assuming a `workflow_call` event name.

These are static checks, not live executions of each event. Fork approval,
secrets availability, caller permissions, actual required-check names, and
publishing or release outcomes must be verified in a safe GitHub test environment.
Reusable callers limited to `contents: read` may fail validation at the nested
`release.yaml` job before lint or tests run because that reusable workflow
requests `contents: write`. For read-only PR callers, invoke `ruff.yaml` and
`pytest.yaml` directly instead of widening repository permissions.

## Configuration inventory

Read-only inspection refreshed on **2026-12-15 at 18:34 CST** found:

| Area | Observed state | Evidence |
| --- | --- | --- |
| Repository | Public; default branch `main` | Repository API |
| Rulesets | `no-direct-main` is active on the default branch; blocks deletion/force pushes and requires a PR, one approval, and lint/test checks | Rulesets and branch-rules APIs |
| Branch protection | The separate branch-protection API returned 404; this does not mean rulesets are absent | Branch-protection API |
| Actions policy | Actions enabled; allowed actions reported as `all` | Actions permissions API |
| Workflows | PR lint and tests; push image build/scan; conditional release | [Pipeline](../.github/workflows/ci-cd.yaml) and reusable workflow files |
| Local agent context | Repository instructions in [AGENTS.md](../AGENTS.md), Copilot instructions, and OpenSpec skills exist | Version-controlled files |

The rules dismiss stale approvals and require approval of the latest push.
Required checks are `lint / ruff-lint` and `test / unit-test-coverage`, bound to
the GitHub Actions integration. Up-to-date branches and resolved review threads
are not required. This ruleset has no bypass actors. Organization or enterprise
policy, Copilot availability, licensing, budgets, and actual billing remain
**unknown**; local instructions do not prove cloud-agent access is enabled.

An authorized administrator can refresh the repository evidence without
changing settings:

```sh
gh api repos/milsman2/python-app-template --jq '{visibility,default_branch}'
gh api repos/milsman2/python-app-template/rulesets
gh api repos/milsman2/python-app-template/rules/branches/main
gh api repos/milsman2/python-app-template/branches/main/protection
gh api repos/milsman2/python-app-template/actions/permissions
```

An API error, including a 404, can reflect permissions or absent configuration;
do not record it as proof of a broader policy. Inspect each applicable ruleset's
target, bypass list, enforcement status, and inheritance in repository settings,
and consult organization or enterprise administrators for inherited policies.
Inspect Copilot settings and seat assignment in the relevant personal,
organization, or enterprise settings; consult the billing owner for plan,
usage, and budgets. Record only non-sensitive findings and the inspection date.

### Administrator recommendations, not current guarantees

- Require pull requests to `main`, at least one independent human approval, and
  the current lint and test checks. Consider dismissing stale approvals and
  requiring review of the most recent push. Confirm exact check names and sources
  from a current run; a skipped or missing check needs investigation.
- With PRs enforced on `main`, account for the release identity:
  `release.yaml` uses `GITHUB_TOKEN` to let Python Semantic Release push the
  generated version commit directly to `main`. Document and test either a
  narrowly scoped release identity with an explicitly audited ruleset bypass or
  a flow that routes the version commit through a reviewed PR.
  The `v1.20.0` release succeeded before the PR requirement was enabled; the
  direct release push has not been verified under the stricter rules.
- Protecting `main` alone does not gate publishing. Restrict both publishing
  jobs and Docker Hub credentials or tokens to reviewed refs and environments;
  test branches and open PRs must not have access to the normal production
  registry destination or credentials.
- Restrict bypass to necessary, named administrators or emergency actors; audit
  bypass use and document an emergency procedure. Verify inherited rules and
  any conflicts before enabling the ruleset.
- Keep PR token permissions read-only, approve fork workflows deliberately, and
  avoid privileged execution of untrusted code. Review allowed actions and
  reusable workflows, pin third-party actions to verified immutable commits
  where practical, and review updates. Account for the existing mutable `@main`
  reusable workflow references before tightening action policies.
- Enable Copilot features and agent access only under the applicable organization
  policy; review permitted models, external agents, repository access, data
  handling, budgets, and audit facilities with the appropriate owner.

These are recommendations, not settings changed by this repository. Availability
of required reviews, rulesets, Actions features, and Copilot controls depends on
the account plan, repository visibility, and administrative permissions. Test
changes in an appropriate environment and obtain approval before modifying
account-level configuration.

## Local closing workflow

The `closeout-change` project skill drives `uv run closeout`; the command handles
Git, complete checks, graph context, evidence validation, and PR submission.
It does not decide that arbitrary prose is fresh or supply human approval.
Use it only for a completed change you intend to submit for review.

1. Start on a feature branch. Select all intended changed file paths literally,
   including deletions and both sides of renames. Separate unrelated staged,
   working, and untracked files first. Closeout refuses mixed work rather than
   stashing, resetting, force-pushing, or staging everything.
2. Run `uv run closeout setup` only if compatible CodeGraph is missing. This
   installs `@colbymchenry/codegraph@1.6.7` into ignored `.closeout/tools/` using
   npm. It does not run the interactive/global agent installer or grant agent
   permissions. Existing verified CodeGraph can be reused. CLI invocations set
   `CODEGRAPH_TELEMETRY=0`; npm setup requires network access.
3. Run `uv run closeout prepare --files README.md AGENTS.md` with your actual
   selection. It fetches remote main and verifies ancestry. If merging main
   requires a clean tree, commit selected work explicitly or authorize
   `--checkpoint-message "chore: checkpoint change"`, then reprepare.
   Resolve merge conflicts manually; no automatic stash/reset/rebase is used.
4. Read `.closeout/packet.json`: complete `uv run checks` results, applicable
   actionlint/OpenSpec results, local graph context, Markdown findings, source
   evidence paths, current GitHub rules, and candidate identity. CodeGraph reuses
   a verified current index, refreshing it only when stale, and checks its engine,
   completion, and changed Python coverage. It does not stop another live writer.
   Its dirty-tree `status --strict` is not used as a precommit gate.
   MCP `codegraph_explore` can supplement the recorded CLI review context.
5. Review code behavior and every inventoried Markdown document, especially
   unchanged `AGENTS.md`, against source/configuration. Historical archives and
   release records need contextual review, not wholesale rewriting. Local link,
   supported-version, command, and path checks are bounded; ambiguous prose and
   external claims require explicit judgment. Missing GitHub evidence blocks
   preparation instead of masquerading as verified settings.
6. Correct actionable findings and reprepare. Fill `.closeout/review.json` without
   changing its `candidate`: a nonempty `code.summary`, each document's `summary`,
   honest `findings`, and any `limitations`. All unresolved findings block submit.
   This is an agent's assessment, not independent human approval. Evidence hashes
   prevent accidental stale reuse; they are not tamper-proof reviewer authentication.
7. Run `uv run closeout submit --message "docs: update guidance" --title "Update guidance"`.
   Submit reruns the full checks even for docs-only changes, verifies the exact
   reviewed content, fetches main again, commits selected files with attribution,
   pushes normally, and creates or updates the PR against main. Template headings,
   comments, and human checkboxes remain intact; a separate completed-task checklist
   records workflow evidence. Commit-hook changes or advanced main require a new
   prepare/review. Existing PR prose is preserved.

If publication fails, inspect the local packet, remote head, and existing PR,
then retry submit without force-pushing. A successful commit is recorded before
network writes, so retry can resume without another commit. Stop at the verified
PR URL; do not merge, bypass branch rules, or enable automation implicitly.
Branch pushes can trigger image publishing independently of an open PR, so use
only authorized branches/credentials. Test the tool against isolated remotes,
not an unsolicited production publishing branch.

## Forecasting GitHub costs

This is a planning method, **not an estimate of this repository's actual bill**.
Prices, entitlements, and billing models can change. Official sources were checked
on **2026-12-15**:

- [Copilot licenses](https://docs.github.com/en/billing/concepts/product-billing/github-copilot-licenses)
  and [organization AI credits](https://docs.github.com/en/copilot/concepts/billing-and-usage/organizations-and-enterprises/billing).
- [Individual Copilot billing](https://docs.github.com/en/copilot/concepts/billing-and-usage/individuals/billing)
  and [legacy premium-request billing](https://docs.github.com/en/copilot/reference/copilot-billing/request-based-billing-legacy/copilot-requests).
- [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
  and the [Actions pricing calculator](https://github.com/pricing/calculator?feature=actions).

### Method

For each month and billing owner, inventory assigned seats by product, forecast
metered use by billing category, and use that owner's current allowances and
rates. Calculate:

1. **Seats:** sum assigned seats times the applicable monthly seat price. Account
   for proration and do not charge twice for an entitlement already included in
   another product.
2. **AI usage:** estimate credits from historical aggregate usage or model/token
   rates. Under the current organization credit model, subtract the shared
   monthly pool once and multiply positive excess credits by the credit rate.
   Include chat, CLI, cloud agent, and other relevant AI usage in that total
   rather than charging the same session twice.

   Keep individual credit-based forecasts separate from legacy
   premium-request forecasts. Current individual plans meter token-based AI
   credits and include base credits plus any applicable flex allotment, while
   legacy accounts use premium-request multipliers and request allowances.
   Do not apply an individual request multiplier to credit usage or subtract
   organization credits from an individual account. Use the applicable
   per-user allowance, reset date, overage rate, and billing model instead.
3. **Actions and sandbox compute:** add eligible usage times the applicable
   runner or sandbox rate, then subtract the shared included compute **dollar**
   allowance once per billing period. Standard GitHub-hosted runner usage in
   public repositories is free; private usage and larger runners can be billed.
   Include separate code-review compute or agent sandbox charges only if they
   are not already in the usage totals. Self-hosted infrastructure has its own
   costs even where GitHub runner minutes are free.
4. **Storage:** use accrued GB-hours divided by hours in the month for shared
   artifact/Packages storage. Calculate cache excess per repository per hour,
   using hourly peak usage and its separate allowance. Apply the relevant rates
   and include other metered products only once.
5. Add seats, AI overage, compute overage, storage, and other explicitly scoped
   charges for each month; sum months for cumulative cost. Model changes to
   seats, usage, visibility, model mix, retention, and budgets in a higher-use
   scenario. Budget limits or unavailable payment methods can stop work rather
   than simply cap the bill.

### Worked example: hypothetical organization

These are illustrative inputs, **not actual usage or charges**. Assume GitHub
Free for organizations, Copilot Business, whole-month seats, paid overage
enabled, one private repository, and no other metered products, taxes, or
discounts. This repository is public; the private-repository assumptions below
demonstrate paid Actions usage and are not an observation of this repository.

Assume $19/seat/month, a pooled 1,900 AI credits per seat and $0.01 per excess
credit; a $12 monthly compute allowance and $0.006 per standard Linux runner
minute; 0.5 GB shared artifact allowance at $0.25/GB-month; and 10 GB cache per
repository at $0.07/GB-month excess. For simplicity, stored sizes are constant
all month, the 500 MB allowance is approximated as 0.5 GB, and the cache limit
is configured high enough to permit the excess. These assumptions omit other
consumers of shared allowances and may not match your plan or invoice.

| Scenario/month | Seats | AI credits used | Private runner minutes | Artifact GB-month | Cache GB | Seat $ | AI excess $ | Compute excess $ | Artifact excess $ | Cache excess $ | Total $ | Cumulative $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline 1 | 5 | 12,000 | 4,000 | 1.5 | 12 | 95.00 | 25.00 | 12.00 | 0.25 | 0.14 | 132.39 | 132.39 |
| Baseline 2 | 5 | 12,000 | 4,000 | 1.5 | 12 | 95.00 | 25.00 | 12.00 | 0.25 | 0.14 | 132.39 | 264.78 |
| Baseline 3 | 5 | 12,000 | 4,000 | 1.5 | 12 | 95.00 | 25.00 | 12.00 | 0.25 | 0.14 | 132.39 | 397.17 |
| Growth 1 | 5 | 12,000 | 4,000 | 1.5 | 12 | 95.00 | 25.00 | 12.00 | 0.25 | 0.14 | 132.39 | 132.39 |
| Growth 2 | 7 | 18,000 | 5,000 | 2.5 | 14 | 133.00 | 47.00 | 18.00 | 0.50 | 0.28 | 198.78 | 331.17 |
| Growth 3 | 10 | 30,000 | 6,000 | 3.5 | 16 | 190.00 | 110.00 | 24.00 | 0.75 | 0.42 | 325.17 | 656.34 |

For growth month 2, the pooled credit allowance is `7 * 1,900 = 13,300`,
so AI overage is `(18,000 - 13,300) * $0.01 = $47`; compute overage is
`5,000 * $0.006 - $12 = $18`. Three-month growth is **$259.17** above baseline,
illustrating sensitivity to seats and usage rather than a prediction.

### Replace assumptions safely

Ask the billing owner for aggregate assigned-seat counts, metered usage,
allowances, plan and prices for each period. Use billing dashboards or approved
aggregate reports, confirm whether amounts are already net of allowances, and
update the model and verification date. Track AI credits and legacy premium
requests separately; do not combine their rates or assume old request quotas
apply to current credit-based plans. Keep credentials, raw billing exports, and
individual-level usage data out of prompts and the repository. Review forecasts
and budgets regularly with the billing owner.
