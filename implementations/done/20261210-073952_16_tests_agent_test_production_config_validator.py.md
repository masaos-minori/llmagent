## Goal

Pin that `memory_max_inject_semantic` is rejected as an unknown production config key after the `MemoryConfig` field is removed, so a stale deployed key cannot pass startup validation (`REQ-001`; `AC-001`).

## Scope
**Release unit**: config-key-removal

One test method addition.

## Assumptions

- Verified 20261210: `_get_valid_production_keys` in `scripts/agent/production_config_validator.py` (line 144) builds the accepted key set from `dataclass_fields(...)` of the config dataclasses (lines 170-184), and `memory_max_inject_semantic` is in that set today while `memory_embed_dim` is not; the key becomes unknown when Plan row 1 deletes the field.
- The assertion pattern to follow is `TestProductionConfigValidatorUnknownTopLevelKeys.test_removed_prompt_keys_are_rejected_as_unknown` (lines 198-209), which asserts `"Unknown config keys" in err and name in err`.
- `scripts/agent/production_config_validator.py` is not a row of the frozen Plan table, so this row must not change it: no entry is added to `_REMOVED_PRODUCTION_KEYS` (line 66) or `_REMOVED_KEY_REPLACEMENTS` (line 81), and the asserted message is the generic unknown-key error the validator already produces (lines 308-322).

## Design decisions

- Assert the generic `Unknown config keys` message rather than a replacement hint: a replacement hint requires editing `_REMOVED_KEY_REPLACEMENTS`, which this Plan does not authorize, and the removed key has no replacement setting.
- Assert rejection of the key alone (a one-key config mapping), matching the existing unknown-key cases, instead of validating the whole `config/agent.toml`: the deployed-file acceptance is Plan row 5's completion criterion.

## Alternatives considered

- Assert that `config/agent.toml` parses cleanly instead: rejected, that pins the file, not the rejection `REQ-001` requires the validator to keep applying.

## Implementation
### Target file
`tests/agent/test_production_config_validator.py`

### Procedure
- Add `test_removed_memory_inject_semantic_key_is_rejected_as_unknown` (new) to `TestProductionConfigValidatorUnknownTopLevelKeys` (after line 209), following the shape of `test_removed_prompt_keys_are_rejected_as_unknown`: build `ProductionConfigValidator().validate({"memory_max_inject_semantic": 5})` and assert some error contains both `Unknown config keys` and `memory_max_inject_semantic`.

### Method
- No fixture or helper changes; the class's existing pattern calls `validate()` with a bare mapping.

### Details
- The new case fails against the pre-change code, which accepts the key because the dataclass field still exists; that is the intended ordering of Plan rows 1-5 and this row inside the `config-key-removal` release unit.

## Compatibility considerations

- N/A: this row only adds a case; the retained cases and the validator's messages are unchanged.

## Security considerations

- The pinned behavior is the fail-closed side of configuration validation: a stale deployed key stops the process at startup instead of being silently ignored.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_production_config_validator.py`.
- `uv run ruff format`, `uv run ruff check`.

## Completion criteria

- The new case passes with the field removed and fails when the field is present, and the module's retained cases pass.

## Out of Scope

- Removing the key from the deployed file (`config/agent.toml`, Plan row 5) and any edit to `scripts/agent/production_config_validator.py`, including `_REMOVED_PRODUCTION_KEYS` and `_REMOVED_KEY_REPLACEMENTS`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the unknown-key case described in Implementation > Procedure | Completed | 20261210-101809 | 20261210-101809 | test_removed_memory_inject_semantic_key_is_rejected_as_unknown added after the prompt-keys case |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this test file | Completed | 20261210-101809 | 20261210-101809 | passes with the field removed (59 tests in this module); ruff clean |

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
- **Requirement ID**: `REQ-001` (the removed key stays rejected as an unknown key)
- **Source issue**: issues/20261207-160240_memc002_memory-contract-embedding-dedup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105902_memc002_memory-contract-embedding-dedup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-073952
- **Related target files**: `tests/agent/test_production_config_validator.py`
