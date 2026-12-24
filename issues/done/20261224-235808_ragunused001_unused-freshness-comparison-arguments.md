# the file freshness helper takes arguments it ignores

## Priority
Low

## Summary
Remove the two ignored `last_modified` arguments of `DocumentManager._is_file_unchanged`.

## Background
Second, deeper pass of the non-agent code review requested by the repository owner.

## Problem
`_is_file_unchanged` compares only the ETag, but takes `existing_last_modified` and `new_last_modified` (`ruff check --select ARG004`), which suggests a date check that does not happen.

## Reason for Change
The finding was confirmed against the current source in this pass.

## Implementation Intent
Change only the responsibility named here, with a test for each behaviour that changes.

## Target Files or Areas
- `scripts/rag/ingestion/document_manager.py`
- `tests/rag/ingestion/test_ingestion_freshness.py`

## Required Changes
- Narrow the signature to the two ETag values and update the one caller and the tests.

## Constraints
Keep public signatures, messages and behaviour not named in Required Changes.

## Acceptance Criteria
- The helper takes only values it reads; freshness results are unchanged.

## Testing Expectations
Existing ingestion tests; ruff, mypy, pytest.

## Documentation Impact
None.

## Out of Scope
The freshness decision.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep the change minimal. Do not edit `scripts/agent/`; another session is changing it.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-235808
- **Related target files**: `scripts/rag/ingestion/document_manager.py`, `tests/rag/ingestion/test_ingestion_freshness.py`
