## Goal
Modify the three helpers and their call sites.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- See the Plan Design section.

## Alternatives considered
N/A: small single-module change.

## Implementation
### Target file
`scripts/agent/memory/mapper.py`
### Procedure
Rename `_parse_tags` to _parse_entities, wrap `orjson.loads`, flatten `_parse_importance`, give `_opt_str_default` a `None` default and remove `_opt_str_or_none`.
### Method
Direct edit.
### Details
REQ-001, REQ-002: Wrong field name and leaked decode error.

### Companion test files
- `tests/agent/memory/test_mapper.py`
  - Procedure: add or update cases for REQ-001, REQ-002.
  - Validation: `uv run pytest tests/agent/memory/test_mapper.py -q`

## Compatibility considerations
N/A: small single-module change.

## Security considerations
N/A: no control is removed or weakened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory -q`

## Completion criteria
- REQ-001, REQ-002 holds and the validation passes.

## Out of Scope
- Other files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-214943 | 20261225-214943 | implemented and validated |
| 2 | Run the validation | Completed | 20261225-214943 | 20261225-214943 | implemented and validated |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261225-210328_memmap001_clarify-memory-mapper-errors.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-214845_memmap001_clarify-memory-mapper-errors.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-214852
- **Related target files**: `scripts/agent/memory/mapper.py`, `tests/agent/memory/test_mapper.py`
