# Extract the validation-error result and store-finalization helpers from dispatch_tool

## Priority
Low

## Summary
`scripts/mcp_servers/dispatch.py`'s `dispatch_tool` is a 206-line linear pipeline (preview, dedup acquisition, handler execution, finalize) whose essential complexity should stay, but which duplicates the ValueError-to-DispatchResult conversion in two places and repeats the `_store_op(store, lambda: store.record_*(key, code, owner), ...)` finalization shape in three exception paths. Extract two small helpers — a validation-error result builder and a store-row finalizer — without redesigning the pipeline.

## Background
- Source: the complexity-analysis report `memo-improve.md` (working note, HEAD `d33c7f0b6`, 2026-12-24), finding F-7.
- AST scan of `scripts/mcp_servers/dispatch.py`: `dispatch_tool` spans lines 543-748, 206 lines (`Explicit in code`).
- The ValueError-to-DispatchResult conversion appears twice: the preview branch (`scripts/mcp_servers/dispatch.py:638-645`, returns `DispatchResult(output=f"Validation error: {e}", is_error=True, error_type="validation_error", execution_mode="preview")`) and the applied path (`scripts/mcp_servers/dispatch.py:689-705`, the same fields plus `dedup_state` and `execution_mode="applied"`, after finalizing the store row) (`Explicit in code`).
- The store finalization repeats in three exception paths inside `dispatch_tool`: `mark_interrupted` (`scripts/mcp_servers/dispatch.py:683-685`), `record_failed` with `"validation_error"` (lines 694-696), and `record_failed` with `_failed_row_code(exc)` (lines 711-713) — all shaped `_store_op(store, lambda: store.<method>(key, code, owner), label)` (`Explicit in code`).
- The pipeline's mode semantics (preview vs applied, dedup states, lease handling) are documented 1:1 against the implementation in the function docstring; the report judged the body otherwise readable and recommended helper extraction only, not redesign (`Explicit in code` for the duplication; the readability judgment is the report's, `Strongly implied by code`).

## Problem
Two copies of the validation-error result construction must stay in sync (output text, `error_type`, mode fields), and three copies of the store-row finalization shape surround each `except` path. A change to the error-result contract or the finalization logging touches five sites in one function.

## Reason for Change
Low priority / opportunistic: no behavior defect today (`N/A: no observed defect`). The dedup/dispatch semantics are security-relevant and stable; the report explicitly recommends against a large redesign here, so this is a minimal deduplication when the file is next touched.

## Implementation Intent
- Add `_validation_error_result(e, mode, dedup_state)` (name indicative) that builds the `DispatchResult` for a handler `ValueError`, parameterized by execution mode and dedup state, so the preview and applied branches call one builder.
- Add a store-row finalization helper (e.g. `_finalize_store_row(store, key, owner, code, method, label)`) that owns the `store is not None and owner is not None` guard and the `_store_op` call, used by the three exception paths.
- Keep the pipeline structure, the dedup acquisition order, the lease handling, and the docstring's mode explanation unchanged.
- Do not merge the preview and applied paths into one code path — their dedup/store differences are essential, not accidental.

## Target Files or Areas
- `scripts/mcp_servers/dispatch.py`
- `tests/mcp_servers/` dispatch/dedup tests (behavior lock; locate via `grep -rln dispatch_tool tests/`)

## Required Changes
- Add the two helpers and migrate the two ValueError branches and the three store-finalization paths onto them.
- Keep every DispatchResult field and every store call argument identical.

## Constraints
- Behavior-preserving: DispatchResult fields, store row transitions (`pending -> failed`, `pending -> interrupted`), `_store_op` labels, and exception propagation (non-ValueError re-raised unchanged) MUST NOT change.
- The dedup acquisition and lease semantics MUST NOT change (they are governed by the dedup design decisions referenced in the module docstring).
- No pipeline redesign; helpers only.

## Acceptance Criteria
- The ValueError-to-DispatchResult construction exists in one place; the three store-finalization paths call one helper.
- `dispatch_tool`'s docstring mode explanation still matches the implementation 1:1.
- `uv run pytest tests/mcp_servers/ -q` passes without modification; `uv run python tools/run_validation_gates.py` passes.

## Testing Expectations
- Existing dispatch/dedup tests pass without modification (behavior lock).
- If no existing test pins the `pending -> interrupted` transition on the re-raise path, add one (coverage check: `Needs confirmation`).
- `uv run mypy scripts/mcp_servers/dispatch.py`, ruff, and `uv run python tools/run_validation_gates.py` pass.

## Documentation Impact
- None required: internal refactor. The docstring contract stays in the code.

## Out of Scope
- Pipeline redesign or mode unification.
- The dedup gate (`scripts/mcp_servers/dedup_gate.py`) and the store implementation.
- The audit emission skeleton (tracked by the mcpsrv001 issue of this batch).

## Dependencies
N/A: none — sibling check on 2026-12-24 found no open issue or in-flight plan touching `scripts/mcp_servers/dispatch.py`'s pipeline.

## Unresolved Questions
- Whether the `pending -> interrupted` re-raise path is pinned by an existing test, or needs a new one (`Needs confirmation`).
- Helper naming and whether the finalization helper takes the store method as a parameter or a small enum (`Needs confirmation` — pick by readability).

## AI Implementation Instruction
- Minimal deduplication only: two helpers, no pipeline redesign, no mode unification.
- Keep every DispatchResult field, store argument, `_store_op` label, and exception propagation identical.
- Do not touch `scripts/mcp_servers/dedup_gate.py` or the store implementation.
- Run the dispatch/dedup tests after each helper extraction; stop and report if a path's behavior cannot be preserved.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-142011
- **Related target files**: `scripts/mcp_servers/dispatch.py`; dispatch/dedup tests under `tests/mcp_servers/`