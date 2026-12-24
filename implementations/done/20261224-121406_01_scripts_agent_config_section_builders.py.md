## Goal
- Modify: raise on a wrong type.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/config_section_builders.py`, with its companion tests.

## Assumptions
- `_build_diagnostics_config` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/config_section_builders.py`
### Procedure
- Modify: raise on a wrong type.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: A non-list value or a non-string element raises `ValueError` that names the key and not the value.
- `REQ-002`: An absent key still yields an empty set, so the built-in redaction list applies.
- Design (from the Plan): `_build_diagnostics_config` raises `ValueError` naming `diagnostics.sensitive_fields` and the received type, never the value. The characterization test that pins the lenient fallback is replaced.

### Companion test files
- `tests/agent/test_config_builders.py`
  - Procedure: Modify: replace the lenient characterization case and add the rejection cases.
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
- Parametrized tests cover string, table, integer, and a mixed list.
- The absent-key test passes unchanged.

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
- **Source issue**: issues/20261224-115028_cfgsens001_reject-wrong-sensitive-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-120212_cfgsens001_reject-wrong-sensitive-fields.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-121406
- **Related target files**: `scripts/agent/config_section_builders.py`, `tests/agent/test_config_builders.py`
