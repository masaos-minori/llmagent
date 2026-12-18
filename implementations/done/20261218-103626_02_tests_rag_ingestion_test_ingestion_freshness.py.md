## Goal

Delete the mirrored TestResolveIncomingGuard from `tests/rag/ingestion/test_ingestion_freshness.py` and add the both-`None` commit-level test (REQ-004, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Corrected 20261218 (adversarial verification): the file is unchanged since the evidence revision `632771286`; TestResolveIncomingGuard spans `:709-797` ending before `TestHandleExistingDocumentHttpValidators` (`:798`) and holds **8** tests, not 7 (stale-keeps-stored, fresh-wins, both-`None` with a stored row, both-`None` without a stored row, no stored row, empty raises, malformed incoming, malformed stored); the file collects 42 tests today. The Validation-plan delta below is corrected to 8 deleted / 2 added. The commit-level anchors `test_fresh_payload_insert_carries_payload_freshness` (`:493`), `test_stale_payload_cannot_regress_stored_freshness` (`:517`), `test_stale_http_commit_skips_replacement` (`:553`) all hold.
- Overlap judgment: `tests/rag/ingestion/test_ingestion_freshness.py` is also targeted by ingestrev003 (DocumentManager freshness-query consolidation) and ingestrev007 (dead commit parameters); their rows sit in other classes (`:798`-area and below) — compatible with deleting `:709-797` and appending one test, recorded in the plan's re-verification notes.
- Measured finding 20261218 (executed probe): the plan's REQ-005 premise is false against live code. `TransactionManager.commit` deletes the stored row (`delete_existing_document`, `transaction_commit.py:76`) before it calls `resolve_incoming` (`:82-84`), so at that call site the stored reads find nothing and `resolve_incoming` always returns the incoming values — including for a both-`None` payload (measured row after commit: `(None, None, 2024-06-20T00:00:00Z)`). The keep-stored branch is unreachable at the commit call site and `resolve_incoming` is currently a redundant guard there (bypass witness: all 573 directory tests still pass with the call removed). Changing the commit order (read-before-delete) would alter production behavior, which is outside this plan's frozen scope; recommended follow-up: file an issue proposing read-before-delete (or removing the redundant call) for owner decision. The tests landed record the measured behavior instead of the plan's assumed behavior.

## Design decisions
- The mirrored unit-level guard cases move to seq 01's single class (MagicMock form); the real-DB semantics that only a commit can prove stay here as one new commit-level test modelled on `test_stale_http_commit_skips_replacement` (plan Tests section).
- New tests assert the measured behavior: a non-forced HTTP payload with both `etag` and `last_modified` `None` takes the replace path, commits, and the incoming values persist (`(None, None, fresh fetched_at)`), plus a second test that pins the commit order itself by calling `resolve_incoming` before and after `delete_existing_document` on a real DB.

## Alternatives considered
- Keeping TestResolveIncomingGuard and deleting TestUpdateEtagGuard instead: rejected — the plan's single owner is `test_ingester_etag_guard.py` (its name already describes the guard); keeping the mirrored class in the freshness file is the duplication the Plan removes.

## Implementation
### Target file
`tests/rag/ingestion/test_ingestion_freshness.py`

### Procedure
- Delete class TestResolveIncomingGuard (`:709-797`) including its `_mgr` helper.
- Add `test_both_none_http_payload_writes_incoming_validators` (corrected 20261218: the plan's `..._preserves_stored_freshness` name and assertion contradicted the live commit order, see Assumptions) in `TestFreshnessAtomicity` next to the existing commit-level cases, using the same seeding helpers `_make_freshness_db` / `_seed_document`: seed a stored row with freshness, run `TransactionManager.commit` with `etag=None, last_modified=None` and a fresh `fetched_at` for a non-`file://` URL, assert the replace ran (not skipped) and the persisted row is `(None, None, incoming fetched_at)`.
- Add `test_resolve_incoming_cannot_see_a_deleted_stored_row`: call `resolve_incoming` on a live seeded row (keeps stored), then after `DocumentManager.delete_existing_document` call it again (returns incoming) — pins the commit-order fact the Assumptions bullet measures.
- Drop imports that become unused after the class deletion (ruff F401 gate); do not touch `TestFreshnessAtomicity` behavior or the classes below `:798`.

### Method
- Phase order: add the new test first (plan Phase 1, green against current code), then delete the mirrored class (plan Phase 2).

### Details
- The both-`None` commit test records the behavior as `transaction_commit.py` actually produces it (delete precedes the guard, so incoming values persist) — no new production behavior; the unit-level keep-stored contract stays pinned in seq 01's class against a live row.

## Compatibility considerations
- AC-3: after this deletion and seq 01's absorption, exactly one class owns the guard matrix.
- AC-4 (corrected 20261218): the plan's phrasing "fails when `resolve_incoming` is bypassed" is unachievable at commit level — the bypass witness (replacing the call with `pass` in `transaction_commit.py`) left all 573 directory tests green, proving the guard is redundant at that call site (see Assumptions). Witness actually recorded: deleting the keep-stored branch inside `resolve_incoming` fails 3 tests — `test_resolve_incoming_cannot_see_a_deleted_stored_row` (this row) plus two guard-matrix tests (seq 01) — then `git checkout` restored the file byte-identically. The both-`None` commit test additionally fails against the read-before-delete behavior change the plan assumed (same root finding). Mutations were evidence only, not committed.

## Security considerations
N/A: test-only change (tmp SQLite fixtures).

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_ingestion_freshness.py` | commit-level integration with SQLite | `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py -q` | Green; both-`None` test passes; TestResolveIncomingGuard absent |
| Suite delta | directory run | `uv run pytest tests/rag/ingestion -q` | Green with the recorded count delta (8 mirrored tests deleted, 2 added; file 36 collected, directory 573) |

## Completion criteria
- TestResolveIncomingGuard no longer exists; the two new tests pass and the keep-stored branch is witnessed failing against its removal (AC-3, AC-4 as corrected above); the REQ-005 behavior discrepancy is recorded in Assumptions for owner follow-up.

## Out of Scope
- The single guard class content (seq 01); `etag_manager.py` deletions (seq 03); docs prose (seq 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-142117 | 20261218-142117 | Files: tests/rag/ingestion/test_ingestion_freshness.py (TestResolveIncomingGuard deleted; 2 tests added to TestFreshnessAtomicity; unused imports dropped by ruff) |
| 2 | Add the commit-level test per Validation plan | Completed | — | 20261218-142117 | file 36 collected (42-8+2); directory 573 passed; AC-4 witnesses: bypass at commit site -> 573 green (guard redundant there); keep-stored branch removal -> 3 failed then byte-identical restore; REQ-005 premise disproved by executed probe (see Assumptions) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-142117 | 20261218-143538 | closes with the end-of-batch full run End-of-batch validation green: full suite 20050 passed / 1 skipped; junit known failures 0; diff-cover: no measurable added production lines (deletions + docstrings only); CI mypy 719 files; lint-imports 10 kept; check_module_size ALL OK; run_validation_gates all Pass |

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
- **Requirement ID**: `REQ-004` (mirrored class deletion); `REQ-005` (both-`None` commit-level test)
- **Source issue**: issues/20261214-215046_ingestrev002_etagmanager-update-unreachable.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175608_ingestrev002_etagmanager-update-unreachable.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-103626
- **Related target files**: `tests/rag/ingestion/test_ingestion_freshness.py`
