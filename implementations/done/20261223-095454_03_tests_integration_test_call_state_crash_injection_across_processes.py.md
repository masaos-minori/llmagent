## Goal
- Modify: delete the `reconcile()` assertion and its part of the comment. Reason: It calls the removed method.

## Scope
**Release unit**: remove reconcile request
- One file: `tests/integration/test_call_state_crash_injection_across_processes.py`.

## Assumptions
- Repository evidence (from the Plan): `assert _recovery(proc).reconcile(_state_row(key)) is None` (checked in Step 2).
- Owner decision (issue "Unresolved Questions"): options were (a) remove the method, (b) wire it with a new command and fix the response validation. (a) is adopted as the recommended option: the method is unreachable and cannot succeed, and (b) is a feature to request on its own. Adopted under the owner's written instruction "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。", not as an individually given approval.
- With no Agent trigger, server-side reconcilers run only for a caller outside this repository that holds the control token; this is today's behavior too.

## Design decisions
- `_read(row)` keeps the unknown-server, unconfigured and lookup-bound checks and calls `client.get_call_state()`.
- The deleted unit scenario on remote-update evidence reuse asserted only that the Agent ran no tool; the server-side integration cases keep the effect-count assertion.
- Consumer scan: `rg` over `scripts/`, `tests/` finds no other caller; no document cites the deleted test names.
- Plan `wfref003` mentions `mcp_call_recovery` but does not target these files.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tests/integration/test_call_state_crash_injection_across_processes.py`
### Procedure
- Delete the `reconcile()` assertion and its part of the comment.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- Keep the `request_reconcile()` calls and their assertions; remove `_recovery` / `_state_row` only if nothing else uses them.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/integration/test_call_state_crash_injection_across_processes.py` passes (module level; run after all documents of this Plan are applied).
- `uv run ruff check tests/` reports nothing.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-1` (REQ-001): `rg` finds no `reconcile(` call on `McpCallRecoveryService` in `scripts/` or `tests/`.
- `AC-2` (REQ-002): The integration cases that POST to the reconcile endpoint still pass.

## Out of Scope
- The server endpoint and reconcilers; `ControlClient`; the automatic state read; an operator trigger (a separate feature).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Implemented; integration module pytest 10 passed + ruff pass |
| 2 | Add or update tests per Validation plan | Completed | — | — | Implemented; integration module pytest 10 passed + ruff pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Implemented; integration module pytest 10 passed + ruff pass |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261223-003820_mcpcallref012_unwired-call-reconcile-path.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-020930_mcpcallref012_unwired-call-reconcile-path.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-095454
- **Related target files**: `tests/integration/test_call_state_crash_injection_across_processes.py`
