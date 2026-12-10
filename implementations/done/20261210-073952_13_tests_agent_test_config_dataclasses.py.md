## Goal

Remove the test that pins the negative-value validation of the deleted `memory_max_inject_semantic` field, so the dataclass test module matches the trimmed `MemoryConfig` (`REQ-001`; `AC-001`).

## Scope
**Release unit**: config-key-removal

One test method deletion.

## Assumptions

- Verified 20261210: `tests/agent/test_config_dataclasses.py:517-521` is `test_memory_max_inject_semantic_negative_raises`, which asserts `ValueError` from `MemoryConfig(memory_max_inject_semantic=-1)`; those three are the only matches for the name in this module (`rg -n`), so no defaults snapshot or field-count test pins the field.
- The retained sibling `test_memory_max_inject_episodic_negative_raises` (line 523) covers the same validator style for a field that stays.
- The field and its validator call are removed by Plan row 1 and the validator by Plan row 2.

## Design decisions

- Delete rather than rewrite the case: the behavior it pins no longer exists after Plan rows 1-2, and `MemoryConfig(memory_max_inject_semantic=-1)` becomes a `TypeError` for an unexpected keyword, which is not a contract worth pinning.

## Alternatives considered

N/A: deletion of a test for a removed field.

## Implementation
### Target file
`tests/agent/test_config_dataclasses.py`

### Procedure
- Delete `test_memory_max_inject_semantic_negative_raises` (lines 517-521), keeping the blank line layout between the neighbouring `memory_recency_days` and `memory_max_inject_episodic` cases.

### Method
- No other statement in the module changes.

### Details
- Run `rg -n memory_max_inject_semantic tests/agent/test_config_dataclasses.py` after the edit: no match.

## Compatibility considerations

- N/A: this row must land in the same commit as Plan rows 1-4 (the `config-key-removal` release unit), because the retained dataclass construction tests fail while the field is gone but this case still names it.

## Security considerations

N/A: test deletion.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_config_dataclasses.py`.
- `uv run ruff format`, `uv run ruff check`.
- Blast-radius count from the Plan's Validation plan: `rg -l '\bmemory_max_inject_semantic\b' tests/ | wc -l` reaches zero after Plan rows 13-16 land.

## Completion criteria

- The module contains no reference to `memory_max_inject_semantic` and passes.

## Out of Scope

- The builder fixtures (`tests/agent/test_config_builders.py`, Plan row 14), the display fixture (`tests/agent/commands/test_agent_cmd_config.py`, Plan row 15) and the unknown-key case (Plan row 16).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the pinned test case described in Implementation > Procedure | Completed | 20261210-101809 | 20261210-101809 | pinned case deleted; 3b correction: the rg -l blast-radius criterion cannot reach zero because Plan row 16 deliberately names the key in its unknown-key pin; after this row the only tests/ hit is that pin |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this test file | Completed | 20261210-101809 | 20261210-101809 | 102 tests pass in test_config_dataclasses.py, 161 across both config-test files; ruff clean; rg memory_max_inject_semantic empty in this module |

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
- **Requirement ID**: `REQ-001` (remove `memory_max_inject_semantic` with all callers and tests)
- **Source issue**: issues/20261207-160240_memc002_memory-contract-embedding-dedup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105902_memc002_memory-contract-embedding-dedup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-073952
- **Related target files**: `tests/agent/test_config_dataclasses.py`
