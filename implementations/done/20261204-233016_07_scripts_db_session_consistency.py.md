## Goal

Carry out the frozen row 7 change on `scripts/db/session_consistency.py` (Modify): Remove the legacy `memories`/`memory_links` counts from the consistency report.

## Scope
**Release unit**: single atomic cutover

Phase 2 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 7): Modify. Requirement: REQ-006 (the four legacy Memory tables); REQ-011 (retained utilities unchanged). Acceptance criterion: AC-06, AC-11.

## Assumptions

- Verified at the current source: Step 3: `:66`, `:85`, `:90`, `:196-198` read the legacy tables; the file states the legacy orphan count stays reported until the amem008 cutover.
- Verified at the current source: `:200` is the `memories_vec` entry of the same `required_tables` list as `:196-198`, so the citation is incomplete; it is removed with the other three.
- Verified at the current source: the report fields this row stops feeding live in `SessionConsistencyReport` (`scripts/db/models.py:190`, `:192`, `:196`), which has no row in the plan's target table, so they are retained at their defaults and `is_consistent` and `scripts/db/recovery_verification.py:133-134` are unchanged. Decided by the caller at this cycle.

## Design decisions

- Deletion-first: the retired protocol and its implementation are removed instead of being re-pointed at a canonical store protocol, since the zero-caller `rg` re-check confirms no production caller.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/db/session_consistency.py`

### Procedure
- Remove the legacy `memories`/`memory_links` counts from the consistency report.
- Apply the change at `scripts/db/session_consistency.py:66`, `scripts/db/session_consistency.py:85`, `scripts/db/session_consistency.py:90`, `scripts/db/session_consistency.py:196-198`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3: `:66`, `:85`, `:90`, `:196-198` read the legacy tables; the file states the legacy orphan count stays reported until the amem008 cutover.
- Companion test coverage: `tests/db/test_session_consistency.py`.

### Companion test files
- `tests/db/test_session_consistency.py`
  - Procedure: Remove the orphan `memory_links` case (frozen row 98, Modify), and the `memories_vec` plain stand-in entry that the changed DDL no longer declares.
  - Validation: `uv run pytest tests/db/test_db_store_impl.py tests/db/test_db_maintenance.py tests/db/test_session_consistency.py tests/db/test_recovery_drill.py tests/integration/test_session_sqlite.py tests/integration/test_session_recovery.py`, plus `uv run pytest tests/db/test_session_consistency.py -q`

## Compatibility considerations

Import-linter reports no contract naming `agent.memory`, so a package deletion cannot break a declared boundary; the `db must not import from agent, mcp_servers, or rag` contract still holds after the protocol removal.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/db/test_db_store_impl.py tests/db/test_db_maintenance.py tests/db/test_session_consistency.py tests/db/test_recovery_drill.py tests/integration/test_session_sqlite.py tests/integration/test_session_recovery.py`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `scripts/db/session_consistency.py` contains no reference to the retired names this row is responsible for, and AC-06, AC-11 hold.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The canonical exports and protocols that stay in `scripts/db/`, and the gate read-back that modifies no file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-075545 | 20261205-075545 | Verified at source: `:66` memories count, `:85` and `:90` the orphan memory_links count and pairs, `:196-198` the required_tables entries. Added by this cycle: `:200` `memories_vec` is in the same required_tables list as `:196-198` and was removed with them (the plan citation omits it). Report fields are retained per the caller decision because `SessionConsistencyReport` lives in `scripts/db/models.py`, which has no plan row: the collectors return 2-tuples now and the retained fields stay at 0/None. Stale claims corrected in the module docstring, `_check_canonical_relations`, `check_session_consistency` and the fingerprint docstring (the name-only sentence named `memories_vec`/`memories_fts`); `is_consistent` and `scripts/db/recovery_verification.py:133-134` unchanged. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-075545 | 20261205-075545 | Companion `tests/db/test_session_consistency.py` (plan row 98, Modify): `test_orphaned_memory_links_detected` and `test_legacy_orphan_memory_link_still_reported` removed, with the now-unused `memories_vec` plain stand-in entry in `_VEC0_PLAIN_SUBSTITUTES` (the changed DDL no longer declares that table). The asserts on the retained report fields (`:191` `:192`) stay because the fields stay. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-075545 | 20261205-075545 | Changed files: `scripts/db/session_consistency.py`, `tests/db/test_session_consistency.py`. Companion run 21 passed. ruff format/check, mypy clean on this member file; bandit no findings. Recorded red state (release unit): `tools/check_db_separation.py` exit 1 on the legacy table inventory (plan row 8). Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-075545 | 20261205-075545 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-006 (the four legacy Memory tables); REQ-011 (retained utilities unchanged)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/db/session_consistency.py`, `tests/db/test_session_consistency.py`
