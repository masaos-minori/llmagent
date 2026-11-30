# Repair the call-state cross-process tests after the args_hash field

## Priority
High

## Summary
Sixteen tests in the two cross-process call-state modules fail with `TypeError:
ToolCallState.__init__() missing 1 required positional argument: 'args_hash'`. Each module
builds the Agent-side row through its own `_state_row()` helper, which never gained the field
the dataclass has required since 2026-11-25. Restore the field in both helpers so the modules
run their assertions again, without changing what they assert.

## Background
Confirmed by repository and runtime evidence (2026-11-30):

- `scripts/agent/workflow/tool_call_state_ops.py:28-40`: `ToolCallState` declares
  `args_hash: str` with no default.
- commit `0cd2e42e2` (2026-11-25, plan
  `plans/done/20261125-105505_mcpai004_logical-idempotency-key-replay.md`) added the field to
  the dataclass, the write path, and the `tool_call_state` canonical DDL. That plan's
  Implementation Target Files table names the `tests/agent/` modules and creates
  `tests/integration/test_replay_directive_across_restart.py`; the two modules this issue
  repairs are not rows of that table.
- The two modules were created one day earlier by
  `plans/done/20261123-234341_mcpdl006_two-layer-failure-verification.md` (commit `557baabbf`).
- CI evidence: run `46394306552` (master, 2026-11-30) reports 16 failed, 17081 passed, 19
  skipped, and every `FAILED` line names one of these two modules with that TypeError.
- Local evidence: at base `eb8797995` with no change applied, running the two modules plus
  `tests/agent/test_http_lifecycle_env_allowlist_integration.py` reports 17 failed, 17 passed;
  16 of the failures are these modules, and the 17th is tracked by `issues/20261130-204216_mdqops001_mdq-sqlite-schema-drift.md`.
- Measured collection: the two modules collect 22 tests; 16 fail and 6 pass. Failing nodes:
  matrix `x01` to `x07`, `x11`, `x16`; crash `c01` to `c05`, `c07`, `c08`.

## Problem
`tests/integration/test_call_state_matrix_across_processes.py:179` and
`tests/integration/test_call_state_crash_injection_across_processes.py:198` construct
`ToolCallState` with six keyword arguments while the constructor requires seven, so every test
that reaches `_assert_three_sources()` and then `resolve_state(_state_row(key))` raises before
any assertion runs. The cross-process state-classification coverage these modules exist to
provide is not executing.

## Reason for Change
- master's CI test job has failed on these 16 tests since 2026-11-25, so every push to master
  carries a red test job. Whether that job is configured as a required status check is a
  repository setting, not defined in `.github/workflows/ci.yml`: Needs confirmation.
- `args_hash` exists so a replay directive survives a restart. The modules that verify state
  classification across a process boundary are the ones that would have caught fixture drift,
  and today they verify nothing.

## Implementation Intent
The gap is in the test-side fixture, not in the production write path: the child acquires its
ledger row through `try_acquire_execution(..., args_hash, ...)` with the module's `_ARGS_HASH`
constant, and `_read_row()` already selects `args_hash` from `dedup_call_state`. Give the
fixture row the same canonical value the child acquired with — preferably read from the ledger
row the module already reads, so the fixture cannot drift from the persisted value — and leave
the assertions, the child script, the markers, and the store fixtures unchanged.

## Target Files or Areas
- `tests/integration/test_call_state_matrix_across_processes.py` (`_state_row`)
- `tests/integration/test_call_state_crash_injection_across_processes.py` (`_state_row`)
- `scripts/agent/workflow/tool_call_state_ops.py` (read only: the `ToolCallState` contract)

## Required Changes
- Pass `args_hash` into the `ToolCallState` construction in both `_state_row()` helpers.
- Source the value from the ledger row the module already selects where that is possible, and
  state in one comment line which side the fixture is proving.
- Run both modules and confirm the 16 failing tests pass while the 6 passing ones stay green.
- Keep `pytestmark = pytest.mark.integration` and the `tmp_path` plus loopback posture the
  module docstrings state (AC-006 there).

## Constraints
- No production-code change. `args_hash` is `NOT NULL` with no default by the archived
  mcpai004 design decision D1; do not add a dataclass default or make the field optional to
  make a test pass.
- Do not skip, `xfail`, deselect, or re-marker any of the 16 tests, and do not weaken or remove
  an assertion.
- Tests must not open any path under `/opt/llm`.
- `tools/normalize_test_args_hash.py` does not apply here: it rewrites
  `store.record_tool_call(...)` call sites only.

## Acceptance Criteria
- AC-1: collecting the two modules yields 22 tests and running them exits 0 with 0 failed.
- AC-2: no `TypeError` appears in that run's output.
- AC-3: each `_state_row()` supplies `args_hash`, and the supplied value equals the value the
  child acquired with for the same key.
- AC-4: `uv run python tools/check_test_taxonomy.py` reports no finding for either module.
- AC-5: master's CI test job reports 16 fewer failures and no remaining `args_hash` TypeError.

## Testing Expectations
- Targeted: `uv run pytest tests/integration/test_call_state_matrix_across_processes.py
  tests/integration/test_call_state_crash_injection_across_processes.py -q -p no:randomly`.
- Marker selection: `uv run pytest -m integration -q`, to confirm no sibling integration module
  relied on the incomplete helper.
- Static: ruff and mypy on the two files, plus `uv run python tools/check_test_taxonomy.py`.
- CI: the test job on master must show all 22 tests of these modules passing.

## Documentation Impact
No documentation change. The helpers are internal to the tests, and no documented contract,
responsibility boundary, or operational procedure changes.

## Out of Scope
- `tests/agent/test_http_lifecycle_env_allowlist_integration.py` and the deployed mdq store
  state: tracked by `issues/20261130-204216_mdqops001_mdq-sqlite-schema-drift.md`.
- `scripts/agent/workflow/tool_call_state_ops.py`, `ToolCallState`, the `tool_call_state`
  canonical DDL, and the recovery service behavior.
- Adding new cross-process cases or renaming existing test nodes.
- The `Governance Docs Consistency` job failure, which has an unrelated cause.

## Dependencies
- `plans/done/20261125-105505_mcpai004_logical-idempotency-key-replay.md` (archived) —
  introduced the required field; read it before changing the fixture.
- `plans/done/20261123-234341_mcpdl006_two-layer-failure-verification.md` (archived) — owns the
  two modules this issue repairs.
- `issues/20261130-204216_mdqops001_mdq-sqlite-schema-drift.md` — independent. Neither depends on the other, but master's CI test job
  turns green only after both are resolved; either order is safe.

## Unresolved Questions
- Whether `_state_row()` should read `args_hash` from the ledger row or restate the module
  constant. Reading it proves the persisted value; restating it keeps the fixture independent of
  the ledger read. Needs confirmation.
- Whether `McpCallRecoveryService.resolve_state()` uses the row's `args_hash` at all, or carries
  it only for directive reconstruction. This decides whether a comment must explain why the
  fixture supplies a value. Needs confirmation.
- Whether the archived mcpai004 release unit intended these two modules as target files, that
  is, whether the miss is a Plan gap worth recording as a process finding. Needs confirmation.

## AI Implementation Instruction
Edit only the two `_state_row()` helpers. Do not touch any file under `scripts/`, do not change
a test's assertions, markers, or fixtures, and do not add a default value to `ToolCallState`. If
passing the value appears to require a signature change in a production function, stop and
report instead of making that change. Keep the diff small, and re-run both modules and the
taxonomy gate before reporting.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan (filed from a `code-implementation` end-of-batch
  validation run)
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261130-204215
- **Related target files**: `tests/integration/test_call_state_matrix_across_processes.py`,
  `tests/integration/test_call_state_crash_injection_across_processes.py`,
  `scripts/agent/workflow/tool_call_state_ops.py`
