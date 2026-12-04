## Goal

Carry out the frozen row 7 change on `scripts/db/session_consistency.py` (Modify): Remove the legacy `memories`/`memory_links` counts from the consistency report.

## Scope
**Release unit**: single atomic cutover

Phase 2 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 7): Modify. Requirement: REQ-006 (the four legacy Memory tables); REQ-011 (retained utilities unchanged). Acceptance criterion: AC-06, AC-11.

## Assumptions

- Verified at the current source: Step 3: `:66`, `:85`, `:90`, `:196-198` read the legacy tables; the file states the legacy orphan count stays reported until the amem008 cutover.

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
  - Procedure: Remove the orphan `memory_links` case (frozen row 98, Modify).
  - Validation: `uv run pytest tests/db/test_db_store_impl.py tests/db/test_db_maintenance.py tests/db/test_session_consistency.py tests/db/test_recovery_drill.py tests/integration/test_session_sqlite.py tests/integration/test_session_recovery.py`, plus `uv run pytest tests/db/test_session_consistency.py -q`

## Compatibility considerations

Import-linter reports no contract naming `agent.memory`, so a package deletion cannot break a declared boundary; the `db-only-uses-shared` contract still holds after the protocol removal.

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
- **Requirement ID**: REQ-006 (the four legacy Memory tables); REQ-011 (retained utilities unchanged)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/db/session_consistency.py`, `tests/db/test_session_consistency.py`
