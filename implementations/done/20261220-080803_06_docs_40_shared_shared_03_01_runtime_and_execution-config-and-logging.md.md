## Goal

Add `ConfigIsolationError` to the config-error class listing sentence (REQ-003, the new class must
appear in the shared config-error listing).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` is modified by this
  document.

## Assumptions

- Base class `RuntimeError` per the row-1 procedure's recorded design decision; the listing
  sentence must not call it a `ValueError` subclass (the current sentence groups only the three
  parse/read classes under `ValueError`).

## Design decisions

- Extend the existing sentence at line 31 with a clause for `ConfigIsolationError` (process state
  refusal, raised by `MCPServer.run_http()`), keeping the existing `ValueError` grouping accurate.

## Alternatives considered

N/A: documentation-only, one-clause addition.

## Implementation
### Target file
`docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`

### Procedure
1. In the class-listing sentence (line 31), add `ConfigIsolationError` with its base class
  (`RuntimeError`) and its raiser (`MCPServer.run_http()` falsy branch).

### Method
One-clause sentence addition; the rest of the section unchanged.

### Details

- Terminology: use "config isolation" consistently with the section's Process Separation Policy
  wording.

## Compatibility considerations

N/A: no `scripts/` path reference changes.

## Security considerations

N/A.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Docs checker: `uv run python tools/run_validation_gates.py` (documentation quality and path
  reference checks; the class name is checked against `scripts/shared/config_errors.py`).

## Completion criteria

- The listing includes the new class with the correct base class and raiser; the checker passes
  after row 1 lands.

## Out of Scope

- Rows 1-5.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the class clause to the listing sentence as described | Completed | — | — | Clause added after the ValueError grouping; ConfigIsolationError described as RuntimeError, not grouped under ValueError. |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | — | — | Run after row 1 lands Targeted pair: 39 passed; gates pass; import contract 10 kept/0 broken. End-of-batch run: filtered full suite 20205 passed/1 skipped; diff-cover 100% (20 lines, 0 missing). |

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
- **Requirement ID**: `REQ-003` (class listing includes the new class)
- **Source issue**: issues/20261219-215125_mcpstartrev001_config-error-semantics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-002308_mcpstartrev001_config-error-semantics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-080803
- **Related target files**: `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`
