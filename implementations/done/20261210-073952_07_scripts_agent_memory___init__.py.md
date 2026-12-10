## Goal

Remove the `ConsistencyReport` re-export from the memory package so a deleted class is no longer part of the package's public surface (`REQ-001` remove confirmed-unused interfaces).

## Scope
**Release unit**: api-surface

One import name and one `__all__` entry.

## Assumptions

- `MemoryMaintenanceResult` was never re-exported (`rg -w` 20261210 matches only lines 31 and 56 of this module), so only the `ConsistencyReport` name changes here.
- Plan row 6 deletes the class in `scripts/agent/memory/models.py`; this document must land in the same commit or the import fails.

## Design decisions

- Keep `HistoryMessage` and `MemorySnippet` on the same import line: the re-export contract of the package is unchanged apart from the deleted name.

## Alternatives considered

N/A: two-line deletion.

## Implementation
### Target file
`scripts/agent/memory/__init__.py`

### Procedure
- Change the import line 31 to `from agent.memory.models import HistoryMessage, MemorySnippet`, dropping `ConsistencyReport`.
- Delete the `"ConsistencyReport",` entry from the models group of `__all__` (line 56).

### Method
- Keep the existing group comments and ordering.

### Details
- After this edit `agent.memory.__all__` lists only live names; `tools/generate_reference_table.py --check` compares the manifest with the source, and Plan rows 23 and 24 regenerate the manifest and the generated reference.

## Compatibility considerations

- Any external caller importing `ConsistencyReport` from the package would break; none exists in `scripts/` or `tests/` (verified 20261210 by `rg -w`).

## Security considerations

N/A: export-list edit.

## Rollback considerations

N/A: revert the commit together with Plan row 6.

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_types.py`.
- `uv run ruff check`, `uv run mypy`.
- `python -c "import agent.memory as m; print([n for n in m.__all__ if 'Consistency' in n])"` prints `[]`.

## Completion criteria

- The module imports cleanly, `__all__` has no `ConsistencyReport` entry, and the memory type tests pass.

## Out of Scope

- The class definition (Plan row 6), the manifest and generated reference (Plan rows 23, 24).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-095406 | 20261210-095430 | Files: scripts/agent/memory/__init__.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-095430 | — | end-of-batch validation Pass (20261210): full suite 18819 passed / 4 skipped, diff-cover 100% on changed lines (fail-under=90), ruff format+check, mypy --no-namespace-packages 736 files, bandit -r scripts/ -ll no issues, lint-imports 10 kept, no bare except in scripts/, generate_reference_table.py --check no drift, 130 cited ADR tests passed, pre-commit run --all-files Pass, run_validation_gates.py fast mode all applicable gates Pass |
| 3 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261210-095430 | 20261210-095430 | N/A: manifest and generated-reference regeneration owned by Plan rows 23,24 in the same batch |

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
- **Requirement ID**: `REQ-001` (remove confirmed-unused interfaces)
- **Source issue**: issues/20261207-160240_memc002_memory-contract-embedding-dedup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105902_memc002_memory-contract-embedding-dedup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-073952
- **Related target files**: `scripts/agent/memory/__init__.py`
