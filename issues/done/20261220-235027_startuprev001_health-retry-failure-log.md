# Make the first-attempt MCP health-check failure visible in agent.log

## Priority
Medium

## Summary
The post-startup MCP health check discards the reason of its first failed probe, so a startup that only became healthy after the delayed retry leaves no trace of the transient failure. Give the health path one first-failure log site and lock it with a test.

## Background
`scripts/agent/shared/retry_helper.py` documents that a first-attempt failure is logged as a masked warning before the retry delay, but that log exists only on the path where the helper itself makes the first attempt. `McpServerStarter.verify_health` in `scripts/agent/startup_mcp_starter.py` makes the first probe inline, discards the exception, and then calls the helper with `skip_first_attempt=True`, so neither side logs it. The spawn path in the same module logs its first failure (`McpServerStarter.start_servers` warns with the masked reason before calling the helper with `skip_first_attempt=True`), and `issues/done/20261219-215116_startuprev004_retry-silent-first-failure.md` fixed the identical swallowing inside the helper while recording the skip-at-call-site case as out of scope. `implementations/done/20261116-094712_01_scripts_agent_shared_retry_helper.py.md` describes the skip option as serving a caller that has "already made, and lost" the first attempt.

## Problem
When the first `/health` probe of a subprocess MCP server fails during warmup and the delayed retry succeeds, `agent.log` records only the post-retry success line. `_verify_single_health` and its readiness-failure path raise `RuntimeError` without logging the reason, and the inline handler around the first probe logs nothing, so the failed attempt leaves no evidence in `agent.log` or the startup report.

## Reason for Change
An operator reading `agent.log` cannot distinguish a clean startup from one that needed a retry, on the startup path the operations documentation tells operators to read. The same module already treats the equivalent spawn-path failure as worth a warning, so the silence on the health path is an unexplained asymmetry rather than a documented choice.

## Implementation Intent
Keep the exactly-two-attempt retry semantics already decided for the startup path, and give the health path the same single first-failure log site the spawn path has. Either let the helper own both attempts by dropping the inline probe, or log a masked warning at the call site mirroring `start_servers`. Whichever route is taken, exactly one site logs the first failure.

## Target Files or Areas
- `scripts/agent/startup_mcp_starter.py` (`McpServerStarter.verify_health`, `_verify_single_health`)
- `tests/agent/test_startup_mcp_starter.py`
- `scripts/agent/shared/retry_helper.py` (behavior reference only)

## Required Changes
- Make a failed first health probe produce one warning naming the server key and carrying the secret-masked failure reason.
- Keep the attempt count, the retry delay, and the shutdown race unchanged.
- Add a health-path test parallel to the spawn path's visible-first-failure test.

## Constraints
- Log text in English, per `rules/coding.md`; the reason stays secret-masked, per `skills/DESIGN.md` No secrets in output.
- `StartupInterrupted` behavior when shutdown fires during the retry delay must not change.
- The post-retry "(after retry)" info line stays as it is; no second log site for the same failure.
- Do not change `retry_helper.py` semantics; the fix belongs at the call site.

## Acceptance Criteria
- A health check that fails on the first probe and succeeds after the retry writes exactly one warning that names the server and carries the masked reason.
- A test in `tests/agent/test_startup_mcp_starter.py` asserts that line, and the existing startup MCP tests still pass.
- `uv run ruff check` and the CI mypy form report no finding on the changed files.

## Testing Expectations
Targeted pytest on `tests/agent/test_startup_mcp_starter.py` (the new first-failure case plus the existing probe-count cases), then the fast validation gates for the changed module. No full-suite run is needed for a single call-site change unless the gates select one.

## Documentation Impact
No documentation change is required by default. If `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` describes what the startup health check logs, keep that statement accurate to the shipped behavior; do not add a log-line catalog.

## Out of Scope
The repo-wide logging-port decision filed as issues/20261220-235029_startuprev003_agent-log-port-decision.md; the retry helper's own attempt semantics; the spawn-path logging that already exists; health timeout configuration.

## Dependencies
- `issues/done/20261219-215116_startuprev004_retry-silent-first-failure.md` (landed) — this issue covers only the skip-at-call-site case that issue listed as out of scope; re-verify the current helper behavior against source before implementing.
- `plans/done/20261115-215900_startrev002_mcp-start-retry-attempts.md` (landed) — defines the exactly-two-attempt semantics this fix must preserve.

## Unresolved Questions
- Whether the silent first attempt in `verify_health` is an intentional design or an oversight (`Needs confirmation`).
- Which of the two log-site routes the owner prefers: helper-owned attempts, or a call-site warning.

## AI Implementation Instruction
Change only the health-path failure handling in `McpServerStarter.verify_health` and its test module. Do not edit `retry_helper.py`. Do not add more than one first-failure log site. If the chosen route conflicts with the landed two-attempt design or with the shutdown-interrupt behavior, stop and report instead of adjusting the helper.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-235027
- **Related target files**: `scripts/agent/startup_mcp_starter.py`, `tests/agent/test_startup_mcp_starter.py`, `scripts/agent/shared/retry_helper.py`
