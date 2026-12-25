# Test fixtures leak sqlite connections across the suite

## Priority
Medium

## Summary
Test-side `sqlite3.Connection` objects are left unclosed in several test modules, producing 1036 `ResourceWarning: unclosed database` warnings in the filtered full-suite run. Close the leaked connections in the five top-contributing modules' fixtures and measure the reduction.

## Background
Measured at HEAD `7a3976450` during the 2026-12-25 whole-suite test audit (`docs/test_suite_audit_report.md`, Finding F-002; Task T-001). The filtered full-suite run `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan" -q --cov=scripts` reported `20634 passed, 1 skipped, 1080 warnings`; 1036 of them are `ResourceWarning: unclosed database in <sqlite3.Connection object ...>` (`grep -c 'ResourceWarning' <run output>`). `pyproject.toml` carries no `filterwarnings` setting (`grep -n filterwarnings pyproject.toml` reports no match), so the warnings are surfaced, not suppressed. Top contributors, aggregated from the pytest warnings summary (`sed -n '/warnings summary/,$p' <run output> | grep -oE '^tests/[^:]+\.py' | sort | uniq -c | sort -rn`): `tests/mcp_servers/test_mcp_dispatch.py` 96, `tests/agent/test_agent_session.py` 73, `tests/agent/test_session_message_repo.py` 70, `tests/db/test_rag_consistency.py` 57, `tests/rag/ingestion/test_ingester.py` 49. Example leak site: `tests/mcp_servers/test_mcp_dispatch.py:97` `conn = sqlite3.connect(store.db_path)` inside a fixture body with no close. Post-audit commits `23116acc1` (removed the `/undo` and `/history` commands with their tests) and `526bf505d` shrink the measured counts in `tests/agent/test_agent_session.py` and `tests/agent/test_session_message_repo.py`; re-measure the per-module counts at the implementation HEAD before acting.

## Problem
Connections opened by test fixtures and pins are never closed, so the suite's pass signal cannot detect resource-management regressions in test code: a pin that drops a needed close today looks identical to one that keeps it. The warning noise (1036 lines) also buries any new warning a later cycle introduces.

## Reason for Change
The audit established the exact population and its top contributors; fixing the top five modules removes about a third of the measured warnings in one cycle and makes the warning count a measurable hygiene gate for later cycles.

## Implementation Intent
Audit each leaked connection site in the five top modules (fixture bodies and def-local opens that outlive the def), and close them deterministically — fixture teardown (`try/finally` or a context manager). Do not suppress the warnings with a `filterwarnings` setting; suppression would hide the class instead of removing it, against the `taudit005` suppression-allowlist direction. Record the residual count and the decision for it.

## Target Files or Areas
- `tests/mcp_servers/test_mcp_dispatch.py`
- `tests/agent/test_agent_session.py`
- `tests/agent/test_session_message_repo.py`
- `tests/db/test_rag_consistency.py`
- `tests/rag/ingestion/test_ingester.py`
- `pyproject.toml` (read-only unless the owner decides on a `filterwarnings` gate)

## Required Changes
- For each of the five modules, enumerate the `sqlite3.connect` sites whose connections are not closed (per-file `rg -n 'sqlite3.connect' <file>` compared against closes) and add teardown closes without changing what the pins assert.
- Re-run the filtered full suite and re-count `ResourceWarning` lines; record before/after counts.
- Record in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` the decision for the residual population (keep reducing per-file, or accept with a recorded count).

## Constraints
- No production-code change; the leaks are test-side.
- No global `filterwarnings = error|ignore` without an owner decision (suppression policy is owned by the frozen `taudit005` Plan's allowlist direction).
- Fixture semantics must not change: a pin that asserts against a still-open connection during the def must keep working; the close belongs in teardown.
- The suite runs under `-n logical` xdist; teardown must not close a connection another live def still uses (per-fixture ownership, not a shared close).

## Acceptance Criteria
- The five top modules contribute 0 `ResourceWarning: unclosed database` lines in a filtered full-suite run.
- The suite-wide `ResourceWarning` count drops from 1036 by at least 345 (the five modules' measured sum) and the re-count command is recorded.
- The filtered full suite is green with no new failure.
- `git status --porcelain` after the cycle lists only the touched test modules and the governance document.

## Testing Expectations
No new test module: this is a test-code cleanup. Regression is the filtered full-suite run plus per-module runs (`uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q` etc.) before/after. `tools/check_conftest_integrity.py` and `tools/check_test_taxonomy.py` must still report no findings.

## Documentation Impact
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`: one entry recording the residual-population decision (Needs Confirmation item → decision).

## Out of Scope
- Production modules that themselves leak connections (none measured; the warnings all trace to test-side opens).
- `filterwarnings = error` as a CI gate (owner decision, recorded as an Open question).
- The remaining 13 contributing modules beyond the top five (later cycles).

## Dependencies
`plans/20261224-223904_taudit005_suppression-allowlist-pruning.md` (frozen): its suppression policy is why this Issue fixes rather than suppresses. No blocking dependency.

## Unresolved Questions
- Whether, after cleanup, the suite should add `filterwarnings = error::ResourceWarning` for the audited directories as a gate. Needs confirmation before implementation lands the config.

## AI Implementation Instruction
Close test-side connections in fixture teardowns of the five named modules only; verify per module that def counts and assertions are unchanged; measure the warning counts with the exact commands recorded in Background before and after; do not add global warning filters.

## Traceability
- **Workflow phase**: `test-audit` (whole-suite audit of 2026-12-25, Task T-001 / Finding F-002)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-072351
- **Related target files**: `tests/mcp_servers/test_mcp_dispatch.py`, `tests/agent/test_agent_session.py`, `tests/agent/test_session_message_repo.py`, `tests/db/test_rag_consistency.py`, `tests/rag/ingestion/test_ingester.py`, `pyproject.toml`
