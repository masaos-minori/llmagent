## Goal

Make the accepted top-level key set include the capacity keys, since it is derived from the typed configuration classes (REQ-003 accepted-key set).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/production_config_validator.py`.

## Assumptions
- The capacity thresholds live in `CapacityThresholds` (Plan row 3), so the accepted keys come from that dataclass rather than from a hand-written list.

## Design decisions
- Add the new dataclass to the class list that `valid_keys` is built from, keeping the derivation intact instead of appending literal keys.
- The section name itself is added as a valid key only if the validator reads the `capacity` table as a whole, the same way `diagnostics` is handled.

## Alternatives considered
- Adding the capacity key names as literals to `valid_keys` — rejected: it duplicates the owner map and drifts from the derivation the file documents.

## Implementation
### Target file
`scripts/agent/production_config_validator.py`
### Procedure
- Include `CapacityThresholds` (new) in the dataclass list that feeds `valid_keys`.
- Add the `capacity` section name if the section is read as a table.
### Method
- No new validation rule; the existing derivation covers field names, and unit-suffixed names come from the dataclass itself.
### Details
- `scripts/db/config.py` already contributes `DbConfig` fields to the accepted set, so only the new dataclass needs listing.

### Companion test files
- `tests/shared/test_config_loader.py`
  - Procedure: add the capacity keys to the accepted-key assertion and a case for an unknown capacity key.
  - Validation: `uv run pytest tests/shared/test_config_loader.py` reports the new cases passing.

## Compatibility considerations
- The change widens the accepted set only; unknown keys remain rejected.

## Security considerations
- No change to the boundary; the validator still rejects keys it does not derive from a typed class.

## Rollback considerations
- Revert the commit.

## Validation plan
- `uv run pytest tests/shared/test_config_loader.py` (the capacity keys pass, and an unknown capacity key is rejected)
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- Capacity keys are accepted by the production validator through the derivation, not a literal list (AC-2).

## Out of Scope
- The configuration files and the typed dataclass itself.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Lightweight row: one list change |
| 2 | Add or update tests per Validation plan (companion `tests/shared/test_config_loader.py`) | Pending | — | — | — |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |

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
- **Requirement ID**: `REQ-003` (accepted-key set derived from the typed configuration)
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `scripts/agent/production_config_validator.py`, `tests/shared/test_config_loader.py`
