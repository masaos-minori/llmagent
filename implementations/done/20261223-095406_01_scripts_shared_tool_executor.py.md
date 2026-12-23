## Goal
- Modify: delete the `get_error_counters()` override. Reason: It only forwards.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/shared/tool_executor.py`.

## Assumptions
- Repository evidence (from the Plan): Body is `return super().get_error_counters()` (checked in Step 2). Verified 20261223 against the current source: the forwarding body existed in the file as written; this procedure removes it, so the Plan's line number referred to the pre-edit file (locate by symbol name).
- No code outside this repository assigns a non-`HttpTransport` object to `_transports`.
- Owner decision (issue "Unresolved Questions"): options were (a) keep `invoke()` and the inherited `get_error_counters()`, (b) remove them. (a) is adopted as the recommended option, because both are documented surfaces (ADR-007, `mcp_03_01`, `mcp_06_06`). Adopted under the owner's written instruction "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。", not as an individually given approval.

## Design decisions
- Both edits are deletions; the inherited method returns the same structure.
- Consumer scan: `rg` finds no production caller or test patch of the override.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/shared/tool_executor.py`
### Procedure
- Delete the `get_error_counters()` override.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- The method stays available through `ToolTransportInvoker`. Do not touch `invoke()`.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/shared/test_tool_executor_routing.py` passes (module level; run after all documents of this Plan are applied).
- `uv run ruff check scripts/ tests/` and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` report nothing.
- `PYTHONPATH=scripts uv run lint-imports` reports 0 broken contracts.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-1` (REQ-001): `ToolExecutor` defines no method that only forwards to `super()`, and `ToolExecutor.get_error_counters` still resolves.

## Out of Scope
- `invoke()` and the inherited `get_error_counters()`; counters, health recording, retry and gate order.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Implemented; targeted pytest+ruff+mypy+lint-imports pass; stale-ref fixed (line number dropped from pre-edit citation) |
| 2 | Add or update tests per Validation plan | Completed | — | — | Implemented; targeted pytest+ruff+mypy+lint-imports pass; stale-ref fixed (line number dropped from pre-edit citation) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Implemented; targeted pytest+ruff+mypy+lint-imports pass; stale-ref fixed (line number dropped from pre-edit citation) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261223-003819_mcpcallref011_unused-invoker-surface.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-020846_mcpcallref011_unused-invoker-surface.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-095406
- **Related target files**: `scripts/shared/tool_executor.py`
