## Goal
- Modify: delete `_REMOVED_KEYS`, `_refuse_removed_keys`, and its call.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/audit_store/writer_config.py`, with its companion tests.

## Assumptions
- `_refuse_removed_keys` in `load_writer_config` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/audit_store/writer_config.py`
### Procedure
- Modify: delete `_REMOVED_KEYS`, `_refuse_removed_keys`, and its call.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The shim is removed and both old keys still raise `WriterConfigError`.

### Companion test files
- `tests/audit_store/test_writer_config.py`
  - Procedure: Modify: change the removed-key case to assert the unknown-key refusal.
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
- Loading a file with either `*_percent` key raises the unknown-key error that names the key and not its value.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-021721 | 20261224-021721 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-021721 | 20261224-021721 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-021721 | 20261224-021721 |  |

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
- **Source issue**: issues/done/20261223-235645_audit003_remove-removed-key-shim.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-003041_audit003_remove-removed-key-shim.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004312
- **Related target files**: `scripts/audit_store/writer_config.py`, `tests/audit_store/test_writer_config.py`
