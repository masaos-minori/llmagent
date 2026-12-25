## Goal
The generated title is written only to an untitled session (REQ-002).

## Scope
**Release unit**: conditional-title

## Assumptions
- A False result means a stale target or an existing title.

## Design decisions
- One log message covers both refusal causes.

## Alternatives considered
N/A: decided in the Plan's Design section.

## Implementation
### Target file
`scripts/agent/services/session_title.py`
### Procedure
1. Write through the conditional method.
2. Word the refusal log for both causes.
### Method
`_save` calls the generated-title method with the target.
### Details
Docstrings that name `set_title` are updated.

### Companion test files
- `tests/agent/services/test_session_title.py`
  - Procedure: assert and fault-inject the generated-title method.
  - Validation: `uv run pytest tests/agent/services/test_session_title.py -q`

## Compatibility considerations
N/A: `set_title` and every existing signature are unchanged; no schema change.

## Security considerations
N/A: no new input; titles are bound as SQL parameters and never logged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/services/test_session_title.py -q`.

## Completion criteria
- Updated tests pass.

## Out of Scope
Command layer.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-114910 | 20261225-114910 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-114910 | 20261225-114910 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-114910 | 20261225-114910 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-114910 | 20261225-114910 |  |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261224-211807_sess002_session-title-overwrite.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-091909_sess002_session-title-overwrite.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-114124
- **Related target files**: `scripts/agent/services/session_title.py`, `tests/agent/services/test_session_title.py`
