## Goal

Make the accepted top-level key set include the capacity keys, since it is derived from the typed configuration classes (REQ-003 accepted-key set).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/production_config_validator.py`.

## Assumptions
- The capacity thresholds live in `CapacityThresholds` (Plan row 3), so the accepted keys come from that dataclass rather than from a hand-written list.

## Design decisions
- Add the new dataclass to the class list that `valid_keys` is built from, keeping the derivation intact instead of appending literal keys.
- Correction during execution: the second branch does not apply. The capacity keys are flat top-level keys in
  each owning file, not rows of a `[capacity]` table, so no section name is added to `valid_keys`. A flat key is
  what lets a `/reload` payload name a single threshold, which is how row 5's parity rows are applied.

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
- Execution note: `CapacityThresholds` is defined in `scripts/db/config.py`, not in `agent.config_dataclasses`, so it
  joins the accepted set through the existing DB-layer import rather than the Agent sub-dataclass loop. Its fields
  are added without a prefix, the same way `DbConfig` fields are.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-03 | 2026-12-03 | CapacityThresholds added to the derivation list; no section-name key because the capacity keys are flat. |
| 2 | Add or update tests per Validation plan (companion `tests/shared/test_config_loader.py`) | Completed | 2026-12-03 | 2026-12-03 | added the accepted-capacity-keys case and the unknown-capacity-key case to the companion test file. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-03 | 2026-12-03 | ruff, mypy and validation gates pass; 53 tests pass in tests/shared/test_config_loader.py. |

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
