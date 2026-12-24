## Goal
- Extract a validation-error result builder and a store-row finalization helper from `dispatch_tool` in `scripts/mcp_servers/dispatch.py`, so the ValueError-to-DispatchResult conversion exists in one place and the three exception-path store finalizations call one helper — with every DispatchResult field, store call argument, `_store_op` label, and exception propagation identical, and no pipeline redesign.

## Priority
Low

## Scope
- **In-Scope**:
  - Add a validation-error result builder (indicative `_validation_error_result(e, mode, dedup_state)`; exact naming settled in the implementation procedure) and migrate the two ValueError branches (verified preview branch at lines 638-645, applied branch at lines 690-705) onto it.
  - Add a store-row finalization helper owning the `store is not None and owner is not None` guard and the `_store_op` call, and migrate the three exception paths (verified at lines 683-687, 694-698, 711-715) onto it.
  - Add one test pinning the `pending -> interrupted` transition on the CancelledError re-raise path — the Issue's Testing Expectations conditional triggers because no existing test pins it (verified in `Background`; resolves UQ1).
- **Out-of-Scope**:
  - Pipeline redesign or mode unification: the preview and applied paths stay separate (their dedup/store differences are essential per the Issue).
  - The success-path finalization at line 534 (`record_completed` with snapshot/result arguments) — a different shape, not one of the three exception paths.
  - The dedup gate (`scripts/mcp_servers/dedup_gate.py`), the store implementation, and lease/heartbeat semantics.
  - The audit emission skeleton (owned by the mcpsrv001 plan of this batch; verified: that plan does not target `scripts/mcp_servers/dispatch.py`).
  - `docs/` changes (the Issue records none).
- **Dependencies**: N/A: none — no open Issue or in-flight Frozen Plan targets `scripts/mcp_servers/dispatch.py` (verified against the batch's plans: mcpsrv001 targets the audit skeleton and server wrappers, mcpsrv002-005 target other files).

## Background
- Source: the complexity-analysis report `memo-improve.md` (working note, HEAD `d33c7f0b6`, 2026-12-24), finding F-7 (`Confirmed by repository evidence`, `checked in Step 2`).
- AST scan: `dispatch_tool` spans lines 543-748 = 206 lines (`Confirmed by repository evidence`, `checked in Step 2`).
- The ValueError-to-DispatchResult conversion appears twice with identical `output=f"Validation error: {e}"`, `is_error=True`, `error_type="validation_error"`: the preview branch (lines 638-645, `execution_mode="preview"`, no `dedup_state`) and the applied branch (lines 690-705, plus `dedup_state=dedup_state` and `execution_mode="applied"`, after finalizing the store row); both log `logger.warning("Tool '%s' validation error: %s", name, e)` before the conversion (source read of lines 636-705) (`Confirmed by repository evidence`, `checked in Step 2`).
- The store finalization repeats in three exception paths, each guarded by `if store is not None and owner is not None:` and shaped `_store_op(store, lambda: store.<method>(key, <code>, owner), <label>)`: `mark_interrupted` on `asyncio.CancelledError` (lines 682-687, label `mark-interrupted`, then `raise`), `record_failed` with `"validation_error"` on `ValueError` (lines 693-698, label `record-failed`), and `record_failed` with `_failed_row_code(exc)` on `Exception` (lines 710-715, label `record-failed`, then `raise`) (`Confirmed by repository evidence`, `checked in Step 2`).
- `_store_op` is defined at line 291 and also serves the success path at line 534 (`record_completed` with snapshot/result/outcome arguments) — a different call shape that stays out of the finalization helper (`Confirmed by repository evidence`, `checked in Step 2`).
- UQ1 resolution: no test pins the CancelledError re-raise path — `grep -rn "CancelledError" tests/mcp_servers/` returns nothing, and `tests/mcp_servers/test_mcp_dispatch.py` mentions the cancel path only in a seeding-helper docstring (lines 945-964: it seeds an interrupted row through the public store API, not through the dispatcher's `except` path); the interrupted-row tests (lines 967-1012, the T-4 (a)/(b) pair) exercise the recovery/refusal semantics, not the transition itself (`Confirmed by repository evidence`, `checked in Step 2`; spans re-verified at HEAD `3ed3f89d0`).
- UQ2 resolution (helper shape, corrected at HEAD `3ed3f89d0`): the finalization helper takes the store method as a callable receiving the guard-narrowed `store` and `owner` (two typed parameters) plus the label — no enum is introduced, and the guard moves inside the helper; readability favors this over a string/enum method dispatch because the lambdas already differ in method and arguments. The original zero-argument-callable sketch does not type-check once the guard moves inside: a call-site lambda would reference `store: DedupStore | None` / `owner: str | None` without narrowing (mypy `union-attr` + `arg-type`, verified with a probe under the repo mypy config at HEAD `3ed3f89d0`); with the two-parameter shape each call-site lambda keeps its store call and label, gaining typed parameters instead of captured variables, and the helper's inner zero-argument lambda for `_store_op` type-checks because mypy preserves the guard's narrowing for the never-reassigned parameters (`Derived from confirmed evidence`, `checked in Step 2`; the implementation procedure re-runs the probe shapes through the real mypy gate).
- Test baselines: `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q` = `223 passed, 1 warning in 2.43s` at HEAD `d33c7f0b6`; the full `tests/mcp_servers/` suite baseline recorded this batch = `5042 passed, 4 skipped` (`Confirmed by repository evidence`, `checked in Step 2`).
- `scripts/mcp_servers/dispatch.py` is 748 lines / 29685 B, under the 32768 B module-size gate; the two helpers add roughly 25 net lines, staying under the gate (`Confirmed by repository evidence`, `checked in Step 2`).

## Problem
Two copies of the validation-error result construction must stay in sync (output text, `error_type`, mode fields), and three copies of the store-row finalization shape surround each `except` path. A change to the error-result contract or the finalization logging touches five sites in one 206-line function.

## Reason for Change
Low priority / opportunistic: no behavior defect today (`N/A: no observed defect`). The dedup/dispatch semantics are security-relevant and stable; the report explicitly recommends against a large redesign here, so this is minimal deduplication when the file is next touched.

## Implementation Intent
- Add a builder that constructs the `DispatchResult` for a handler `ValueError`, parameterized by execution mode and dedup state, so the preview and applied branches call one builder.
- Add a store-row finalization helper that owns the `store is not None and owner is not None` guard and the `_store_op` call, used by the three exception paths (shape per UQ2 resolution: callable plus label).
- Keep the pipeline structure, the dedup acquisition order, the lease handling, and the docstring's mode explanation unchanged.
- Do not merge the preview and applied paths into one code path — their dedup/store differences are essential, not accidental.
- Keep the `logger.warning` lines at their current positions (the builders do not absorb logging); the per-branch comments explaining the store transitions stay with their branches.

## Requirements
- `REQ-001`: Add the validation-error result builder and the store-row finalization helper in `scripts/mcp_servers/dispatch.py`; migrate the two ValueError branches and the three store-finalization exception paths onto them.
- `REQ-002`: Behavior preservation: DispatchResult fields, store row transitions (`pending -> failed`, `pending -> interrupted`), `_store_op` labels, store call arguments, the docstring's mode explanation, dedup acquisition and lease semantics, and exception propagation (non-ValueError re-raised unchanged) MUST NOT change; existing tests pass unmodified; one additive test pins the CancelledError transition (the Issue's Testing Expectations conditional, triggered per `Background`).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/dispatch.py` | Modify: add the validation-error result builder and the store-row finalization helper; migrate the two ValueError branches (lines 638-645, 690-705) and the three exception-path finalizations (lines 683-687, 694-698, 711-715) onto them; keep the pipeline structure and the success-path `_store_op` at line 534 untouched | The validation-error construction is duplicated in two branches and the finalization shape in three exception paths (verified shapes recorded in `Background`) | `REQ-001`, `REQ-002`, `AC-1`, `AC-2` | AST: `dispatch_tool` 543-748 = 206 lines; `_store_op` def at 291; module 748 lines / 29685 B (`checked in Step 2`) | `tests/mcp_servers/test_mcp_dispatch.py`; `tests/mcp_servers/test_mcp_dispatch_concurrency.py` | Verified |
| `tests/mcp_servers/test_mcp_dispatch.py` | Modify: add one test pinning the `pending -> interrupted` transition on the CancelledError re-raise path (drive `dispatch_tool` with a handler that raises `asyncio.CancelledError`, assert the store row status and the propagation); existing tests are not edited | The Issue's Testing Expectations conditional triggers: no existing test pins the transition itself (verified coverage gap in `Background`) | `REQ-002`, `AC-3` | `grep -rn "CancelledError" tests/mcp_servers/` empty at plan time; the seeding/assertion pattern at `test_mcp_dispatch.py:945-964` (over the `durable` fixture at `:678-708`) shows the store-API seeding and row-status assertion shape; re-verified at HEAD `3ed3f89d0`: the module has no `import asyncio` (all `asyncio` text hits are pytest markers), so the new test adds it at module level (`checked in Step 2`) | `tests/mcp_servers/test_mcp_dispatch.py` (the new test itself); lock suite `tests/mcp_servers/` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/mcp_servers/test_mcp_dispatch.py` | The behavior lock for the pipeline: 223 tests pin the DispatchResult fields, dedup states, and error paths; its `durable` fixture (lines 678-708: a tmp-path `DedupStore` wired into the dispatch module) is the pattern the new CancelledError test follows, including the row-status assertion shape at `:984-985` | `scripts/mcp_servers/dispatch.py`, `REQ-002` |
| `tests/mcp_servers/test_mcp_dispatch_concurrency.py` | Exercises the concurrent dedup acquisition around `dispatch_tool`; proves the acquisition/lease semantics the refactor must not disturb | `scripts/mcp_servers/dispatch.py`, `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the ValueError-to-DispatchResult construction exists in one place (the builder) and the three store-finalization exception paths call one helper — verifiable by reading the migrated `dispatch_tool`.
- `AC-2` (`REQ-002`): `dispatch_tool`'s docstring mode explanation still matches the implementation 1:1 (verified by reading the migrated body against the docstring; the docstring is not edited).
- `AC-3` (`REQ-002`): `uv run pytest tests/mcp_servers/ -q` passes — existing tests unmodified plus the one added test — baseline `5042 passed, 4 skipped`, and `uv run python tools/run_validation_gates.py` passes.

## Tests
- Behavior lock (`REQ-002`): `uv run pytest tests/mcp_servers/test_mcp_dispatch.py tests/mcp_servers/test_mcp_dispatch_concurrency.py -q` passes with existing tests unmodified — targeted baseline at plan time: `223 passed, 1 warning in 2.43s` for `test_mcp_dispatch.py` at HEAD `d33c7f0b6`; full-suite baseline `5042 passed, 4 skipped` (recorded this batch).
- Added test (`REQ-002`): one test in `tests/mcp_servers/test_mcp_dispatch.py` pinning the CancelledError path — a handler raising `asyncio.CancelledError` drives `dispatch_tool` after acquisition; the store row transitions `pending -> interrupted` and the `CancelledError` propagates (the transition itself is unpinned today, `Background`).
- Type and lint (`REQ-002`): `uv run mypy scripts/mcp_servers/dispatch.py` (baseline: `Success: no issues found in 1 source file`) and `uv run ruff check scripts/mcp_servers/dispatch.py` (baseline: `All checks passed!`) pass.
- Full gates (`REQ-002`): `uv run python tools/run_validation_gates.py` passes (Issue Testing Expectations).

## Documentation Impact
N/A: internal refactor; the Issue records no `docs/` change. The docstring's mode explanation stays in the code as the contract.

## Assumptions
- Helper shape (resolves the Issue's UQ2, corrected): the finalization helper takes the store method as a callable receiving the guard-narrowed `store` and `owner` plus the label, keeping each call site's store call and label identical (typed parameters replace the captured variables — the zero-argument variant does not type-check once the guard leaves the call site, `Background`) and avoiding an enum indirection for three fixed call shapes; the guard `store is not None and owner is not None` moves inside the helper. Exact naming follows the Issue's indicative names, settled in the implementation procedure.
- The validation-error builder does not absorb the `logger.warning` calls: both branches keep their log line at its current position (identical text), because the Issue's helper signature is result-building only and the log placement is observable behavior.
- AC-3's "passes without modification" is read as the existing tests passing unmodified, while the Issue's Testing Expectations explicitly directs adding a test when the `pending -> interrupted` path is unpinned — both readings are satisfied by one additive test.
- Overlap judgment: no Frozen Plan targets `scripts/mcp_servers/dispatch.py` or `tests/mcp_servers/test_mcp_dispatch.py` (verified against the batch plans), so no overlap finding is expected at the post-freeze check.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/dispatch.py` | Modify | Medium — `dispatch_tool` is the call boundary for every MCP tool, but the change is line movement only; the DispatchResult contract, dedup states, and error paths are locked by the 223-test dispatch module and the full `tests/mcp_servers/` suite | N/A: Path A skipped the historical analysis | N/A: Path A skipped the historical analysis | not applicable (rsynced) |
| `tests/mcp_servers/test_mcp_dispatch.py` | Modify (additive test only) | Low — the new test joins an existing module; no existing test is edited | N/A: Path A skipped the historical analysis | N/A: Path A skipped the historical analysis | not applicable (rsynced) |

## Design
1. **Validation-error result builder**: `_validation_error_result(e, mode, dedup_state)` (naming indicative) builds `DispatchResult(output=f"Validation error: {e}", is_error=True, error_type="validation_error", execution_mode=mode, dedup_state=dedup_state)`; the preview call site passes `mode="preview"` and omits `dedup_state` (matching today's field set exactly — the preview result carries no `dedup_state` today, so the builder's parameter defaults to `""` (`DispatchResult.dedup_state`'s own default, `scripts/mcp_servers/dedup_gate.py:73`) and stays unset at the preview call, keeping the preview result field-identical to today); the applied call site passes `mode="applied"` and the acquired `dedup_state`. The `logger.warning` lines stay at the call sites.
2. **Store-row finalization helper**: `_finalize_store_row(store, owner, op, label)` (naming indicative; `op: Callable[[DedupStore, str], Any]` receives the guard-narrowed `store` and `owner` — `key` is captured by the call-site lambda and needs no parameter) owns the `store is not None and owner is not None` guard and calls `_store_op(store, lambda: op(store, owner), label)`; the three exception paths pass lambdas keeping their store call and label (`mark-interrupted`, `record-failed` ×2) with typed parameters instead of captured variables. The success-path `_store_op` at line 534 and the `_store_op` definition at line 291 are untouched.
3. **No pipeline change**: the preview branch, the acquisition order, the lease handling, the `except` ordering (CancelledError, then ValueError, then Exception), the `raise` statements, and the per-branch comments stay exactly where they are; the docstring is not edited (AC-2 verifies the 1:1 match after migration).
4. **Predictable fallout check** (recorded per `skills/issue-to-plan/workflow-edge.md` Step 3): module size — 29685 B plus roughly 25 net lines, still under the 32768 B gate (verified headroom; the implementation procedure re-checks), no split row; skill size — not affected; pinned counts — no test pins this module's shape (the deleted duplication is function-internal); tool inventory — not affected; generated blocks — not affected.

## Implementation steps
1. **Phase 1: Extract the two helpers**
   - [ ] Add the validation-error result builder per `Design` decision 1 and migrate the two ValueError branches; keep the log lines and comments at the call sites (`REQ-001`; `scripts/mcp_servers/dispatch.py`)
   - [ ] Add the store-row finalization helper per `Design` decision 2 and migrate the three exception paths; run the dispatch tests after each extraction (Issue AI Implementation Instruction); stop and report if a path's behavior cannot be preserved (`REQ-001`, `REQ-002`; `scripts/mcp_servers/dispatch.py`)
2. **Phase 2: Added test, validation, and gates**
   - [ ] Add the CancelledError transition test to `tests/mcp_servers/test_mcp_dispatch.py` per the durable-fixture pattern (`REQ-002`; `tests/mcp_servers/test_mcp_dispatch.py`)
   - [ ] Run `uv run pytest tests/mcp_servers/ -q`, `uv run python tools/run_validation_gates.py`, mypy, ruff, and the diff-cover sequence; verify AC-1 by reading the migrated function, AC-2 by comparing the docstring against the body (`REQ-002`; all rows)

### Release units
N/A: no release unit — Phase 1 lands the complete extraction, Phase 2 lands the added test plus validation; both are one logical change.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/mcp_servers/dispatch.py` (behavior lock) | Unit | `uv run pytest tests/mcp_servers/test_mcp_dispatch.py tests/mcp_servers/test_mcp_dispatch_concurrency.py -q` | existing tests pass unmodified plus the one added test | `223 passed, 1 warning in 2.43s` for `test_mcp_dispatch.py` (run at plan time, HEAD `d33c7f0b6`) |
| Full `tests/mcp_servers/` suite (AC-3) | Unit | `uv run pytest tests/mcp_servers/ -q` | all pass; existing tests unmodified plus the one added test | `5042 passed, 4 skipped` (HEAD `d33c7f0b6`, recorded this batch) |
| Changed `scripts/` lines (the dispatch row) | Coverage | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"` then `uv run coverage xml -q` then `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | ≥90% of changed `scripts/` lines covered; total `scripts/` coverage not below the CI floor (95%) | at plan time: no `scripts/` change in the working tree; the recorded diff-cover run reports `No lines with coverage information in this diff`; full-suite coverage total 97% |
| Type and lint gates | Static check | `uv run mypy scripts/mcp_servers/dispatch.py` and `uv run ruff check scripts/mcp_servers/dispatch.py tests/mcp_servers/test_mcp_dispatch.py` | pass | `Success: no issues found in 1 source file` and `All checks passed!` (run at plan time) |
| Full gate suite (AC-3) | Validation | `uv run python tools/run_validation_gates.py` | pass | Not run on host as a standalone step at plan time: the full-suite coverage run above is its superset evidence (only the 2 known baseline failures in `tools/known_test_failures_baseline.txt` scope); hand off to the implementation phase |

## Risks
- **Risk**: the result builder unifies the preview and applied field sets and accidentally adds `dedup_state` to the preview result (a contract-visible field change) → **Mitigation**: `Design` decision 1 makes the parameter default to `""` (the field's own default) and stay unset in the preview call, matching today's field set; the DispatchResult field assertions in the 223-test lock suite catch any drift; AC-3 requires the suite to pass.
- **Risk**: the finalization helper changes a store call argument, a label, or the guard semantics (e.g. finalizing when `owner is None`) → **Mitigation**: the lambdas keep their store call and label, with typed parameters replacing the captured variables (`Design` decision 2); the guard text moves inside the helper unchanged; the interrupted/failed row assertions in the lock suite pin the transitions.
- **Risk**: the new CancelledError test proves flaky (asyncio cancellation timing) → **Mitigation**: the test drives the handler directly through `asyncio.run`/`pytest.raises(asyncio.CancelledError)` with no wall-clock races, following the deterministic patterns already in the module; the fixture seeds the store synchronously.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two helpers; migrate the two ValueError branches and the three exception-path finalizations; run the dispatch tests after each extraction | In Progress | — | — |  |
| 2 | Add the CancelledError transition test; run the full validation gates, mypy, ruff, and diff-cover; verify AC-1/AC-2/AC-3 | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-011209_01_scripts_mcp_servers_dispatch.py.md | 1 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-142011_mcpsrv006_dispatch-tool-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-155911
- **Evidence revision**: 3ed3f89d0aee41b82a7b53eb352a4586a6543635
- **Related target files**: `scripts/mcp_servers/dispatch.py`, `tests/mcp_servers/test_mcp_dispatch.py` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes: add the two helpers (validation-error result builder, store-row finalizer) and migrate the two ValueError branches and three finalization paths onto them | `scripts/mcp_servers/dispatch.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_mcp_dispatch.py`, `tests/mcp_servers/test_mcp_dispatch_concurrency.py` | Explicit in issue |
| REQ-002 | Issue Constraints: behavior-preserving — DispatchResult fields, store transitions, _store_op labels, exception propagation, dedup/lease semantics unchanged; Testing Expectations: add a pending->interrupted test if unpinned | `scripts/mcp_servers/dispatch.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_mcp_dispatch.py`, `tests/mcp_servers/test_mcp_dispatch_concurrency.py` | Explicit in issue |
| REQ-002 | Issue Constraints: behavior-preserving — DispatchResult fields, store transitions, _store_op labels, exception propagation, dedup/lease semantics unchanged; Testing Expectations: add a pending->interrupted test if unpinned | `tests/mcp_servers/test_mcp_dispatch.py` | 2 | AC-3 | `tests/mcp_servers/test_mcp_dispatch.py`, `tests/mcp_servers/test_mcp_dispatch.py`, `tests/mcp_servers/` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-011209 -->
