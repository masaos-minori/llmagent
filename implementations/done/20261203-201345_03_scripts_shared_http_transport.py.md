## Goal

Parse the `write_outcome` key from the response body, validate it against the closed vocabulary, and set it on `ToolCallResult`, per `REQ-003` (parse and retain in HTTP transport).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The response key is `write_outcome` (document 01); an absent key means no classified outcome (AC-4).

## Design decisions

- Validate the value against `WRITE_OUTCOME_VALUES` before accepting it, matching `scripts/audit_store/events.py:199` validation style (Plan Design).
- The parsed value is passed through to the DTO field added in document 02; no control flow derives from display text.

## Alternatives considered

- Accept any string without validation: rejected — the Plan requires the closed vocabulary enforced at the parser boundary.

## Compatibility considerations

- Responses without the key keep current behavior (empty default, AC-4).

## Security considerations

- N/A: value validation only; no new input source.

## Rollback considerations

- N/A: revert the commit.

## Implementation
### Target file
`scripts/shared/http_transport.py`

### Procedure
In the response-body parsing block, read the `write_outcome` key, validate it against `WRITE_OUTCOME_VALUES`, and pass it to `ToolCallResult.from_transport`.

### Method
Extend the fixed field list at lines 129-140 (which already parses `side_effect_applied` and `dedup_state`) with the outcome; unknown values are rejected per the Validation plan (parse/validation-failure path).

### Details

- The parser currently drops everything not in its fixed field list (Plan evidence); this row adds the outcome to that list.

### Companion test files
- `tests/shared/test_http_transport.py` (row 17)
  - Procedure: assert parsing, closed-vocabulary validation (unknown value rejected), and the absent-key default.
  - Validation: `uv run pytest tests/shared/test_http_transport.py`

## Validation plan

- Parse, validation failure, absent key via the companion test above; full sequence per `rules/toolchain.md`.

## Completion criteria

- A classified outcome survives parse-to-DTO; an invalid value is rejected; an absent key yields the empty default (AC-1, AC-4).

## Out of Scope

- No retry or audit behavior here; those are documents 11, 12, 09.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-212019 | 20261203-212019 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261203-221022 | 20261203-221022 | Companion test (row 17) |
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
- **Requirement ID**: `REQ-003` (parse and retain in HTTP transport)
- **Source issue**: `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-160520_filemcp003_applied-audit-failed-outcome.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-201345
- **Related target files**: `scripts/shared/http_transport.py`, `tests/shared/test_http_transport.py`
