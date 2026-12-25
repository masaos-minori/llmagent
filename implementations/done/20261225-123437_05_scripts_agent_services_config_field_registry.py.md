## Goal
Modify the registry: add the startup-only entry.

## Scope
**Release unit**: scoping

## Assumptions
- The source Plan is Frozen; its Assumptions apply.

## Design decisions
- Follow the Design section of the source Plan.

## Alternatives considered
N/A: decided in the source Plan.

## Implementation
### Target file
`scripts/agent/services/config_field_registry.py`
### Procedure
1. Modify the registry: add the startup-only entry.
### Method
The registry lists every field.
### Details
- `REQ-004`: rows with an empty repository MUST stay recallable in every repository while `memory_recall_unscoped` is true (the default) and MUST be excluded when it is false. No stored row is changed or deleted.

### Companion test files
- `tests/agent/services/test_config_reload.py`
  - Procedure: Modify the memory field and startup-only sets.
  - Validation: `uv run pytest tests/agent/services/test_config_reload.py -q`
- `tests/agent/services/test_config_reload_parity.py`
  - Procedure: Modify the field table.
  - Validation: `uv run pytest tests/agent/services/test_config_reload_parity.py -q`

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/services/test_config_reload.py tests/agent/services/test_config_reload_parity.py -q`.

## Completion criteria
- `REQ-004` / `AC-4` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-130458 | 20261225-130458 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-130458 | 20261225-130458 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-130458 | 20261225-130458 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-130458 | 20261225-130458 |  |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261224-211820_ltm008_memory-repository-scoping.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-100148_ltm008_memory-repository-scoping.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123437
- **Related target files**: `scripts/agent/services/config_field_registry.py`, `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py`
