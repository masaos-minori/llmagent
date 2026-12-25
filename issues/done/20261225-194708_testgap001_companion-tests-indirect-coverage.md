# Add direct companion tests for modules covered only through composition

## Priority
Medium

## Summary
Add companion test files that directly import and pin the public behavior of `scripts/` modules which today have no test naming them: they are exercised only through parent modules' tests. Cover their measured uncovered branches.

## Background
Found by the 2026-12-25 whole-suite analysis (import/patch-string/subprocess-name mapping of all 790 test files against the 457 `scripts/` modules, cross-checked with the `coverage.xml` of the `run_validation_gates.py --full` run of 2026-12-25). All of these modules show high line coverage because parent tests execute them, yet no test file references them (Explicit in code, confidence High):

- `agent/commands/cmd_config_display.py`, `agent/commands/cmd_config_stats.py`, `agent/commands/mixin_base.py` — 100% coverage only via `cmd_config` and command-dispatch tests.
- `agent/services/mcp_tool_discovery_fetch.py` (348 lines, 11 public defs) — 100% only via `mcp_tool_discovery_registry` tests.
- `agent/tool_call_identity.py` — 100% only via `tool_runner` / `tool_state_rows` tests.
- `mcp_servers/dedup_gate.py` — 95% (124/131 lines; uncovered 116, 420, 426, 447, 448, 451, 452) via `dispatch.py` tests.
- `shared/mcp_dedup_claim.py` — 94% (94/100; uncovered 93, 94, 95, 146, 147, 148) via `mcp_dedup_ledger` tests.
- `mcp_servers/github/github_service_file.py`, `github_service_issues.py`, `github_service_pull_requests.py`, `github_service_repository.py` — 100% only via the composed `github_service` tests.

The companion-test pattern is established in this repository (`taudit001`, `taudit002`, and the tools-side `toolcov001`).

## Problem
With no direct pin, a rename or a local behavior change in these modules is caught indirectly, if at all; the named uncovered lines (dedup_gate's gate-decision branches, mcp_dedup_claim's failure paths) have no test at all.

## Reason for Change
The config display/stats output and the dedup layers are actively changing surfaces, and the analysis just located the exact uncovered branches — recording them as pins now is cheap, later is not.

## Implementation Intent
One companion test file per module, following each area's existing naming convention (`tests/agent/commands/`, `tests/agent/services/`, `tests/agent/`, `tests/mcp_servers/`, `tests/shared/`). Pin each module's public boundary: display output shape for the `cmd_config_*` commands, the mixin contract for `mixin_base`, the fetch/registry interaction for `mcp_tool_discovery_fetch`, identity derivation for `tool_call_identity`, the gate decision branches of `dedup_gate` including the uncovered lines, claim acquisition/failure semantics of `mcp_dedup_claim`, and each `github_service_*` mixin's tool surface. Pins that record observed behavior without a requirement source take the characterization marker; a contract marker is used only where a citation exists.

## Target Files or Areas
- new companion tests under `tests/agent/commands/`, `tests/agent/services/`, `tests/agent/`, `tests/mcp_servers/github/`, `tests/mcp_servers/`, `tests/shared/`
- the eight modules listed in Background (test-only; no production edits)

## Required Changes
- Add companion test files directly importing each listed module.
- Add cases that execute the uncovered lines measured in Background (`mcp_servers/dedup_gate.py` 116, 420, 426, 447-448, 451-452; `shared/mcp_dedup_claim.py` 93-95, 146-148).
- Register characterization/contract markers per `check_test_taxonomy.py` rules.

## Constraints
- No production-code behavior changes; a test that cannot pass without changing production code is a finding to report, not a license to edit.
- Tests must not touch real `/opt/llm` production paths (no `production_paths_allowed` marker).
- Keep each companion file within the repo test-size conventions.

## Acceptance Criteria
- Each module listed in Background is imported by at least one test file whose filename names it or its area companion convention.
- The named uncovered lines execute under the new tests in a fresh `coverage.xml` run, or a deliberate documented exemption replaces them.
- The affected domain test suites pass and the validation gates are green.

## Testing Expectations
New companion tests plus the affected domain suites (`tests/agent`, `tests/mcp_servers`, `tests/shared`); `uv run python tools/check_test_taxonomy.py`; a coverage run comparing uncovered-line counts before and after.

## Documentation Impact
N/A: no `docs/` change expected; the pins live in tests.

## Out of Scope
Adding `tools/` to coverage measurement or to test coverage (tracked separately in `20261225-194709_toolcov002_coverage-measure-tools.md`); consolidating duplicate tests (`20261225-194707_testdup001_consolidate-duplicated-test-bodies.md`); any production-code fix.

## Dependencies
N/A: none blocking. Pattern precedent: `issues/done/20261225-072843_toolcov001_four-untested-tools-lack.md` and `plans/done/20261225-095249_toolcov001_four-untested-tools-lack.md`.

## Unresolved Questions
Priority order across the eight modules — the analysis recommends `mcp_servers/dedup_gate.py` and `shared/mcp_dedup_claim.py` first because they are the only ones with measured uncovered branches. Whether the `cmd_config_*` display behavior is instead declared covered-by-parent by owner decision.

## AI Implementation Instruction
Implement module by module, running the domain suite after each. Mark observed-behavior pins as characterization unless a requirement citation exists. Report any uncovered branch whose behavior looks wrong rather than pinning a suspected bug silently.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan; found during the 2026-12-25 test-suite analysis
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-194708
- **Related target files**: `scripts/agent/commands/cmd_config_display.py`, `scripts/agent/commands/cmd_config_stats.py`, `scripts/agent/commands/mixin_base.py`, `scripts/agent/services/mcp_tool_discovery_fetch.py`, `scripts/agent/tool_call_identity.py`, `scripts/mcp_servers/dedup_gate.py`, `scripts/shared/mcp_dedup_claim.py`, `scripts/mcp_servers/github`
