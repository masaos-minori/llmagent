## Goal
- Register the three new keys in the configuration field registry so the reload path and the effective snapshot expose them (`REQ-005` resolve the effective values and register the keys).

## Scope
**Release unit**: Configuration contract

- In scope: `scripts/agent/services/config_field_registry.py` only.

## Assumptions
- The three entries land in the LLM section with `hot_reloadable=False`, the same group as `context_token_limit` (`scripts/agent/services/config_field_registry.py` `_CONFIG_ENTRIES` at `:102`), so they are startup-only and the reload path reports them as startup-only fields.
- `RULE_INT` is the field rule, because the fields are integer token counts; `allow_empty` does not apply to an int rule.
- The field names in the registry are the config key strings, so they must match the dataclass fields in row 1 and the keys in row 6.

## Design decisions
- Add three `ConfigFieldRegistry` entries to `_CONFIG_ENTRIES`, following the existing positional shape `name, section_path, hot_reloadable, validator_fn, field_type` used by the LLM entries.
- The entries point at the validator functions added by row 2 (`validate_llm_context_window_tokens` (new), `validate_llm_response_reserve_tokens` (new), `validate_llm_safety_margin_tokens` (new)); no wrapper or duplicate rule is added.

## Alternatives considered
- Registering them as hot-reloadable: rejected, the plan's row states the keys are resolved at startup or model selection, and `context_token_limit` in the same section is already startup-only.

## Implementation
### Target file
`scripts/agent/services/config_field_registry.py`

### Procedure
1. Add three entries in the LLM section block of `_CONFIG_ENTRIES` (after the existing `context_token_limit` entry), with `hot_reloadable=False`, `RULE_INT`, and the validator function from row 2.
2. Do not change any existing entry, so the recorded inventory changes only by the three new fields.

### Method
- Edit the entries list only; do not add a new section (UNK-03 decides the section, and the plan's row and the registry-driven inventory both read the LLM section).

### Details
- The registry is the source of the inventory pinned by `tests/agent/test_config_effective_snapshot.py` (row 4), so this row must land before that row's constants are updated.
- `None`-valued fields still pass through the validator, which returns early for `None` (row 2), so the registry entry does not need an allow-empty rule.

## Compatibility considerations
- The parity test's drift guard `test_every_registry_entry_is_covered_by_the_table` (`tests/agent/services/test_config_reload_parity.py:558`) requires every entry to appear in a row group; the three keys must be added to that test's table. That test file is test work per plan Phase 6, not a target row, so the rows are added in the test step of this procedure.

## Security considerations
- N/A: the registry carries field paths and rules, not values.

## Rollback considerations
- Revert the commit together with rows 1, 2, 4, 5 and 6 (one release unit).

## Validation plan
- `uv run pytest tests/agent/services/test_config_reload_parity.py tests/agent/test_config_effective_snapshot.py -m integration` — the three keys appear in the registry and the recorded inventory matches the updated constants (plan Validation plan).
- The drift guard at `tests/agent/services/test_config_reload_parity.py:558` must pass with the three keys in a row group.

## Completion criteria
- `CONFIG_FIELD_REGISTRY` contains the three LLM entries with `hot_reloadable=False` and `RULE_INT`.
- The parity drift guard and the recorded-inventory test pass with the updated constants from row 4.

## Out of Scope
- The dataclass fields (row 1), the validator functions (row 2), the recorded constants (row 4), the derivation (row 5), the config file keys (row 6), the test table rows themselves as a target file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the three LLM registry entries | Pending | — | — | Needs row 2's validator functions first |
| 2 | Add the three keys to the parity test table and run the parity guard | Pending | — | — | Test work, not a target row |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-005` (resolve the effective values and register the keys) / `AC-2`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `scripts/agent/services/config_field_registry.py`
