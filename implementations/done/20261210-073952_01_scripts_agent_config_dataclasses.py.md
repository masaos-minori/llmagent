## Goal

Remove the `memory_max_inject_semantic` field from `MemoryConfig` so a setting with no injection consumer is no longer part of the configuration contract (`REQ-001` remove the unused setting).

## Scope
**Release unit**: config-key-removal

One field, its validator import alias and its validation call.

## Assumptions

- Verified 20261210 by `rg -w memory_max_inject_semantic`: the only readers left are `config_section_builders.py`, `cmd_config_display.py`, `config_validators.py`, the config test modules and `config/agent.toml`; no injection path applies the value, per `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:201`.
- `scripts/agent/services/config_field_registry.py` has no entry for the key, so nothing there changes.
- The frozen `plans/20261209-201423_test002_embedding-dimension-pins.md` adds a different key (`memory_embed_dim`) to the same class; the two Plans edit different lines and no shared symbol.

## Design decisions

- Delete rather than deprecate: the Plan's Issue authorizes deleting confirmed-unused interfaces, and a field kept with a "unused" comment would keep the validator, builder read and display row alive.
- `MemoryConfig.__post_init__` keeps its existing validator-call order; only this key's call is removed.

## Alternatives considered

- Keep the field and pin it as deprecated: rejected, it preserves the dead surface `REQ-001` removes and keeps `AC-001` unsatisfied.

## Implementation
### Target file
`scripts/agent/config_dataclasses.py`

### Procedure
- Delete the import alias line `validate_memory_max_inject_semantic as _v_mem_mis,` (line 92) from the `services.config_validators` import block.
- Delete the field declaration `memory_max_inject_semantic: int = 5` (line 229) from `MemoryConfig` (class starts at line 225).
- Delete the `_v_mem_mis(self)` call (line 281) from `MemoryConfig.__post_init__`.

### Method
- Deletions only; no reordering and no renaming of the remaining `MemoryConfig` fields, so `config_section_builders.py` keyword arguments and the `docs/23_agent/agent_08_01` key table stay aligned by name.

### Details
- The removed field must not be replaced by a default-valued placeholder: `scripts/agent/production_config_validator.py` derives accepted keys from dataclass fields, so the deleted field is what makes the deployed key rejected as unknown (pinned by Plan row 16, `tests/agent/test_production_config_validator.py`).

## Compatibility considerations

- `MemoryConfig` is constructed by keyword in `scripts/agent/config_section_builders.py`; that call site is Plan row 3, in the same release unit, so this document must not land without it.
- Pinned tests fail between this change and the Phase 5 test rows (Plan rows 13, 14 and 15: `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py`, `tests/agent/commands/test_agent_cmd_config.py`): the `config-key-removal` release unit exists to land them together.

## Security considerations

- Removing the `strict_int`/`_require_non_negative` call for this key deletes no validation that protects another key; the strict-int style stays available for sibling keys.

## Rollback considerations

- N/A: revert the commit (one commit covering the `config-key-removal` release unit).

## Validation plan

- `uv run pytest tests/agent/test_config_dataclasses.py tests/agent/test_config_builders.py tests/agent/commands/test_agent_cmd_config.py tests/agent/test_production_config_validator.py`.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run bandit -r scripts -c pyproject.toml`.
- `rg -w memory_max_inject_semantic scripts/` returns nothing once rows 2-5 of the Plan have landed.

## Completion criteria

- `rg -w memory_max_inject_semantic scripts/agent/config_dataclasses.py` returns nothing, `MemoryConfig()` constructs, and the config test modules pass.

## Out of Scope

- The `config/agent.toml` key (Plan row 5), the validator function (Plan row 2), the builder read (Plan row 3), the display row (Plan row 4) and the test edits (Plan rows 13-16).
- Adding a replacement injection setting.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-094414 | 20261210-094734 | Files: scripts/agent/config_dataclasses.py |
| 2 | Add or update tests per Validation plan | Completed | 20261210-094907 | 20261210-094907 | N/A: no test change in this row; test edits are Plan rows 13-16 in the same unit |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-094907 | — | end-of-batch validation Pass (20261210): full suite 18819 passed / 4 skipped, diff-cover 100% on changed lines (fail-under=90), ruff format+check, mypy --no-namespace-packages 736 files, bandit -r scripts/ -ll no issues, lint-imports 10 kept, no bare except in scripts/, generate_reference_table.py --check no drift, 130 cited ADR tests passed, pre-commit run --all-files Pass, run_validation_gates.py fast mode all applicable gates Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261210-094907 | 20261210-094907 | N/A: docs/00_index.md AgentConfig row maps config edits to agent_08_01; the key-table row edit is owned by Plan row 26 in the same batch |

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
- **Requirement ID**: `REQ-001` (remove the unused `memory_max_inject_semantic` setting and the confirmed-unused interfaces)
- **Source issue**: issues/20261207-160240_memc002_memory-contract-embedding-dedup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105902_memc002_memory-contract-embedding-dedup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-073952
- **Related target files**: `scripts/agent/config_dataclasses.py`
