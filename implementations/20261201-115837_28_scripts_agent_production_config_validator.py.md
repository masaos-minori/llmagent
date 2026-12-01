## Goal
Register the new Repository Context model in the accepted production key set so the section's keys are not
rejected as unknown top-level keys by `build_agent_config()` (REQ-001; amendment row, 2026-12-01).

## Scope
- Add `RepositoryContextConfig` (row 1) to the import block and to the explicit sub-config class list in
  `_get_valid_production_keys()` (`scripts/agent/production_config_validator.py:146`, the list at
  `scripts/agent/production_config_validator.py:170-179`).
- No change to the validation rules themselves; unknown-key rejection stays as the existing behavior.
**Release unit**: N/A: not part of a release unit

## Assumptions
- The accepted key set is derived by dataclass field introspection, so registering the class is enough; no
  key is listed by name anywhere in this module.
- `build_agent_config()` always runs `_run_production_validation`
  (`scripts/agent/config_builders.py:146`), so `config/agent.toml` (row 6) cannot gain the keys without
  this row.
- The accepted set is cached in `_VALID_PRODUCTION_KEYS`; no cache-invalidation change is needed because
  the cache is built once from the class list.

## Design decisions
- The class is added to the existing explicit list rather than discovered dynamically: the module's design
  is an enumerated list, and a dynamic scan would change which classes contribute keys.
- Row 2 keeps only the per-field rules it owns (authority membership, duplicate paths, absolute paths);
  the accepted-key set is this row's responsibility, per the plan's corrected row 2 reason.

## Alternatives considered
- Registering the keys as build-time direct keys. Rejected: the module already derives keys from the
  sub-config dataclasses, and adding a second source of accepted keys would split the contract.

## Implementation
### Target file
`scripts/agent/production_config_validator.py`

### Procedure
1. Add `RepositoryContextConfig` to the dataclass import block used by `_get_valid_production_keys()` at
   `scripts/agent/production_config_validator.py:146`.
2. Add the class to the explicit class list at `scripts/agent/production_config_validator.py:170-179`, in
   the list's existing order (the new section is appended after `MessageRoleConfig`).
3. Leave `_check_unknown_production_keys` (`scripts/agent/production_config_validator.py:368`) unchanged.

### Method
- One line in the import block and one entry in the list; the derived set changes through introspection
  only, so no assertion or constant is added here.

### Details
- Module size stays under the 24576 B gate (16435 B now).

## Compatibility considerations
- Additive: the accepted set only grows, so existing key assertions keep passing.
- `tests/agent/test_config_builders.py:410` asserts the same rejection through `build_agent_config` and
  must keep passing.

## Security considerations
N/A: no secret value or repository path is involved.

## Rollback considerations
Revert the commit; no persisted state is touched.

## Validation plan
- `uv run pytest tests/agent/test_production_config_validator.py tests/agent/test_config_builders.py -v`
  (row 28's Related Tests; Validation plan row 7 full suite).
- Full sequence per `rules/toolchain.md`.

## Completion criteria
- The five Repository Context keys are accepted as production keys, and a key outside the model fields is
  still rejected as unknown.

## Out of Scope
- Per-field validation rules (row 2, tested by `tests/agent/services/test_typed_validators.py`), the model
  fields (row 1), registry classification (row 3).
- Any `docs/*.md` change (amem009).

### Companion test files
- `tests/agent/test_production_config_validator.py`
  - Procedure: add the accepted-key case for the five Repository Context keys to
    `TestProductionConfigValidatorUnknownTopLevelKeys` (`tests/agent/test_production_config_validator.py:198`).
  - Validation: `uv run pytest tests/agent/test_production_config_validator.py -v` (Validation plan row 7).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Register `RepositoryContextConfig` in the import block and the explicit class list | Pending | — | — | — |
| 2 | Add or update tests per Validation plan (companion row 29) | Pending | — | — | — |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | Pending | — | — | — |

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
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `scripts/agent/production_config_validator.py`, `tests/agent/test_production_config_validator.py`
