## Goal
Assert the new Repository Context models: parsing, defaults, and the rejection cases that belong to the
model path (REQ-001, REQ-005).

## Scope
- Add one test class to `tests/agent/test_config_dataclasses.py`.
- No production code change in this row.
**Release unit**: N/A: not part of a release unit

## Assumptions
- The class follows the per-section pattern of `tests/agent/test_config_dataclasses.py:437`
  (`TestMemoryConfigValidation`), so the new class name is `TestRepositoryContextConfigValidation` (new).
- Minimal config dicts merge the shared overrides from `tests/agent/_config_test_defaults.py`, which the
  module docstring requires whenever `ProductionConfigValidator` is reached.
- The validator-level cases (duplicate path, absolute path, authority membership) are asserted in
  `tests/agent/services/test_typed_validators.py`, the companion test path of row 2; this document covers
  model parsing and defaults only.

## Design decisions
- Unknown-key rejection is asserted here only through the model path; the accepted-key set itself is
  asserted in row 29, where the derived key list lives.
- No test asserts a shipped value from `config/agent.toml`; the fixture supplies its own dict.

## Alternatives considered
- Extending `TestMemoryConfigValidation`. Rejected: the plan keeps the new models separate from the legacy
  Memory models until amem008 retires them.

## Implementation
### Target file
`tests/agent/test_config_dataclasses.py`

### Procedure
1. Add `TestRepositoryContextConfigValidation` (new) after `TestMemoryConfigValidation` at
   `tests/agent/test_config_dataclasses.py:437`.
2. Add the defaults case: every field equals the row 1 default, with `authority` default `observed`.
3. Add the model-path rejection cases that live in this file per the plan's Tests section: unknown key,
   and the limit fields rejected before any file is read.

### Method
- Use the file's existing `getattr(cfg, key) == value, key` assertion shape (the pattern at
  `tests/agent/test_config_dataclasses.py:88`).

### Details
- Keep the new class additive; no existing class changes.

## Compatibility considerations
- `tests/integration/test_standard_config_integration.py` is this row's second Related Tests file and is
  not a target row, so its case is added by row 6's test step.

## Security considerations
N/A: no secret value or repository path is used in the fixtures.

## Rollback considerations
Revert the commit; no persisted state is touched.

## Validation plan
- `uv run pytest tests/agent/test_config_dataclasses.py tests/agent/services/test_typed_validators.py tests/integration/test_standard_config_integration.py -v`
  (Validation plan row 1).
- Full sequence per `rules/toolchain.md`.

## Completion criteria
- The new class passes, asserts the approved defaults, and no existing class changes behavior.

## Out of Scope
- Validator behavior (row 2, tested by row 18), the accepted-key set (rows 28 and 29), loader behavior
  (row 21).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `TestRepositoryContextConfigValidation` (new) with the defaults and model-path cases | Pending | — | — | — |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 3 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | Pending | — | — | — |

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
- **Requirement ID**: `REQ-001`, `REQ-005`
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `tests/agent/test_config_dataclasses.py`
