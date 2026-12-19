## Goal
Correct the three replacement strings of `_REMOVED_KEY_REPLACEMENTS` to name the producer-declared field, after changing the one test assertion that pins the old location.

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the three string values (lines 82, 84, 85 at plan time) and, as the companion, the assertion at line 341 of the validator test. Out of scope: the key names, the `approval_risk_rules` string, `_REMOVED_PRODUCTION_KEYS`, and every other line.

## Assumptions
- Decision (recommended default, resolved in the Plan): keep the removed-key hints and the generated table on the strength of the owner-approved 2026-12-06 ADR-015 amendment; an owner reversal is a Plan amendment before this procedure runs.
- Execution order: 2 (test first, then the source), 3 (regenerate), 4 (confirm the table, add the sentence), 5 (security row). The generator rewrites the manifest and the guarded block in one run; procedure 3 runs it and procedure 4 confirms and edits around the block.
- Plan Step 8b overlap judgment: no other Frozen Plan targets these files.

## Design decisions
- Test first: the assertion is changed and fails until the source is corrected.
- Field names stay; only the location changes, from `config/tool_catalog.toml` (which holds none of the three fields) to "declared by each tool's producer". No code location is added to the text.

## Alternatives considered
N/A: the Plan fixes the approach (keep, correct at the single source, regenerate).

## Implementation
### Target file
`scripts/agent/production_config_validator.py`

### Procedure
Change the test assertion, run it to see it fail, correct the three strings, and run the test module.

### Method
Exact-text replacements; run `uv run pytest tests/agent/test_production_config_validator.py` before and after the source edit, then `uv run mypy` and `uv run ruff check`.

### Details
Source replacements: `"the per-tool agent_safety_tier field in config/tool_catalog.toml"` becomes `"the per-tool agent_safety_tier field declared by each tool's producer"`; `"the per-tool resource_scope_keys field in config/tool_catalog.toml"` becomes `"the per-tool resource_scope_keys field declared by each tool's producer"`; `"the per-tool preview_capability field in config/tool_catalog.toml"` becomes `"the per-tool preview_capability field declared by each tool's producer"`. The `approval_risk_rules` string is unchanged.

### Companion test files
- `tests/agent/test_production_config_validator.py`
  - Procedure: in `test_tool_safety_tiers_message_names_the_declared_field` replace `and "config/tool_catalog.toml" in err` with `and "declared by each tool's producer" in err`, and change its docstring so it says the per-tool field each producer declares in its tool definition. Run the test and see it fail before the source edit.
  - Validation: `uv run pytest tests/agent/test_production_config_validator.py` passes after the source edit with every other test unchanged.

## Compatibility considerations
N/A: error-hint wording and documentation only; unknown-key rejection and its error prefix are unchanged.

## Security considerations
N/A: wording of an error hint and documentation only; no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_production_config_validator.py` passes; the changed assertion fails before the source edit.
- `rg -n "config/tool_catalog.toml" scripts/agent/production_config_validator.py` returns no line of the mapping.
- `uv run mypy` and `uv run ruff check` report no new finding; `uv run radon cc scripts/agent/production_config_validator.py -s` shows no function above its baseline (`validate` D (21), `_check_approval_risk_floor` B (9)).

## Completion criteria
- The three strings name the producer-declared field and no string names `config/tool_catalog.toml`.
- The four removed keys are still rejected with the unchanged error prefix.

## Out of Scope
- Any other line of the file.
- The generator domain `agent_config_migration`, `tools/_agent_config_migration.py`, the ADR-015 lists, `schemas/contract_manifest.json`, and `tools/TOOL_DESCRIPTIONS.md`.
- `config/agent.toml`, production configuration, and `/opt/llm`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change the validator test assertion and see it fail | Completed | 20261219-220011 | 20261219-220011 | Edited in the 2026-12-19 batch run; generator run twice, second run changed nothing; check_contract_drift.py: No drift found. |
| 2 | Correct the three replacement strings | Completed | 20261219-220011 | 20261219-220011 |  |
| 3 | Run the test module, mypy, ruff, and radon | Completed | 20261219-220011 | 20261219-220011 |  |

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
- **Source issue**: issues/done/20261219-092850_adrclean004_removed-key-migration-table.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-212606_adrclean004_removed-key-migration-table.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-214118
- **Related target files**: `scripts/agent/production_config_validator.py`, `tests/agent/test_production_config_validator.py`
