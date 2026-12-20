# Restore four failing mdq health and audit tests after capacity activation

## Priority
High

## Summary
Four mdq tests fail deterministically on `master` since commit `f57033105` (capacity thresholds activated across agent, rag, and mdq). Make the full test suite green for these tests by finding out whether the mdq code or the tests are wrong, and fixing that side.

## Background
- Evidence (`Verified by test`): with `uv run pytest tests/mcp_servers/test_mdq_audit.py tests/mcp_servers/mdq/test_mdq_health.py tests/mcp_servers/mdq/test_mdq_health_endpoint.py -p no:randomly`, 4 tests fail and 41 pass. The same 4 fail in a clean `git worktree` of `HEAD` (`701a40f66`), so no working-tree change causes them.
- Evidence (`Verified by test`): the same command passes (45 passed) at `e9acf88b5`, the parent of `f57033105`, and fails (4 failed) at `f57033105` and at every later commit tried (`de59e27ce`, `56d4015dd`, `074e87502`, `3ae0ed075`, `ee3921937`, `c3ed60da0`).
- `f57033105` changes `scripts/mcp_servers/mdq/mdq_capacity.py` (new), `mdq_server.py`, and `health_check.py`: the mdq server now supplies its capacity sampler's tracker to the health body, and "a critical level refuses ... mdq writes" (commit message). Its source plan is `plans/done/20261219-160356_capthr001_apply-capacity-thresholds-activation.md`.
- Failing tests and observed messages (`Verified by test`):
  - `tests/mcp_servers/mdq/test_mdq_health.py::TestHealthReportsStateCodes::test_ready_body_reports_the_corpus_capability_as_ok`: `assert 'degraded' == 'ok'` for `capabilities["mdq.corpus"].state`.
  - `tests/mcp_servers/mdq/test_mdq_health_endpoint.py::TestHealthEndpointReady::test_ready_body_reports_the_capability_state`: the same assertion.
  - `tests/mcp_servers/test_mdq_audit.py::TestIndexPathsAudit::test_mixed_scenario_counts`: `KeyError: 'indexed_count'` on the persisted audit `details_json`.
  - `tests/mcp_servers/test_mdq_audit.py::TestRefreshIndexAudit::test_detail_reports_refresh_summary_counts`: the same `KeyError`.
- The four failures were found by the full-suite run of `uv run python tools/run_validation_gates.py --full --only pytest` (which fails), and `tools/compare_test_baseline.py` reports none of them as a known failure.
- The cause is `Needs confirmation`: it may be a code regression (the health body reports `degraded` and the audit detail lacks the counts after a write), a host-dependent capacity level (the thresholds in `config/mdq_mcp_server.toml` are evaluated against the state of the machine that runs the tests), or test fixtures that do not set the new capacity wiring up.

## Problem
The default test selection of this repository is red on `master`. Every `code-implementation` Step 4 full-suite run now reports these failures, so a real regression in a later change cannot be told apart from them. If the cause is a code regression, a ready mdq server may report `degraded` and a write may lose its audit counts.

## Reason for Change
The failures started on 2026-12-19 and every commit since keeps them, and the red suite hides new failures. If the cause is a regression, it affects readiness reporting of a production server, so it should be settled before the next deployment of mdq.

## Implementation Intent
First establish which side is wrong by reading why the health body is `degraded` in the test setup (the recorded capacity level and degraded reasons) and why the persisted audit detail lacks `indexed_count`. Then fix that side with the smallest change:
- If the capacity activation is wrong, correct the mdq code and keep the new capacity behavior that `f57033105` intended (critical level refuses writes).
- If the tests are wrong, make their setup independent of host state (a fixed capacity level or an injected sampler) rather than loosening the assertions.
Preserve the intended capacity behavior and the existing audit contract.

## Target Files or Areas
- `tests/mcp_servers/mdq/test_mdq_health.py`
- `tests/mcp_servers/mdq/test_mdq_health_endpoint.py`
- `tests/mcp_servers/test_mdq_audit.py`
- `scripts/mcp_servers/mdq/mdq_capacity.py`
- `scripts/mcp_servers/mdq/mdq_server.py`
- `scripts/mcp_servers/mdq/health_check.py`

## Required Changes
- Determine, with evidence, why the health body is `degraded` and why the audit detail lacks `indexed_count` in these tests.
- Fix the identified cause in the code or in the tests.
- Confirm the four tests pass alone and in the full default selection.
- If a test depends on host state, record how it is now isolated.

## Constraints
- Do not weaken an assertion to make a test pass; a loosened assertion needs its reason recorded in the test.
- Tests must not read or write production paths under `/opt/llm` (see the existing production-isolation rules in `skills/python-test-and-fix/SKILL.md`).
- Keep the capacity thresholds shipped in `config/mdq_mcp_server.toml` unchanged unless the investigation proves them wrong.

## Acceptance Criteria
- `uv run pytest tests/mcp_servers/test_mdq_audit.py tests/mcp_servers/mdq/test_mdq_health.py tests/mcp_servers/mdq/test_mdq_health_endpoint.py` passes (45 passed) on a clean checkout.
- The same command passes in a clean `git worktree` of the fixing commit.
- The cause is stated in the commit message or the Plan (code regression, host-dependent level, or fixture gap).
- `uv run python tools/compare_test_baseline.py` reports none of the four tests as a failure.

## Testing Expectations
- Run the three test files above, then the default full selection once.
- Add a regression test when the cause is a code regression (for example a ready body is `ok` and a write detail carries the counts).
- Run `ruff`, `mypy`, and `bandit` on any changed Python file.

## Documentation Impact
Not expected. If the investigation shows the documented health or audit contract differs from the code, record the difference as a Known Issue or `Needs confirmation` item instead of rewriting the contract here.

## Out of Scope
- Eventbus health test failures of the full-suite run (filed separately as `issues/20261220-110414_ebhealth001_eventbus-health-flaky.md`).
- Changing the capacity threshold values or the capacity policy.
- The pending shell readiness work (`implementations/20261220-102751_01_scripts_mcp_servers_health_response.py.md` and its sibling procedures).

## Dependencies
N/A: none

## Unresolved Questions
- Why is `mdq.corpus` `degraded` in the test setup (capacity level, degraded reasons)? `Needs confirmation`
- Does the capacity level in these tests depend on the host (disk or database size) or only on the code? `Needs confirmation`
- Is `indexed_count` missing from the persisted audit detail because a write is now refused or because the detail shape changed? `Needs confirmation`
- Does the pending `mcpready001` health-response work touch the same readiness mapping? `Needs confirmation`

## AI Implementation Instruction
Investigate before editing: reproduce the four failures, print the degraded reasons and the audit detail, and state the cause. Change only the files named in Target Files or Areas. Do not edit the capacity thresholds, other mdq tests, or unrelated health code. If the cause turns out to be a production behavior change, stop and report it instead of editing the tests.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-110343
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_health.py`, `tests/mcp_servers/mdq/test_mdq_health_endpoint.py`, `tests/mcp_servers/test_mdq_audit.py`, `scripts/mcp_servers/mdq/mdq_capacity.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/mdq/health_check.py`
