## Goal
Register the Repository Context keys in `CONFIG_FIELD_REGISTRY` so the reload path classifies them and the startup path validates them through the same entries (REQ-001, REQ-004: a new key is not hot-reload-classified without a registry row).

## Scope
- Five registry entries, one per approved key, all `hot_reloadable=True`.
- The module docstring's section list is extended; no existing entry changes.
**Release unit**: N/A: not part of a release unit

## Assumptions
- `section_path` is `repository_context` (new), the attribute name `AgentConfig` exposes (row 1), because `validate_section_fields` and the reload candidate reach the section through `getattr(candidate, section_path)`.
- The structured source list has no primitive rule in `scripts/shared/config_field_types.py`, so its entry carries `field_type=None` with `allow_empty=True`; the parity test reads `field_type` through `getattr(entry.field_type, "name", "")`, so `None` is accepted there.
  - Correction (Step 3a, 2026-12-01, owner decision): the entry carries `RULE_LIST` (new) with `allow_empty=True`, not `None`. `tools/generate_reference_table.py --check` accepts only a `Name` or `Attribute` expression for `field_type`, so `None` makes the gate fail with `unexpected field_type expression for field repository_context_sources`. `RULE_LIST` + `strict_list` were added to `scripts/shared/config_field_types.py` (not a Plan target row, recorded as a scope deviation) so the container rule has one implementation and both paths raise the same wording; the entry shape is still the validator's rule. `apply_field_rule` gained the `RULE_LIST` branch, and `tests/shared/test_config_field_types.py` (not a Plan target row) gained `TestStrictList` (new) plus the `apply_field_rule` cases for it.

## Design decisions
- Keep the registry as the only source of the empty-list rule for that entry, per the module's own stated convention (pinned by `tests/agent/services/test_config_reload_parity.py`).
- Mark every new key hot-reloadable: REQ-004 makes the section reloadable, so no key is a startup-only field.

## Alternatives considered
- A separate section-level entry instead of one entry per key. Rejected: `validate_section_fields` (`scripts/agent/services/config_field_registry.py:302`) runs one validator per registered field, so a single entry would leave the other keys validated by neither path.

## Implementation
### Target file
`scripts/agent/services/config_field_registry.py`

### Procedure
1. Add the five validator names from row 2 to the `from agent.services.config_validators import (...)` block, keeping the list alphabetically ordered as the module does today.
2. Append one `ConfigFieldRegistry` block per key after the memory group: `repository_context_enabled` (`RULE_BOOL`), `repository_context_sources` (`field_type=None`, `allow_empty=True`), `repository_context_max_files` (`RULE_INT`), `repository_context_max_total_chars` (`RULE_INT`), `repository_context_reload_behavior` (`RULE_STR`).
   - Correction (Step 3a, 2026-12-01, owner decision): `repository_context_sources` carries `RULE_LIST` (new) rather than `None`, per the Assumptions correction above.
3. Extend the `section_path` line of the class docstring (the list `llm, tool, approval, memory`) with `repository_context` (new).

### Method
- Use the same positional style the memory entries use (`name`, `section_path`, `hot_reloadable`, `validator_fn`, `field_type`) so the diff stays in the module's existing shape.

### Details
- No count is pinned on the registry length; the existing tests assert membership and per-section classification, so adding entries is additive.

### Companion test files
- `tests/agent/services/test_config_reload_parity.py` (modify) — row 20's Assumptions assign the per-entry
  `field_type` and `allow_empty` pins to this row, so the value table is this row's companion even though the
  Plan lists it only as a Related Tests file and has no target row for it.
  - Procedure: add the four scalar keys to `_ACCEPT_ROWS` and `_REJECT_ROWS`, add `_STRUCTURED_ROWS` and
    `TestStructuredEntryParity` (new) for the source entry — a structured entry whose rule is the container
    only (`RULE_LIST`) cannot
    use the generic table because the startup build converts a mapping into a typed entry while the reload
    candidate keeps the raw mapping — and extend the table-coverage assertion with the structured rows.
  - Finding (Step 3a, 2026-12-01): the pins cannot be green in this cycle. Every row is run through
    `build_agent_config`, which always calls `_run_production_validation`, and the accepted-key set does not
    include the new section until row 28 registers `RepositoryContextConfig`; the section is also not read by a
    builder until row 4 and not assembled until row 5. The run is red now for exactly that reason — the only
    error is `Unknown config keys` for the five new keys — so the pins are recorded here and the targeted run is
    re-executed at the end of the plan batch, when rows 4, 5, and 28 have landed.
  - Correction (Step 3a, 2026-12-01): the earlier Assumption said the parity test "accepts `None`" through
    `getattr(entry.field_type, "name", "")`. It does accept `None` in the empty-list loop, but that loop only
    selects `str_list`/`int_list` entries, so the structured entry is not reached there; the pin is asserted by
    the new dedicated case instead.

## Compatibility considerations
- `scripts/agent/services/config_outcome_classification.py` (reference file) reads the registry unchanged; only the expected section set in `tests/agent/services/test_config_reload.py` is extended, by row 20.

## Security considerations
N/A: classification only — this module performs no file access and prints no value.

## Rollback considerations
Revert the commit; no persisted state is touched.

## Validation plan
- `uv run pytest tests/agent/services/test_config_reload_classification.py tests/agent/services/test_config_reload_parity.py -v` (Validation plan row 2).
- Full sequence per `rules/toolchain.md`.

## Completion criteria
- Each approved key has one registry entry with `section_path="repository_context"`, the validator from row 2, and the matching `field_type`; the new section appears in the classification test's expected set.

## Out of Scope
- The reload commit step that consumes the entries (row 13) and the classification test row (row 20).
- Any `docs/*.md` change (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the five registry entries, the imports, and the docstring section list | Completed | 20261201-142014 | 20261201-142014 | Files: scripts/agent/services/config_field_registry.py (5 entries, import block, docstring section list) |
| 2 | Add the `field_type`/`allow_empty` pins in the companion parity module (see Companion test files) | Completed | 20261201-180642 | 20261201-180642 | Red in this cycle for the accepted-key set only: `build_agent_config` always runs `ProductionConfigValidator`, which does not accept the new section until row 28, and the section is not read until row 4 and assembled until row 5. Re-run at the end of the plan batch. pins recorded; entry carries RULE_LIST (owner decision) so the reference-table gate passes; run re-executed at batch end Batch-end re-run 196 passed, 0 failed. Batch end 2026-12-01: full suite 17233 passed / 4 skipped / 0 failed; diff-cover 93% over 147 changed lines (fail-under 90); fast gates pass on the changed files; pre-commit clean; reference-table manifests and generated docs regenerated. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-180656 | 20261201-180656 | fast gates pass for this file; awaiting end-of-batch full suite Batch end 2026-12-01: full suite 17233 passed / 4 skipped / 0 failed; diff-cover 93% over 147 changed lines (fail-under 90); fast gates pass on the changed files; pre-commit clean; reference-table manifests and generated docs regenerated. |
| 4 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | N/A | 20261201-142014 | — | N/A: no docs/00_index.md task-scope row (amem009 owns the documentation) |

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
- **Requirement ID**: `REQ-001` (registry entries for the new keys), `REQ-004` (the reload-behavior field depends on the classification)
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `scripts/agent/services/config_field_registry.py`, `tests/agent/services/test_config_reload_parity.py`
