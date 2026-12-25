## Goal
Modify `run` and the `_stream_llm` docstring.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/agent/llm_turn_runner.py`.

## Assumptions
- None beyond the Plan.

## Design decisions
- Catch at the one call site in `run()`; reuse `_handle_llm_error`; fix the `_stream_llm` docstring.

## Alternatives considered
N/A: decided in the Plan's Design section.

## Implementation
### Target file
`scripts/agent/llm_turn_runner.py`
### Procedure
Wrap the fallback call in the existing handler.
### Method
Direct edit.
### Details
REQ-001: A transport error on the fallback call produces a failed TurnResult with its error kind, partial text is saved, and no exception escapes to the workflow engine.

### Companion test files
- `tests/agent/test_llm_turn_runner.py`
  - Procedure: Add the failing-fallback case.
  - Validation: `uv run pytest tests/agent/test_llm_turn_runner.py -q`

## Compatibility considerations
N/A: no signature, schema or setting changes.

## Security considerations
N/A: error handling only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_llm_turn_runner.py tests/agent/test_orchestrator.py -q`

## Completion criteria
- The requirements hold and the validation passes.

## Out of Scope
- Workflow retry policy and guard thresholds.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261226-001835 | 20261226-001835 | Implemented and validated |
| 2 | Run the validation | Completed | 20261226-001835 | 20261226-001835 | Implemented and validated |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261225-235851_guardllm001_handle-transport-errors-of.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-001820_guardllm001_handle-transport-errors-of.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-001827
- **Related target files**: `scripts/agent/llm_turn_runner.py`, `tests/agent/test_llm_turn_runner.py`
