## Goal

Stop reading `memory_max_inject_semantic` in the Memory section builder so `MemoryConfig` is built without the removed field (`REQ-001` remove the unused setting).

## Scope
**Release unit**: config-key-removal

One local read and one constructor argument.

## Assumptions

- The builder reads keys by name through `_get_or_default`, so deleting the read and the keyword argument is the whole change (`scripts/agent/config_section_builders.py:253-318`).
- Plan row 1 removes the dataclass field; the builder call and the dataclass must change in the same commit or `MemoryConfig.__init__` receives an unexpected keyword.

## Design decisions

- No replacement read and no default retained: an unmapped key in the deployed file is intended to fail at validation, not to be silently ignored here.

## Alternatives considered

- Keep the read and drop the field: rejected, `_build_model` passes keyword arguments straight to the dataclass, so a retained read raises `TypeError`.

## Implementation
### Target file
`scripts/agent/config_section_builders.py`

### Procedure
- Delete the local read `memory_max_inject_semantic = _get_or_default(cfg, "memory_max_inject_semantic", _get_int, 5)` (lines 255-257) inside `_build_memory_config`.
- Delete the `memory_max_inject_semantic=memory_max_inject_semantic,` argument in the `_build_model(MemoryConfig, ...)` call (line 314).

### Method
- Keep the remaining read order unchanged so the diff stays a two-hunk deletion.

### Details
- `_get_int` and `_get_or_default` stay: sibling `memory_*` reads use them.

### Companion test files
- `tests/agent/test_config_builders.py`
  - Procedure: delete the `"memory_max_inject_semantic": 5` entry from `_MEMORY_DEFAULTS` (line 236), the `"memory_max_inject_semantic": 9` entry from the override map in `test_every_field_override_is_independently_reflected` (line 296), and the whole `test_memory_max_inject_semantic_negative_rejected` test (lines 764-768).
  - Validation: `uv run pytest tests/agent/test_config_builders.py` passes and `rg -w memory_max_inject_semantic tests/agent/test_config_builders.py` returns nothing.

## Compatibility considerations

- The companion test file is also a target of the frozen `plans/20261209-201423_test002_embedding-dimension-pins.md`, which adds a different Memory key to `_MEMORY_DEFAULTS`; the two edits are different lines and land in Plan order (this Plan first).
- `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:201` documents this builder read; Plan row 26 removes that row.

## Security considerations

N/A: reads one integer key that no longer exists.

## Rollback considerations

N/A: revert the commit (one commit with the `config-key-removal` release unit).

## Validation plan

- `uv run pytest tests/agent/test_config_builders.py tests/agent/test_config_dataclasses.py`.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy`.
- `rg -w memory_max_inject_semantic scripts/agent/config_section_builders.py` returns nothing.

## Completion criteria

- The builder no longer names the key, `MemoryConfig` builds from a config dict without it, and the builder tests pass.

## Out of Scope

- The dataclass field (Plan row 1), the validator (Plan row 2), the display row (Plan row 4), the deployed key (Plan row 5), and `tests/agent/test_config_dataclasses.py` (Plan row 13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-095031 | 20261210-095103 | Files: scripts/agent/config_section_builders.py, tests/agent/test_config_builders.py |
| 2 | Add or update tests per Validation plan | Completed | 20261210-095103 | 20261210-095103 | companion tests/agent/test_config_builders.py edited (3 deletions); its tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-095103 | — | end-of-batch validation Pass (20261210): full suite 18819 passed / 4 skipped, diff-cover 100% on changed lines (fail-under=90), ruff format+check, mypy --no-namespace-packages 736 files, bandit -r scripts/ -ll no issues, lint-imports 10 kept, no bare except in scripts/, generate_reference_table.py --check no drift, 130 cited ADR tests passed, pre-commit run --all-files Pass, run_validation_gates.py fast mode all applicable gates Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261210-095103 | 20261210-095103 | N/A: agent_08_01:201 row removal owned by Plan row 26 in the same batch |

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
- **Related target files**: `scripts/agent/config_section_builders.py`, `tests/agent/test_config_builders.py`
