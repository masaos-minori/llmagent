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
   `tests/agent/test_config_dataclasses.py:441` (437 before this cycle's import block grew).
   - Correction (Step 3a, 2026-12-01): the class is the only addition and sits at
     `tests/agent/test_config_dataclasses.py:525`, immediately before the "Registry validators" section.
2. Add the defaults case: every field equals the row 1 default, with `authority` default `observed`.
   - Correction (Step 3a, 2026-12-01): the entry defaults are asserted as a second case because
     `RepositoryContextSourceConfig` requires `path` positionally, so the model cannot be reached by defaults
     alone.
3. Add the model-path rejection cases that live in this file per the plan's Tests section: unknown key,
   and the limit fields rejected before any file is read.
   - Correction (Step 3a, 2026-12-01): the unknown-key case is the dataclass constructor rejecting an
     undeclared keyword, the same shape as the removed-field cases at `tests/agent/test_config_dataclasses.py:236`;
     the derived accepted-key set stays row 29's. The limit cases call row 2's validators directly on a
     constructed model, which is this file's existing validator-call shape, and they assert that a 0 limit
     passes as "not configured" so an unconfigured section is not rejected before a file is read.

### Method
- Use the file's existing assertion shape. Correction (Step 3a, 2026-12-01): the pattern cited at
  `tests/agent/test_config_dataclasses.py:88` is a rejection case (`pytest.raises(ValueError, match=re.escape(...))`),
  not a `getattr(cfg, key) == value` shape; the defaults assertions in this file are direct attribute reads
  (`assert cfg.memory_fts_limit == 50`), so the new class follows that shape. `getattr(cfg, ...)` appears once
  in the file, at `tests/agent/test_config_dataclasses.py:221`.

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
| 1 | Add `TestRepositoryContextConfigValidation` (new) with the defaults and model-path cases | Completed | 20261201-162129 | 20261201-162129 | class added at tests/agent/test_config_dataclasses.py:525 with 7 cases (defaults, entry defaults, unknown keyword, two limit rejections, 0 passes, type rule before range) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-180642 | 20261201-180642 | fast gates pass except the stale-manifest gate; targeted run 101 passed in this file and 66 in test_typed_validators.py, integration 6 red for the accepted-key set that row 28 registers; full sequence at batch end Batch-end re-run 101 passed in this module, 0 failed. Batch end 2026-12-01: full suite 17233 passed / 4 skipped / 0 failed; diff-cover 93% over 147 changed lines (fail-under 90); fast gates pass on the changed files; pre-commit clean; reference-table manifests and generated docs regenerated. |
| 3 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | N/A | — | — | N/A: no docs/ row in this Plan (amem009 owns it) |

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
