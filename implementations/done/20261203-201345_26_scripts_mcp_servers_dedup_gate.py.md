## Goal

Add the optional `write_outcome` (new) field to the `DispatchResult` frozen dataclass so the structured outcome can travel through the dispatch layer, per `REQ-004` (populate from completion-audit failures); added by amendment 2026-12-03 (user-approved scope change).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- `DispatchResult` is a frozen dataclass (verified at line 33); adding a field with an empty-string default keeps every existing construction valid (AC-4).
- Carrier decision (user-confirmed 2026-12-03): the dispatch handler contract is extended to a text-plus-outcome pair normalized by `dispatch_tool` (document 28); this document provides only the carrier field on `DispatchResult`.

## Design decisions

- Type the field with `WriteOutcome` from `scripts/shared/write_outcome.py`, default `""`, matching the existing optional-field convention on `CallToolResponse` (document 01).
- No behavior change in this module: the dataclass carries the value; `dispatch_tool` attaches it (document 28).

## Alternatives considered

- Parse the outcome from handler display text inside `dispatch_tool`: rejected per REQ-005 (no text-parsing control flow).
- Keep `DispatchResult` unchanged and build `CallToolResponse` directly on the success path: rejected — the success path exits through `_to_call_tool_response` (`scripts/mcp_servers/dispatch.py:265`), which is the fixed-field mapping the amendment added as document 28.

## Compatibility considerations

- Existing `DispatchResult` constructions without the outcome keep working with the empty default (AC-4).

## Security considerations

- N/A: dataclass field addition only.

## Rollback considerations

- N/A: revert the commit.

## Implementation
### Target file
`scripts/mcp_servers/dedup_gate.py`

### Procedure

- Add the `write_outcome` (new) field to `DispatchResult` (line 33), typed with `WriteOutcome`, default `""`.

### Method

- Add it as a defaulted dataclass field after the existing fields so keyword construction continues to work; add the import from `shared.write_outcome` (contract-legal direction).

### Details

- No other change in this module; the value is set by `dispatch_tool` (document 28) from the handler pair formed in document 06.

## Validation plan

- Field presence and empty default on the frozen dataclass: `uv run pytest tests/mcp_servers/test_mcp_dispatch.py` (standalone test row, document 27; AC-4).
- Full sequence per `rules/toolchain.md`.

## Completion criteria

- `DispatchResult` exposes the typed field with an empty default; existing dispatch tests pass; document 27's assertions pass.

## Out of Scope

- The normalization and response mapping in `scripts/mcp_servers/dispatch.py` (document 28).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-212019 | 20261203-212019 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261203-221022 | 20261203-221022 | Pins live in document 27 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-221022 | 20261203-221022 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: `REQ-004` (populate from completion-audit failures)
- **Source issue**: `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-160520_filemcp003_applied-audit-failed-outcome.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-201345
- **Related target files**: `scripts/mcp_servers/dedup_gate.py`, `tests/mcp_servers/test_mcp_dispatch.py`
