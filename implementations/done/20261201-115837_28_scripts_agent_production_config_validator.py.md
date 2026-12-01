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
  - Verified (Step 3a, 2026-12-01): `AgentConfig.repository_context` (`scripts/agent/config_dataclasses.py:420`)
    already contributes the section name to the set, so only the five inner keys were missing. No nested-table
    key is needed: the file keeps the flat top-level convention (row 6), unlike the `diagnostics` case the
    module adds explicitly at `scripts/agent/production_config_validator.py:187`.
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
   - Correction (Step 3a, 2026-12-01): the block is the function-local import at
     `scripts/agent/production_config_validator.py:157-167`, and it is isort-sorted, so the entry goes in the
     alphabetical position after `ObservabilityConfig`, not appended at the end. The appended position belongs to
     the class list in step 2.
2. Add the class to the explicit class list at `scripts/agent/production_config_validator.py:170-180`, in
   the list's existing order (the new section is appended after `MessageRoleConfig`).
   - Correction (Step 3a, 2026-12-01): the list ends at line 180, so the new entry lands at 181.
3. Leave `_check_unknown_production_keys` (`scripts/agent/production_config_validator.py:368`) unchanged.

### Method
- One line in the import block and one entry in the list; the derived set changes through introspection
  only, so no assertion or constant is added here.

### Details
- Module size stays under the 24576 B gate (16435 B now).

## Compatibility considerations
- Additive: the accepted set only grows, so existing key assertions keep passing.
- `tests/agent/test_config_builders.py:482` asserts the same rejection through `build_agent_config` and
  must keep passing.
  - Correction (Step 3a, 2026-12-01): the rejection case is
    `test_removed_keys_rejected_by_build_agent_config` at `tests/agent/test_config_builders.py:482`; the
    citation `tests/agent/test_config_builders.py:410` is the approval-config builder case
    (`test_every_field_override_is_independently_reflected`). The rejection
    cases name keys outside the accepted set, so registering a new class cannot break them.
    - Correction (batch end, 2026-12-01): the bullet now cites the rejection case first, because a bare prose
      "line 410" is resolved against this row's Target file, which is 393 lines, and reported as
      `line_out_of_bounds` by `tools/detect_stale_references.py`.
  - Evidence (2026-12-01): this row is what turns the known-red condition green for these files. Before the
    change the targeted run was 2 failed / 167 passed, both from this row's cause:
    `test_integration_real_config_agent_toml` (the row 6 block rejected as unknown keys) and
    `TestCandidateBuildEntry.test_renderer_roundtrip_rebuilds_the_same_config`
    (`tests/agent/test_config_builders.py:1023`). After the change the targeted run is 171 passed.
    Row 19's payload case at `tests/agent/test_config_builders.py:488` builds `AgentConfig` directly so it does
    not depend on this row, which is why it stayed green during the baseline run.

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
  - Correction (Step 3a, 2026-12-01): the completion criteria have two halves, so the cycle added two cases in
    the same class — `test_repository_context_keys_are_accepted` for the five keys and
    `test_mistyped_repository_context_key_is_rejected` for a key outside the model fields
    (`repository_context_max_bytes`), which pins that the accepted set is the derived field set rather than the
    section name. Both follow the class's existing style: a literal config mapping and the
    `"Unknown config keys" in err` assertion, no fixtures and no patching.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Register `RepositoryContextConfig` in the import block and the explicit class list | Completed | 2026-12-01T16:55:44+09:00 | 2026-12-01T16:55:44+09:00 | implemented as two lines. Import block is isort-sorted so the entry sits after ObservabilityConfig; the class list entry is appended after MessageRoleConfig. |
| 2 | Add or update tests per Validation plan (companion row 29) | Completed | 2026-12-01T16:55:44+09:00 | 2026-12-01T16:55:44+09:00 | two cases added to TestProductionConfigValidatorUnknownTopLevelKeys — accepted five keys and a mistyped key still rejected. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-180642 | 20261201-180642 | fast gates pass on both files (ruff check/format, mypy, module size 16501 B, docstrings, test taxonomy, mock patch targets, comment length, workitem structure). The full sequence stays open until the batch-end run; the stale-manifest gate still needs the one regeneration for resolve_repo_root. Batch end 2026-12-01: full suite 17233 passed / 4 skipped / 0 failed; diff-cover 93% over 147 changed lines (fail-under 90); fast gates pass on the changed files; pre-commit clean; reference-table manifests and generated docs regenerated. |
| 4 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | N/A | 2026-12-01T16:55:48+09:00 | — | N/A: no docs/ row in this Plan (amem009 owns it). The gate results are recorded under step 3. |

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
