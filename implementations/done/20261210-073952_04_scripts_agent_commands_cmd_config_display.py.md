## Goal

Remove the `max_inject_semantic` row from the `config` command's Memory settings display, which reads the removed `MemoryConfig` field (`REQ-001` remove the unused setting).

## Scope
**Release unit**: config-key-removal

One entry in one display pair list.

## Assumptions

- The only reference in the module is the pair tuple at `scripts/agent/commands/cmd_config_display.py:148` (`rg -w` 20261210).
- No test asserts that the printed Memory block contains `max_inject_semantic`: the only matches for that name in `tests/agent/commands/test_agent_cmd_config.py` are the fixture attribute lines at lines 241-242, so only the attribute set needs the companion edit.

## Design decisions

- Keep the remaining pair order and `key_width=20` unchanged: the display is a rendered list, and removing one tuple does not change the layout contract.

## Alternatives considered

N/A: one-line display deletion.

## Implementation
### Target file
`scripts/agent/commands/cmd_config_display.py`

### Procedure
- Delete the tuple `("max_inject_semantic", str(ctx.cfg.memory.memory_max_inject_semantic)),` (line 148) from the `pairs` list in the Memory layer settings block.

### Method
- Deletion only.

### Details
- N/A: no other statement in the module reads the field.

### Companion test files
- `tests/agent/commands/test_agent_cmd_config.py`
  - Procedure: delete the `ctx.cfg.memory.memory_max_inject_semantic = 5` line (line 241) from the fixture that builds the display context.
  - Validation: `uv run pytest tests/agent/commands/test_agent_cmd_config.py` passes, including the Memory-section printing test.

## Compatibility considerations

- The companion fixture assignment fails with `AttributeError` once Plan row 1 removes the field, so this document and its companion land in the same `config-key-removal` release unit.

## Security considerations

N/A: display-only removal.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/commands/test_agent_cmd_config.py`.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy`.
- `rg -w memory_max_inject_semantic scripts/agent/commands/` returns nothing.

## Completion criteria

- The Memory block prints `use_memory_layer`, `memory_embed_enabled`, `max_inject_episodic` and `min_importance` without `max_inject_semantic`, and the command tests pass.

## Out of Scope

- Formatting of the remaining rows, and the other config removal rows (Plan rows 1-3, 5, 13-16).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-095114 | 20261210-095139 | Files: scripts/agent/commands/cmd_config_display.py, tests/agent/commands/test_agent_cmd_config.py |
| 2 | Add or update tests per Validation plan | Completed | 20261210-095139 | 20261210-095139 | companion tests/agent/commands/test_agent_cmd_config.py fixture line removed; 50 tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-095139 | — | end-of-batch validation Pass (20261210): full suite 18819 passed / 4 skipped, diff-cover 100% on changed lines (fail-under=90), ruff format+check, mypy --no-namespace-packages 736 files, bandit -r scripts/ -ll no issues, lint-imports 10 kept, no bare except in scripts/, generate_reference_table.py --check no drift, 130 cited ADR tests passed, pre-commit run --all-files Pass, run_validation_gates.py fast mode all applicable gates Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261210-095158 | 20261210-095158 | N/A: no documentation row cites this file |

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
- **Related target files**: `scripts/agent/commands/cmd_config_display.py`, `tests/agent/commands/test_agent_cmd_config.py`
