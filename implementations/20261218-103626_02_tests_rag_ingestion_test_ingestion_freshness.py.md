## Goal

Delete the mirrored `TestResolveIncomingGuard` from `tests/rag/ingestion/test_ingestion_freshness.py` and add the both-`None` commit-level test (REQ-004, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the file is unchanged since the evidence revision `632771286`; `TestResolveIncomingGuard` spans `:709-797` ending before `TestHandleExistingDocumentHttpValidators` (`:798`), and the commit-level anchors `test_fresh_payload_insert_carries_payload_freshness` (`:493`), `test_stale_payload_cannot_regress_stored_freshness` (`:517`), `test_stale_http_commit_skips_replacement` (`:553`) all hold.
- Overlap judgment: `tests/rag/ingestion/test_ingestion_freshness.py` is also targeted by ingestrev003 (DocumentManager freshness-query consolidation) and ingestrev007 (dead commit parameters); their rows sit in other classes (`:798`-area and below) — compatible with deleting `:709-797` and appending one test, recorded in the plan's re-verification notes.

## Design decisions
- The mirrored unit-level guard cases move to seq 01's single class (MagicMock form); the real-DB semantics that only a commit can prove stay here as one new commit-level test modelled on `test_stale_http_commit_skips_replacement` (plan Tests section).
- New test asserts: a non-forced HTTP payload with both `etag` and `last_modified` `None` takes the replace path, commits, and the stored freshness values are preserved (the both-`None` keep-stored contract at commit level).

## Alternatives considered
- Keeping `TestResolveIncomingGuard` and deleting `TestUpdateEtagGuard` instead: rejected — the plan's single owner is `test_ingester_etag_guard.py` (its name already describes the guard); keeping the mirrored class in the freshness file is the duplication the Plan removes.

## Implementation
### Target file
`tests/rag/ingestion/test_ingestion_freshness.py`

### Procedure
- Delete class `TestResolveIncomingGuard` (`:709-797`) including its `_mgr` helper.
- Add one test `test_both_none_http_payload_preserves_stored_freshness` (new) next to the existing commit-level cases (`:493-590` area) using the same seeding helpers `_make_freshness_db` / `_seed_document`: seed a stored row with freshness, run `TransactionManager.commit` with `etag=None, last_modified=None` and a fresh `fetched_at` for a non-`file://` URL, assert the replace happened and the stored `etag`/`last_modified` are preserved per the both-`None` contract.
- Drop imports that become unused after the class deletion (ruff F401 gate); do not touch `TestFreshnessAtomicity` or the classes below `:798`.

### Method
- Phase order: add the new test first (plan Phase 1, green against current code), then delete the mirrored class (plan Phase 2).

### Details
- The both-`None` assertion mirrors `resolve_incoming`'s keep-stored outcome as consumed by `transaction_commit.py:82` — no new production behavior.

## Compatibility considerations
- AC-3: after this deletion and seq 01's absorption, exactly one class owns the guard matrix.
- AC-4: the new test must fail when `resolve_incoming` is bypassed (mutation witness recorded, not committed).

## Security considerations
N/A: test-only change (tmp SQLite fixtures).

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_ingestion_freshness.py` | commit-level integration with SQLite | `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py -q` | Green; both-`None` test passes; `TestResolveIncomingGuard` absent |
| Suite delta | directory run | `uv run pytest tests/rag/ingestion -q` | Green with the recorded count delta (7 mirrored tests deleted, 1 added) |

## Completion criteria
- `TestResolveIncomingGuard` no longer exists; the both-`None` commit-level test passes and is witnessed failing against a bypassed `resolve_incoming` (AC-3, AC-4).

## Out of Scope
- The single guard class content (seq 01); `etag_manager.py` deletions (seq 03); docs prose (seq 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add the commit-level test per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
