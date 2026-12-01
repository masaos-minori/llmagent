# Plan: Restore args_hash to the call-state integration test fixtures

## Goal
- Supply `args_hash` to the two `_state_row()` fixture helpers in the cross-process call-state integration modules from the module-level `_ARGS_HASH` constants, so the 16 TypeError-failing tests pass again without any production-code change.

## Priority
High

## Scope
- **In-Scope**:
  - Add `args_hash=_ARGS_HASH` to the `ToolCallState` construction in `_state_row()` of the two target modules.
  - Targeted test run of both modules, then the full suite.
- **Out-of-Scope**:
  - The production contract: `scripts/agent/workflow/tool_call_state_ops.py` is not modified.
  - `xfail`, skip markers, or weakened assertions.
  - The environment-gate failure tracked by issue mcpdl007's sibling issue mdqops001; that failure has a separate cause.
- **Dependencies**: N/A: none. The source Issue is independent of mdqops001 (no fixture, helper, or assertion is shared); master's CI test job turns green only after both are resolved, and either order is safe.

## Background
The two cross-process integration modules passed when they were added under the archived mcpdl006 plan. Commit `0cd2e42e2` (archived plan mcpai004, decision D1) made `args_hash` a required positional field of the `ToolCallState` dataclass, and the two `_state_row()` helpers were not updated, so constructing a row now raises `TypeError`. The two modules share the helper shape but are independent files with no import relationship. Step 3a re-verification (20261201): the 16 failing test IDs listed in the Issue reproduce identically at HEAD. The two modules collect 22 tests (14 in the matrix module, 8 in the crash module): 16 failed, 6 passed — the same counts as the CI run, so the earlier "34 tests (16 failed, 18 passed)" figure is refuted. The 6 passing tests are the ones that never call `_state_row()`.

## Problem
16 tests fail with `TypeError: ToolCallState.__init__() missing 1 required positional argument: 'args_hash'`; each failure fires inside one of the two `_state_row()` helpers before the cross-process assertions can run, so the CI test job is red on every push.

## Reason for Change
The production contract changed and these test-side helpers were never brought in line with it; the cross-process coverage these modules provide cannot run at all while the fixture constructor is broken.

## Implementation Intent
Minimal test-side change only: each `_state_row()` supplies `args_hash` from the module-level `_ARGS_HASH` constant that the same module already uses for the child-side INSERT and already asserts against persisted rows (maintainer decision, 2026-11-30). No production module, no assertion, and no test-selection marker is touched.

## Requirements
- `REQ-001`: `_state_row()` in `tests/integration/test_call_state_matrix_across_processes.py` constructs `ToolCallState` with `args_hash=_ARGS_HASH` (`"matrix-args-hash"`).
- `REQ-002`: `_state_row()` in `tests/integration/test_call_state_crash_injection_across_processes.py` constructs `ToolCallState` with `args_hash=_ARGS_HASH` (`"crash-args-hash"`).
- `REQ-003`: The change is confined to the two fixture helpers: no production module is modified, no existing assertion is weakened, and no test is skipped or xfailed.

## Implementation Target Files
**Freeze status**: Frozen (Step 8 Implementation Target Files Validation passed 20261130: all 2 rows `Verified`, `tools/audit_plan_target_paths.py` 0 findings, `tools/check_plan_target_overlaps.py` no conflict)

This table is the canonical, frozen source of implementation scope for this Plan. Once `Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream `plan-to-implementation-procedure` document MUST reference file paths only from this table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/integration/test_call_state_matrix_across_processes.py` | Modify | Add `args_hash=_ARGS_HASH` to the `ToolCallState` construction in `_state_row()` | REQ-001 / AC-001, AC-002 | `_state_row()` (lines 179-190) constructs `ToolCallState` without `args_hash`; `_ARGS_HASH = "matrix-args-hash"` already exists at line 47 and the module asserts persisted-row equality at line 545 (checked in Step 2, line ranges re-verified 20261201) | `tests/integration/test_call_state_matrix_across_processes.py` (its own 14 tests, 9 failing) | Verified |
| `tests/integration/test_call_state_crash_injection_across_processes.py` | Modify | Add `args_hash=_ARGS_HASH` to the `ToolCallState` construction in `_state_row()` | REQ-002 / AC-001, AC-002 | `_state_row()` (lines 198-209) constructs `ToolCallState` without `args_hash`; `_ARGS_HASH = "crash-args-hash"` already exists at line 46 and is used by the child-side INSERT (checked in Step 2, line ranges re-verified 20261201) | `tests/integration/test_call_state_crash_injection_across_processes.py` (its own 8 tests, 7 failing) | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/workflow/tool_call_state_ops.py` | The `ToolCallState` dataclass contract the fixtures must satisfy: `args_hash` is a required positional field since commit `0cd2e42e2` (checked in Step 2) | REQ-001, REQ-002 |
| `scripts/agent/mcp_call_recovery.py` | Shows what `resolve_state()` actually consults: `row.tool` for the server lookup and `row.idempotency_key` for the request (`_read()`, lines 171-190); `args_hash` does not appear anywhere in the module, so the supplied fixture value carries no functional coupling and the change is shape-only (re-verified 20261201; the earlier "reads only `row.idempotency_key`" wording omitted `row.tool`) | REQ-003 |

## Acceptance Criteria
- AC-001 (REQ-001, REQ-002): `uv run pytest tests/integration/test_call_state_matrix_across_processes.py tests/integration/test_call_state_crash_injection_across_processes.py -q` exits 0 (22 tests at HEAD: 14 matrix + 8 crash, 16 currently failing and 6 passing).
- AC-002 (REQ-003): the diff touches only the two `Implementation Target Files` rows and no existing assertion is changed.
- AC-003 (REQ-003): the full-suite run shows no new failure attributable to this change; the only remaining failure is the environment gate tracked by mdqops001.

## Tests
- Targeted (REQ-001, REQ-002, AC-001): the two modules themselves are the test surface; the 16 currently failing tests become the coverage. No new test is added.
- Full suite (REQ-003, AC-003): `uv run pytest`; expected outcome is no new failure attributable to this change.

## Documentation Impact
N/A: no documentation change — a test-side fixture shape fix; no doc records the fixture helper shape.

## Assumptions
- The fixture value is expected to match the hash the same module persists in the child-side row (`matrix-args-hash` / `crash-args-hash`); the matrix module already asserts that equality, so sourcing from `_ARGS_HASH` keeps fixture and persisted row consistent.
- No production behavior depends on the fixture value: `resolve_state()` never reads `args_hash` (it consults `row.tool` and `row.idempotency_key`; confirmed in Step 2 and re-verified 20261201).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the plan-gap question applies: the archived mcpai004 plan made `args_hash` required but its target table does not cover these two modules, which were created under the archived mcpdl006 plan | No repository rule states whether a plan must update test helpers created by an earlier archived plan when it changes a shared dataclass contract | Governance observation for the cycle report only; by the next-touch convention (`rules/coding.md` Deprecation policy), this Plan is the next `plans/` touch of these files | False |

## Affected areas
See `skills/DESIGN.md` Change-impact table for the schema and the `deploy.sh Impact` values.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/integration/test_call_state_matrix_across_processes.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/integration/test_call_state_crash_injection_across_processes.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Fixture sourcing decision (maintainer confirmed 2026-11-30): the module-level `_ARGS_HASH` constants. Step 3a (20261201) checked the cited precedent `tests/agent/test_mcp_call_recovery.py` and found it is not a precedent for a fixture literal — that module never constructs `ToolCallState` (its `_row()` helper reads a row through the store, and its `args_hash` value comes from `_canonical_args_hash()` passed to `record_tool_call()`). The decision stands on its own evidence: both target modules already define `_ARGS_HASH` with the value their own child-side write path uses, so the fixture sources the same constant; the change is one added argument per helper.
- Step 2 resolved the Issue's `resolve_state` question against `scripts/agent/mcp_call_recovery.py`: the resolver consults only `row.idempotency_key`, so the fixture value is inert for resolution behavior; the minimal change stands.
- Consumer scan (Step 3): no module imports either test module; the import pattern found only within-file imports, so no other call site needs updating.
- Path A: direct verification of the two target files and their immediate dependencies only.

## Implementation steps
1. **Phase 1: matrix fixture fix**
   - [ ] Add `args_hash=_ARGS_HASH` to the `ToolCallState` construction in `_state_row()` (REQ-001; `tests/integration/test_call_state_matrix_across_processes.py`), then run the module.
2. **Phase 2: crash fixture fix**
   - [ ] Add `args_hash=_ARGS_HASH` to the `ToolCallState` construction in `_state_row()` (REQ-002; `tests/integration/test_call_state_crash_injection_across_processes.py`), then run the module.
3. **Phase 3: Verification**
   - [ ] Confirm the diff is confined to the two target rows (REQ-003); run the two modules together (AC-001) and the full suite (AC-003). No deploy step: no `scripts/` or `config/` change, and test files are not deployed.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/integration/test_call_state_matrix_across_processes.py` | Integration (cross-process) | `uv run pytest tests/integration/test_call_state_matrix_across_processes.py tests/integration/test_call_state_crash_injection_across_processes.py -q` | 22 passed, exit 0 (AC-001) |
| Both target files | Diff-scope check | `git status --short` and `git diff` | only the two target rows changed (AC-002) |
| Full suite | Integration | `uv run pytest` | no new failure attributable to this change (AC-003) |

Validation quality baseline: N/A: no Python target under `scripts/` or `tools/` (tests-only change); `rules/toolchain.md` section 7 diff-cover baseline not applicable to this Plan.

## Risks
- **Risk**: the fixture value drifts from the hash the same module persists in the child-side row, contradicting the module's own persisted-row equality assertion → **Mitigation**: source the value from the existing `_ARGS_HASH` constant already used by the child-side INSERT path.
- **Risk**: the full suite stays red because of the environment gate tracked by mdqops001, so this fix could be misread as incomplete → **Mitigation**: validate on the targeted modules first (AC-001); the two issues are independent per their own statements.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see `templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | matrix `_state_row()` gains `args_hash` (`tests/integration/test_call_state_matrix_across_processes.py`) | Completed | — | 20261201-152810 | REQ-001 |
| 2 | crash `_state_row()` gains `args_hash` (`tests/integration/test_call_state_crash_injection_across_processes.py`) | Completed | — | 20261201-152810 | REQ-002 |
| 3 | diff-scope check and targeted plus full-suite runs | Completed | — | — | REQ-003 diff-scope: 1 insertion per file, no assertion changed (AC-002); targeted run 22 passed (AC-001); full suite 17197 passed / 4 skipped, no new failure (AC-003); environment gate tests/test_production_isolation.py passes (21 passed), so the mdqops001 failure recorded in AC-003 is not present in this run |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261201-145130_01_tests_integration_test_call_state_matrix_across_processes.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261201-145130_02_tests_integration_test_call_state_crash_injection_across_processes.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261130-204215_mcpdl007_fix-call-state-tests.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261130-211220
- **Evidence revision**: ff249aafa8607597f5b600ce0404d0c52df2bac5
- **Related target files**: `tests/integration/test_call_state_matrix_across_processes.py`, `tests/integration/test_call_state_crash_injection_across_processes.py` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes; `_state_row()` lines 179-190 lacking `args_hash` (checked in Step 2, re-verified 20261201) | `tests/integration/test_call_state_matrix_across_processes.py` | 1 | AC-001, AC-002 | targeted pytest run (AC-001) | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes; `_state_row()` lines 198-209 lacking `args_hash` (checked in Step 2, re-verified 20261201) | `tests/integration/test_call_state_crash_injection_across_processes.py` | 2 | AC-001, AC-002 | targeted pytest run (AC-001) | Confirmed by repository evidence |
| REQ-003 | Issue Constraints (test-side only, no weakened assertions) | `tests/integration/test_call_state_matrix_across_processes.py` | 3 | AC-002, AC-003 | diff-scope check plus full suite (AC-003) | Confirmed by repository evidence |
| REQ-003 | Issue Constraints (test-side only, no weakened assertions) | `tests/integration/test_call_state_crash_injection_across_processes.py` | 3 | AC-002, AC-003 | diff-scope check plus full suite (AC-003) | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261201-145130 -->
