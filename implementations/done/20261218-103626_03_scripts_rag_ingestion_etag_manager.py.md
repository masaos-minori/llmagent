## Goal

Delete the unreachable freshness write path (`update`, _update_with_freshness, _log_updated, module logger) from `scripts/rag/ingestion/etag_manager.py` and record the verified caller set in docstrings (REQ-001, REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the file is unchanged since the evidence revision `632771286`; `update` `:31` (logger.info at `:48`), _update_with_freshness `:165` (the module's only `UPDATE documents`), _log_updated `:177` (logger.info at `:179`), `resolve_incoming` `:59`, `is_stale_incoming` `:83`, `_is_stale_update` `:117` (strict comparison at `:150`); `logger` (`:12`) is used only by `update` and _log_updated; file is 6756 B (gate 32768 B). Production caller set re-confirmed: `rg "ETagManager" scripts` shows only `transaction_commit.py` (`:69` `is_stale_incoming`, `:82` `resolve_incoming`).
- Landing order: seq 01/02 retarget the tests first (plan Phase 1 before Phase 2); this deletion must not land before both test rows.

## Design decisions
- The class docstring records the caller set and the "decides, never writes" role (REQ-002); `resolve_incoming`'s docstring states its own validation contract (empty `new_fetched_at` raises `ValueError`; unparseable timestamps raise `InvalidIncomingTimestampError` / `InvalidStoredTimestampError` before any write — there is no write) instead of the "Same guard contract as update()" sentence.
- `import logging`-side effects: removing the module `logger` drops the `shared.logger` import edge (`:10`), shrinking the import graph per the plan's Design; `lint-imports` contracts unaffected (leaf removal).

## Alternatives considered
- Keep `update()` as a repair/backfill API: rejected in the plan (UNK-01 recommendation taken — residue of the raging002 move; a future repair tool should be designed against `resolve_incoming`).

## Implementation
### Target file
`scripts/rag/ingestion/etag_manager.py`

### Procedure
- Delete `update` (`:31-57`), _update_with_freshness (`:165-175`), _log_updated (`:177-183`), the module `logger` (`:12`) and its `from shared.logger import Logger` import (`:10`).
- Rewrite the `ETagManager` class docstring (`:23-24`; corrected 20261218: the class statement sits at `:23` and its one-line docstring at `:24`, not `:22-23`): decides document freshness and never writes; production callers are `is_stale_incoming` and `resolve_incoming`, both from `TransactionManager.commit` (`scripts/rag/ingestion/transaction_commit.py`).
- Remove the "Same guard contract as update()" sentence from `resolve_incoming`'s docstring and state its own validation contract per Design decisions.
- Keep `_incoming_decision`, `is_stale_incoming`, `resolve_incoming`, `_is_stale_update`, `_stored_freshness` and the two exception classes byte-identical (docstrings aside).

### Method
- After deletion, run the AC-1 readback: `rg -n "def update|_update_with_freshness|_log_updated|\.update\(" scripts/rag/ingestion/etag_manager.py` returns no hit.

### Details
- The module shrinks well under the size gate; `vulture` reports nothing new (names removed, none added); `radon cc` reports no C-or-worse block today and the deletions cannot add complexity.

## Compatibility considerations
- `transaction_commit.py` needs no edit: it calls only the two surviving methods (read-back confirms).
- The deleted tests are removed in seq 01 (TestStaleSkipLogLine and the `update()` call sites); this row lands after them so no test references the deleted API at any commit boundary.

## Security considerations
N/A: removal of a write statement; no new surface. The freshness columns remain written only through `DocumentStore.insert` inside the commit transaction (UNK-02 resolved by search).

## Rollback considerations
N/A: revert the commit; the module is unchanged for the live API.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/etag_manager.py` | readback + dependent suites | `rg -n "def update\|_update_with_freshness\|_log_updated" scripts/rag/ingestion/etag_manager.py`; `uv run pytest tests/rag/ingestion/test_ingester_etag_guard.py tests/rag/ingestion/test_ingestion_freshness.py -q` | No hit; green |
| Module gates | Static | `uv run ruff check`; `uv run mypy scripts`; `uv run python tools/check_module_size.py`; `PYTHONPATH=scripts uv run lint-imports` | Green (498 mypy files measured 20261218; plan's 500 predates the ingestrev001 batch) |

## Completion criteria
- AC-1 readback passes; the class docstring names the two production callers; the live API behaves exactly as before (all retargeted tests green).

## Out of Scope
- Test reorganization (seq 01/02); docs prose (seq 04); `_is_stale_update` semantics and the exception design (settled by etagexc01); `transaction_commit.py` code.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-142400 | 20261218-142400 | Files: scripts/rag/ingestion/etag_manager.py (update/_update_with_freshness/_log_updated/logger/Logger import deleted; class + resolve_incoming docstrings rewritten); 6756 -> 5319 B |
| 2 | N/A: tests owned by seq 01/02 | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-142400 | 20261218-143538 | line gates green: AC-1 readback no hit, ruff, mypy scripts 498 files, check_module_size ALL OK, lint-imports 10 kept; directory 573 passed post-deletion; closes with the end-of-batch full run End-of-batch validation green: full suite 20050 passed / 1 skipped; junit known failures 0; diff-cover: no measurable added production lines (deletions + docstrings only); CI mypy 719 files; lint-imports 10 kept; check_module_size ALL OK; run_validation_gates all Pass |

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
- **Requirement ID**: `REQ-001` (delete write path and logger); `REQ-002` (caller set and contract docstrings)
- **Source issue**: issues/20261214-215046_ingestrev002_etagmanager-update-unreachable.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175608_ingestrev002_etagmanager-update-unreachable.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-103626
- **Related target files**: `scripts/rag/ingestion/etag_manager.py`
