## Goal
- Modify the Caller cell of the reconcile row and add one sentence on the missing Agent trigger; adjust "evidence paths for the Agent" so it covers the state read. Reason: It names the Agent as caller.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/22_mcp/mcp_02_01_endpoints-and-transport.md`.

## Assumptions
- Repository evidence (from the Plan): Row `/v1/call_state/{key}/reconcile` with caller "the Agent" (checked in Step 3).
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
`docs/22_mcp/mcp_02_01_endpoints-and-transport.md`
### Procedure
- Edit the Caller cell of the `/v1/call_state/{key}/reconcile` row and add one sentence.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- Caller: a holder of the control Bearer token. Sentence: the Agent has no built-in trigger for reconcile; it only reads call state.
- Adjust "evidence paths for the Agent" so it refers to the state read.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-3` (REQ-003): `mcp_02_01` no longer says the Agent calls the reconcile path.

## Out of Scope
- The server endpoint and reconcilers; `ControlClient`; the automatic state read; an operator trigger (a separate feature).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Implemented; doc edit per REQ-003 |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | — | — | Implemented; doc edit per REQ-003 |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261223-003820_mcpcallref012_unwired-call-reconcile-path.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-020930_mcpcallref012_unwired-call-reconcile-path.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-095454
- **Related target files**: `docs/22_mcp/mcp_02_01_endpoints-and-transport.md`
