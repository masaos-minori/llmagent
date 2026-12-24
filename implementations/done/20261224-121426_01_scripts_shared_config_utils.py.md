## Goal
- Modify: widen int for float in both accessors.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/shared/config_utils.py`, with its companion tests.

## Assumptions
- `get_typed`, `get_non_negative_number` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/shared/config_utils.py`
### Procedure
- Modify: widen int for float in both accessors.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: An integer literal is accepted and returned as float for every float key in the EventBus and shared accessors.
- `REQ-002`: A bool is still rejected.
- Design (from the Plan): `get_typed(..., float, ...)` and `get_non_negative_number(..., float, ...)` accept a non-bool int and return `float(value)`. The EventBus type loop converts an int for a float key before `isinstance`. `db/config.py` reads `rag_db_path` and `session_db_path` with `get_typed(str)`, so a wrong type raises `ValueError`; absent keys still give an empty string.

### Companion test files
- `tests/shared/test_config_utils.py`
  - Procedure: Modify: add int-for-float cases.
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
- Accessor and loader tests cover int input for each float key.
- Existing bool-rejection tests pass.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-125951 | 20261224-125951 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-125951 | 20261224-125951 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-125951 | 20261224-125951 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261224-115029_cfgfloat001_unify-config-float-rules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-120218_cfgfloat001_unify-config-float-rules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-121426
- **Related target files**: `scripts/shared/config_utils.py`, `tests/shared/test_config_utils.py`
