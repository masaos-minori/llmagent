## Goal
- Read the message ids after a marker (REQ-005).

## Scope
**Release unit**: progress-marker
- The target file and its listed companions.

## Assumptions
- memlife001 Phase 1 (source order, resolution match) is in place; its ADR-gated Phase 2 does not touch this file's change.

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/session_message_repo.py`
### Procedure
Add `fetch_message_ids_after` (new).
### Method
Same filter and order as `fetch_messages_after`.
### Details
Returns a list of ids.

### Companion test files
- `tests/agent/test_session_message_repo.py`
  - Procedure: add the id read test.
  - Validation: `uv run pytest tests/agent/test_session_message_repo.py`

## Compatibility considerations
N/A: no schema change

## Security considerations
N/A: redaction still runs before sentence selection

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_session_message_repo.py`

## Completion criteria
- Ids match the fetched rows.

## Out of Scope
- The event taxonomy, rewriting stored rows, an LLM summary.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-174110 | 20261226-174110 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261226-174110 | 20261226-174110 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-174110 | 20261226-174110 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261226-174110 | 20261226-174110 |  |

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
- **Requirement ID**: REQ-005
- **Source issue**: issues/20261226-152533_memextract001_memory-stored-content.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-160237_memextract001_memory-stored-content.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-173020
- **Related target files**: `scripts/agent/session_message_repo.py`, `tests/agent/test_session_message_repo.py`
