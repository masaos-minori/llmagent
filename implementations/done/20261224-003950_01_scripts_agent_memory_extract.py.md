## Goal
- Modify: remove the `tool_call_id` parameter from `extract_memories`, `_try_extract_from_message`, and `_make_event`.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/memory/extract.py`, with its companion tests.

## Assumptions
- services.py calls extract_memories without it (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/memory/extract.py`
### Procedure
- Modify: remove the `tool_call_id` parameter from `extract_memories`, `_try_extract_from_message`, and `_make_event`.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `extract_memories` and its private helpers take no `tool_call_id`.

### Companion test files
- `tests/agent/memory/test_memory_extract.py`
  - Procedure: Modify: delete `test_passes_tool_call_provenance`.
  - Validation: the file's tests pass, or the file is gone when deleted.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- The `extract_memories` signature has no `tool_call_id` and extraction tests pass.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-015124 | 20261224-015124 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-015124 | 20261224-015124 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-015124 | 20261224-015124 |  |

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
- **Source issue**: issues/done/20261223-235111_memory006_remove-unused-memory-options.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-002357_memory006_remove-unused-memory-options.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003950
- **Related target files**: `scripts/agent/memory/extract.py`, `tests/agent/memory/test_memory_extract.py`
