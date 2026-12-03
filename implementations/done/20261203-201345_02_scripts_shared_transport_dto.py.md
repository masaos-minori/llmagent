## Goal

Add the optional `write_outcome` (new) field to `ToolCallResult` so the outcome reaches the Agent intact through the shared transport DTO, per `REQ-002` (shared transport DTO carries the outcome).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Same empty-default contract as document 01: an absent outcome means no classified outcome (AC-4).

## Design decisions

- Type the field with `WriteOutcome`; the `shared.transport_dto -> shared.write_outcome` edge is same-package and contract-legal (Plan Design).

## Alternatives considered

- Keep the DTO as plain text and re-derive the outcome downstream: rejected — the Plan's authoritative-vs-display rule requires the structured field as the single source.

## Compatibility considerations

- New keyword parameters with defaults on `from_transport` keep every existing caller working (AC-4).

## Security considerations

- N/A: DTO field addition only.

## Rollback considerations

- N/A: revert the commit.

## Implementation
### Target file
`scripts/shared/transport_dto.py`

### Procedure
Add a `write_outcome` (new) field to `ToolCallResult`, typed with `WriteOutcome`, default `""`, and accept it in `from_transport`.

### Method
Match the existing trailing optional fields (`execution_mode`, `side_effect_applied`, `dedup_state` at lines 74-80); extend `from_transport` (line 83, keyword defaults) with `write_outcome: WriteOutcome = ""` (new).

### Details
- Verified: no outcome field in the DTO before the dispatch-stage fields (`dispatch_stage`, line 69).
- The parser in document 03 passes the parsed value here; no parsing in this module.

### Companion test files
- `tests/shared/test_transport_dto.py` (row 16)
  - Procedure: assert the field exists, defaults to no classified outcome, and round-trips a value through `from_transport`.
  - Validation: `uv run pytest tests/shared/test_transport_dto.py`

## Validation plan

- Field default and round-trip via the companion test above; full sequence per `rules/toolchain.md`.

## Completion criteria

- `ToolCallResult` carries `write_outcome` with an empty default; the companion test passes; existing callers of `from_transport` are unchanged.

## Out of Scope

- No parsing here; the closed-vocabulary validation happens in `scripts/shared/http_transport.py` (document 03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-212019 | 20261203-212019 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261203-221022 | 20261203-221022 | Companion test (row 16) |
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
- **Requirement ID**: `REQ-002` (shared transport DTO carries the outcome)
- **Source issue**: `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-160520_filemcp003_applied-audit-failed-outcome.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-201345
- **Related target files**: `scripts/shared/transport_dto.py`, `tests/shared/test_transport_dto.py`
