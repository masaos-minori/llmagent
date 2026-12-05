## Goal

Carry out the frozen row 3 change on `scripts/db/store_protocols.py` (Modify): Remove `MemoryDeleteStore` and `MemoryDeleteResult`.

## Scope
**Release unit**: single atomic cutover

Phase 2 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 3): Modify. Requirement: REQ-007 (retired protocols, exceptions and package exports). Acceptance criterion: AC-07.

## Assumptions

- Verified at the current source: Step 3: the protocol is the legacy cross-table deletion contract for `memories*`.

## Design decisions

- Deletion-first: the retired protocol and its implementation are removed instead of being re-pointed at a canonical store protocol, since the zero-caller `rg` re-check confirms no production caller.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/db/store_protocols.py`

### Procedure
- Remove `MemoryDeleteStore` and `MemoryDeleteResult`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3: the protocol is the legacy cross-table deletion contract for `memories*`.
- Related Tests (frozen row 3): `tests/db/test_db_store_impl.py`.

## Compatibility considerations

Import-linter reports no contract naming `agent.memory` (verified: `.importlinter` declares 10 contracts, none for `agent.memory`), so a package deletion cannot break a declared boundary; the contract covering `db`, named `db must not import from agent, mcp_servers, or rag`, still holds after the protocol removal.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/db/test_db_store_impl.py tests/db/test_db_maintenance.py tests/db/test_session_consistency.py tests/db/test_recovery_drill.py tests/integration/test_session_sqlite.py tests/integration/test_session_recovery.py`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `scripts/db/store_protocols.py` contains no reference to the retired names this row is responsible for, and AC-07 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The canonical exports and protocols that stay in `scripts/db/`, and the gate read-back that modifies no file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-010844 | 20261205-010844 | Verified at source: `MemoryDeleteResult` at `scripts/db/store_protocols.py:144`, `MemoryDeleteStore` at :157, docstring mapping at :9. Zero-caller `rg` re-check (`rules/coding.md`): the protocol name appears only in the module docstring mapping and its own docstring, so no production caller; `MemoryDeleteResult` had one consumer, `scripts/db/store_impl.py:19`, which plan row 4 removes. Both removed, with the mapping line and the now-unused `from dataclasses import dataclass`; no replacement symbol, alias or re-export. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-010844 | 20261205-010844 | Companion `tests/db/test_db_store_impl.py` is not modified by this row (its `TestSQLiteMemoryDeleteStore` and `TestMemoryDeleteStoreRealSqlite` classes belong to plan row 4). Run at this cycle: ImportError on `MemoryDeleteResult` - recorded red state attributable to plan row 4. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-010844 | 20261205-010844 | Changed file: `scripts/db/store_protocols.py`. ruff format/check, mypy, bandit clean on this member file. Correction: the Compatibility section named the contract `db-only-uses-shared`; the declared contract is `db must not import from agent, mcp_servers, or rag`, and no contract names `agent.memory` (`.importlinter`, 10 contracts) - the claim holds, the name was wrong. Red states from this change: companion ImportError (plan row 4), `scripts/db/__init__.py` exports (plan row 6), `tools/check_db_separation.py` inventory (plan row 8). Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-010844 | 20261205-010844 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-007 (retired protocols, exceptions and package exports)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/db/store_protocols.py`
