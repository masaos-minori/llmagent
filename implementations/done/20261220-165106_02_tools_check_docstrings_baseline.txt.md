## Goal

Delete the exception row that `tools/check_docstrings_baseline.txt` keeps for `scripts/agent/memory/types.py`, because the rewritten docstring passes the checker and the exception has no remaining reason (Plan `REQ-002`).

## Scope
**Release unit**: docstring rewrite and baseline row deletion

- In scope: one line of `tools/check_docstrings_baseline.txt` (`:44`).
- Out of this document: the docstring rewrite itself (`scripts/agent/memory/types.py`, seq 01, same release unit) and every other baseline row.

## Assumptions

- Verified 2026-12-20: `:44` reads `agent/memory/types.py` then a tab then `missing separator`, the file is sorted by path (`tools/check_docstrings.py:164` writes it sorted), and no comment note block precedes the row, so deleting it leaves the file sorted and no orphaned note (`tools/_baseline_notes.py` keeps a note with the entry it preceded).
- The row count goes from 239 to 238; no test pins the baseline size (`tests/tools/test_check_docstrings.py` asserts round-trip, new-violation, stale-entry, and kind-mismatch behavior, not a count).

## Design decisions

- Delete the single row by hand rather than run `tools/check_docstrings.py --update-baseline`: the tool rewrites the whole file, which would widen the diff beyond this Plan's row (`AGENTS.md` Global Rule 5).
- The deletion lands in the same commit as seq 01: `tests/tools/test_check_docstrings.py::test_stale_baseline_entry_fails` shows the checker exits 1 when a baseline row no longer matches a real violation, so landing either side alone leaves the gate red.

## Alternatives considered

- Keep the row and mark it with a justification note; rejected: `REQ-002` states the exception has no remaining reason once the docstring passes, and a stale entry is itself a checker failure.

## Implementation
### Target file
`tools/check_docstrings_baseline.txt`

### Procedure
1. Delete the line `agent/memory/types.py\tmissing separator` (`:44`).
2. Leave every other row and every comment note block unchanged.

### Method
One-line deletion in a sorted, tab-separated exception list read by `tools/check_docstrings.py` through `load_baseline` (`:140`), which ignores comments and blank lines.

### Details
- The neighboring memory rows stay: `agent/memory/exceptions.py`, `agent/memory/extract.py`, `agent/memory/mapper.py`, `agent/memory/models.py`, `agent/memory/retriever.py`, and `agent/memory/store.py` keep their own entries; those files are other Plans' targets, not this Plan's.
- Run `uv run python tools/check_docstrings.py` after seq 01 lands: it must report no finding and no stale entry for `agent/memory/types.py`.

## Compatibility considerations

- `uv run python tools/check_docstrings.py --no-baseline` behavior is unchanged: the baseline file only suppresses recorded exceptions, and this exception stops existing.

## Security considerations

- N/A: baseline data row.

## Rollback considerations

- N/A: revert the commit together with seq 01; restoring only this row reintroduces a stale entry.

## Validation plan

1. `uv run python tools/check_docstrings.py` (exit 0, no finding for `agent/memory/types.py`)
2. `uv run pytest tests/tools/test_check_docstrings.py -q`
3. `uv run python tools/run_validation_gates.py` after staging (`AC-5`)

## Completion criteria

- `tools/check_docstrings_baseline.txt` contains no row for `scripts/agent/memory/types.py`, the docstring checker passes with the rewritten docstring in place, and the file remains sorted with its other rows and note blocks intact (`AC-2`).

## Out of Scope

- The docstring text itself (seq 01); the other memory-module baseline rows, which memrev015 and the remaining review Plans own per file; regenerating the baseline wholesale.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the exception row for `scripts/agent/memory/types.py` | Completed | 20261220-180120 | 20261220-180700 | Same commit as seq 01 baseline row deleted by hand (sort and note blocks intact); 239 to 238 entries |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261220-180700 | check_docstrings exit 0 no types.py finding; test_check_docstrings 7 passed; unit-end full filtered suite + diff-cover Pass |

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
- **Requirement ID**: `REQ-002` (the baseline no longer carries an exception row for the fixed file)
- **Source issue**: `issues/20261220-114222_memrev014_types-docstring-stale-claim.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-123905_memrev014_types-docstring-stale-claim.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-165106
- **Related target files**: `tools/check_docstrings_baseline.txt`
