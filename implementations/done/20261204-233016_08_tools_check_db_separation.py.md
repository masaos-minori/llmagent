## Goal

Carry out the frozen row 8 change on `tools/check_db_separation.py` (Modify): Remove the four legacy tables from the table-ownership inventory and the `memories_vec` allowlist.

## Scope
**Release unit**: single atomic cutover

Phase 2 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 8): Modify. Requirement: REQ-006 (the four legacy Memory tables). Acceptance criterion: AC-06.

## Assumptions

- Verified at the current source: Step 3: `:70-73` enumerate the legacy tables beside the canonical ones; `:126` holds the `memories_vec` allowlist.

## Design decisions

- Deletion-first: the four retired table names are removed from the ownership inventory instead of being kept as retired entries, because the inventory has no producer after row 1 removes the DDL and the gate would then assert tables no module creates. No `rg` consumer scan is needed: the inventory is read only by this tool's own gate.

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

Import-linter reports no contract naming `agent.memory`, so a package deletion cannot break a declared boundary; the `db must not import from agent, mcp_servers, or rag` contract still holds after the protocol removal.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-075748 | 20261205-075748 | Verified at source before edit: `:70-73` were the four legacy names inside the session ownership set, `:126` the `memories_vec` entry of the `VEC_TABLES` session allowlist. Both removed; the canonical `episodic_*` names stay. Corrected the Design decisions bullet, which described a protocol removal and a zero-caller re-check that does not apply to an inventory list. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-075748 | 20261205-075748 | Companion (frozen row 8) `tests/db/test_schema_validation_per_database.py` is its own procedure row (seq 97), so no test change is made in this cycle. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-075748 | 20261205-075748 | Changed file: `tools/check_db_separation.py`. Gate now reports "No violations found". ruff format/check, mypy clean on this member file; bandit no findings. Recorded red state: `TestFourDrifts::test_missing_check[session]` fails because it pins the `CHECK(memory_type IN ('semantic','episodic'))` snippet removed by plan row 1 and is replaced by plan row 97 (own procedure doc, seq 97). Companion run at this cycle: 1 failed, 37 passed. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-075748 | 20261205-075748 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
