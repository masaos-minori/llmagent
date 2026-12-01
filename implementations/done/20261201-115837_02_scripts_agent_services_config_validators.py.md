## Goal
Add the per-key validators for the Repository Context section, including the authority restriction to the approved set (REQ-001: unsafe configuration is rejected before any file is read).

## Scope
- One validator per approved key, plus the authority, duplicate-path, and relative-path rules.
- The approved authority set is defined once here as a module-level constant (owner decision of 2026-12-01, `UNK-01` / Step 3a G2); `scripts/agent/constants.py` is not touched.
- No change to any existing validator.
**Release unit**: N/A: not part of a release unit

## Assumptions
- The approved set is `{canonical, observed}` with per-source default `observed`; a value outside it is rejected at validation time.
- Unknown-key rejection is the existing `scripts/agent/production_config_validator.py` pass (reference file, not modified); this row only adds the rules for the new keys.
- An empty `repository_context_sources` list is valid while the section is disabled, so this validator is written with `allow_empty=True`; row 3 pins the same rule in the registry entry (`tests/agent/services/test_config_reload_parity.py` asserts the pairing).
  - Correction (Step 3a, 2026-12-01): the parity test's empty-list loop selects entries by `field_type` name (`str_list`/`int_list`), so an entry with `field_type=None` is not reached by that assertion; the pairing is pinned by the table-coverage test instead. The validator itself still implements the same rule.
- The source entries reach this validator in two shapes: the startup path passes the built `RepositoryContextSourceConfig` entry, while `config_section_reload.py:98-105` applies `dataclasses.replace` with the raw config mapping, so the reload candidate hands the validator mapping entries. The validator reads entry fields through one helper that accepts both shapes, otherwise AC-1 parity breaks for the structured list.
  - Correction (Step 3a, 2026-12-01, owner decision): the validator does not check that the value is a list. That is the registry entry's `RULE_LIST` (new in `shared.config_field_types`), applied on both paths before the validator runs, so the container rule has one implementation. The validator keeps only the rules that are its own: entry shape, path, authority, duplicates, and the enabled/disabled empty-list rule.

## Design decisions
- Literal-set membership check, following `validate_tool_policy_mode` (`scripts/agent/services/config_validators.py:199`), rather than a new enum type — the convention this module already uses for approved value sets.
- The constant lives in the validator that enforces it, so no other module needs to import the set.

## Alternatives considered
- Defining the set in `scripts/agent/constants.py`. Rejected by the owner decision of 2026-12-01: that module holds only the default tables and is not a target row.

## Implementation
### Target file
`scripts/agent/services/config_validators.py`

### Procedure
1. Add `REPOSITORY_CONTEXT_AUTHORITIES: frozenset[str]` (new) at module level, containing `canonical` and `observed`.
2. Add `validate_repository_context_enabled` (new), `validate_repository_context_max_files` (new), `validate_repository_context_max_total_chars` (new), and `validate_repository_context_reload_behavior` (new), each built on the existing primitives (`strict_bool`, `strict_int`, `strict_str`) and, for the two limits, `_require_at_least` (`scripts/agent/services/config_validators.py:55`).
   - Correction (Step 3a, 2026-12-01): the two limit validators use `_require_non_negative` (`:50`) instead. Row 1 gives both limits the default 0 and `_assemble_agent_config` runs every registered validator against the built section, so `>= 1` rejects a section nobody has configured and startup fails on the shipped default configuration. 0 is read as "not configured", the same way `validate_llm_context_char_limit` reads a 0 limit.
3. Add `validate_repository_context_sources` (new): accept an empty list only when the section is disabled (the `allow_empty=True` rule row 3 pins), reject a duplicate path, an absolute path, an entry whose authority is outside `REPOSITORY_CONTEXT_AUTHORITIES` (new), and an entry with no `path`.
4. Do not add any `scripts/agent/constants.py` import or a new file.

### Method
- Place the new validators after the Memory group so the module's section ordering matches `AgentConfig`.
- Each error message names the key and the offending entry position, never the value, as the existing rules do; raise `ValueError`, which `validate_section_fields` converts to `ConfigReloadValidationError`.
  - Correction (Step 3a, 2026-12-01): "the offending entry path" cannot be the configured path text, because REQ-011 forbids echoing a value that can carry a path or a token, and this module's own docstring states that rule. The position is the entry index (`repository_context_sources.entry[0].path`), which names the entry without echoing it.

### Details
- The limit validators are the only place limits are checked, so REQ-001's "before any file is read" holds: the loader (row 9) reads only a section that has passed this module.
- `repository_context_reload_behavior` accepts only `atomic_candidate` (new), the single documented behavior (`docs/23_agent/agent_11_01_memory-overview-and-modes.md:45`).
  - Correction (Step 3a, 2026-12-01): that line documents the behavior (load at startup, atomic candidate snapshot, whole-reload rejection), not the literal value; the value name `atomic_candidate` is this Plan's naming decision, so the check is against the approved literal, not against a documented string.
- `import dataclasses` is added for the entry-shape check, since the entry type itself is imported only under `TYPE_CHECKING` and `shared.config_field_types` has no rule for a list of structured entries (`field_type=None` in row 3).

### Companion test files
- `tests/agent/services/test_typed_validators.py` (modify)
  - Procedure: add the cases for the five keys — accepted values, an unapproved authority, a duplicate path, an absolute path, and an out-of-range limit — using this module's existing per-section validator pattern.
    - Correction (Step 3a, 2026-12-01): this module has no per-section validator pattern; it tests the `typed_validators` primitives only and does not import `config_validators`. The existing per-section validator pattern is in `tests/agent/test_config_dataclasses.py` (`TestMemoryConfigValidation`), which row 17 owns. The cases here are therefore a new class, `TestRepositoryContextValidators` (new), that calls the row 2 validators directly on a built section, and the module docstring gains the scope line for it.
  - Validation: `uv run pytest tests/agent/services/test_typed_validators.py -v`.

## Compatibility considerations
- No existing validator or key changes, so the 23-file blast radius of the shared configuration path is not affected by this row.

## Security considerations
- Rejects absolute paths and duplicate paths at configuration time, before any repository file is opened; no secret value appears in any message this module raises.

## Rollback considerations
Revert the commit; no persisted state is touched.

## Validation plan
- `uv run pytest tests/agent/test_config_dataclasses.py tests/agent/services/test_typed_validators.py tests/integration/test_standard_config_integration.py -v` (Validation plan row 1).
- Full sequence per `rules/toolchain.md`, including `uv run bandit -r scripts/ -c pyproject.toml -ll`.
  - Finding (Step 3a, 2026-12-01): the `generate_reference_table.py --check` gate goes red for a new public symbol, so the manifest and the generated reference docs must be regenerated even though `docs/` is amem009's scope. `registry/manifests/agent_api.yaml` and `docs/23_agent/agent_13_reference-api-generated.md` / `agent_14_reference-api-subpackages-generated.md` are tool-generated, so the run is the mechanical gate sync, not a documentation claim; it is recorded once for the batch at the end of the plan batch.

## Completion criteria
- Each new key has a validator; an unapproved authority, a duplicate path, and an absolute path each fail with the key named; the constant is the only definition of the set in the repository.

## Out of Scope
- The registry entries that make these validators reachable from the reload path (row 3) and the section builder (row 4).
- Any `docs/*.md` change (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the authority constant and the five validators | Completed | 20261201-141204 | 20261201-144614 | Files: scripts/agent/services/config_validators.py; Step 3b corrections recorded (entry shapes, message position, docs literal, test pattern) corrections recorded: limit validators accept the 0 default (not configured); container rule moved to the registry RULE_LIST |
| 2 | Add the validator cases in the companion test module | Completed | 20261201-141204 | 20261201-144614 | 11 cases in TestRepositoryContextValidators (new class); 168 targeted tests passed 12 cases in TestRepositoryContextValidators; 169 targeted tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-180642 | 20261201-180642 | fast gates pass on the changed files; awaiting end-of-batch full suite Batch end 2026-12-01: full suite 17233 passed / 4 skipped / 0 failed; diff-cover 93% over 147 changed lines (fail-under 90); fast gates pass on the changed files; pre-commit clean; reference-table manifests and generated docs regenerated. |
| 4 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | N/A | 20261201-141204 | — | N/A: no docs/00_index.md task-scope row (amem009 owns the documentation) |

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
- **Requirement ID**: `REQ-001` (typed validation of the Repository Context keys, including the authority restriction)
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `scripts/agent/services/config_validators.py`, `tests/agent/services/test_typed_validators.py`
