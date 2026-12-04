## Goal

Carry out the frozen row 8 change on `tools/check_db_separation.py` (Modify): Remove the four legacy tables from the table-ownership inventory and the `memories_vec` allowlist.

## Scope
**Release unit**: single atomic cutover

Phase 2 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 8): Modify. Requirement: REQ-006 (the four legacy Memory tables). Acceptance criterion: AC-06.

## Assumptions

- Verified at the current source: Step 3: `:70-73` enumerate the legacy tables beside the canonical ones; `:126` holds the `memories_vec` allowlist.

## Design decisions

- Deletion-first: the retired protocol and its implementation are removed instead of being re-pointed at a canonical store protocol, since the zero-caller `rg` re-check confirms no production caller.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`tools/check_db_separation.py`

### Procedure
- Remove the four legacy tables from the table-ownership inventory and the `memories_vec` allowlist.
- Apply the change at `tools/check_db_separation.py:70-73`, `tools/check_db_separation.py:126`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3: `:70-73` enumerate the legacy tables beside the canonical ones; `:126` holds the `memories_vec` allowlist.
- Related Tests (frozen row 8): `tests/db/test_schema_validation_per_database.py`.

## Compatibility considerations

Import-linter reports no contract naming `agent.memory`, so a package deletion cannot break a declared boundary; the `db-only-uses-shared` contract still holds after the protocol removal.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run python tools/check_db_separation.py`, `uv run pytest tests/tools/test_check_db_separation.py`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tools/check_db_separation.py` contains no reference to the retired names this row is responsible for, and AC-06 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The canonical exports and protocols that stay in `scripts/db/`, and the gate read-back that modifies no file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — |  |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-006 (the four legacy Memory tables)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tools/check_db_separation.py`
