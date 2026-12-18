## Goal

Replace the 3-tuple return of `TransactionManager.commit` with a frozen `CommitResult` (new) and delete its unread `prepared_paths` parameter, restating the docstring so it no longer claims a shared contract (REQ-001, REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Adversarial verification 20261218 at HEAD `0ae160159`: the "unchanged since `632771286`" claim is stale — the ingestrev001-004 batches (`c16f60dca`, `710cc9f1b`, `6bf1c3e2d`, `e7bbc494e`) touched the file after that revision — but every anchor holds with a +1 line drift: `prepared_paths` at `:45` (unread in the body), the shared-contract docstring at `:58`, `begin_immediate` at `:60`, the insert re-test at `:62`, the stale guard at `:67-73`, the abort return at `:74`, the `insert` call at `:86-94`, the success return at `:107`. The `Path` import at `:12` is used only by the `prepared_paths` annotation (confirmed by full-file read). File is 5346 B, not 5342 B.
- Original anchors: `commit` at `:39-107` (`prepared_paths` in the signature at `:44`, never read in the body; `begin_immediate` at `:59`; the insert re-test at `:61`; the stale guard at `:66-72`; the abort return `return doc_id, True, False` at `:73`; the `doc_store.insert` call at `:85-94`; the success return `return doc_id, False, False` at `:107`); `radon cc` confirms `commit` at C (12); file is 5342 B.
- `Path` is imported at `:12` only for the `prepared_paths` annotation: removing the parameter makes the import unused (ruff F401), so the import is deleted in the same pass.
- Landing order (plan Dependencies): this row lands in plan Phase 2, after the ingestrev003 batch `20261218-104852` has narrowed the store decision method and `insert` (it removes the `db` and `fetched_at` parameters the `insert` call at `:85-94` passes); re-anchor by function name at implementation time.
- `doc_id` is `int` at both returns: at `:73` only inside the `replace and doc_id is not None` branch; at `:107` after the branch assigns `doc_id = new_doc_id` (`:101`) or after the `doc_id is None or replace` test failed with a non-`None` `doc_id` — mypy sees `int` at both points, which is why the dataclass field is not optional.

## Design decisions
- `CommitResult` (new): a `@dataclass(frozen=True)` in this module with fields `doc_id` and `aborted_stale` (new) — the two positions a caller can actually observe (the first an int row id, the second a bool; the never-set third position disappears; `UNK-01` taken). It lives here because it has one producer and one consumer (`UNK-02` taken); no shared models module is created.
- Docstring restatement (REQ-001): state each field — `aborted_stale=True` means the in-transaction stale guard kept the stored row; `aborted_stale=False` means the group was committed and `doc_id` is the row id written to — and state that this result is `commit`'s own contract, not the decision method's (the "same contract as DocumentStore.get_or_create()" sentence is deleted).
- No branch, condition, delete order or `PreparedChunk.doc_id` rewrite changes (plan Assumptions): the two returns become `CommitResult(doc_id, True)` at `:73` and `CommitResult(doc_id, False)` at `:107`.

## Alternatives considered
- Keeping the tuple and documenting it: rejected in the plan (`UNK-01`) — a tuple position a caller always discards invites a future caller to trust a position that is never set.
- `doc_id: int | None`: rejected — no return path can carry `None` after the insert branch; the stricter type states the guarantee.

## Implementation
### Target file
`scripts/rag/ingestion/transaction_commit.py`

### Procedure
- Add `CommitResult` (new) above `TransactionManager` and extend the `dataclasses` import (`:11`) to `from dataclasses import dataclass, replace as dataclasses_replace`.
- Delete `prepared_paths` from the `commit` signature (`:44`) and the `Path` import (`:12`).
- Replace the docstring (`:55-58`) per Design decisions; replace the two return statements (`:73`, `:107`) with `CommitResult` (new) constructions and the return annotation (`:54`) with `CommitResult` (new).
- Re-anchor by function name; the `begin_immediate`, guard, delete, insert and chunk-rewrite code stays byte-identical.

### Method
- Plan Phase 2; run the ingestion tests right after this file and `scripts/rag/ingestion/ingester.py` (seq 03) change together — they are the only producer/consumer pair.

### Details
- The `insert` call at `:85-94` keeps passing `title`/`chunking_strategy` (its own parameters stay; only the decision method loses them — seq 02).
- Mutation evidence for plan REQ-006 is run at plan Phase 4 against this file (remove `or replace` at `:61`; flip the guard at `:66-72`); the catching tests live in seq 04.

## Compatibility considerations
- `commit_url_group` unpacking (`_, skipped, _ = commit_result`) and `tx_mgr.commit(`'s annotation in `scripts/rag/ingestion/ingester.py` change in seq 03, not here.
- AC-1/AC-2 readbacks: `rg -n "same contract" scripts/rag/ingestion` and `rg -n "prepared_paths" scripts/rag/ingestion/transaction_commit.py` report nothing after the change.
- `radon cc` of `commit` stays at C (12) or lower: no branch is added or removed.

## Security considerations
N/A: contract restatement only; transaction semantics unchanged.

## Rollback considerations
N/A: revert the commit (seq 03 must revert with it — producer and consumer).

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/transaction_commit.py` | integration over in-memory SQLite | `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py -q` | Green; same outcomes as the Phase 1 baseline (AC-5) |
| Readback | rg | `rg -n "same contract" scripts/rag/ingestion`; `rg -n "prepared_paths" scripts/rag/ingestion/transaction_commit.py` | No hits (AC-1, AC-2) |
| Complexity | radon | `uv run radon cc scripts/rag/ingestion/transaction_commit.py -s -n C` | `commit` not above C (12) |
| Gates | Static | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py` | Green |

## Completion criteria
- `commit` returns `CommitResult` (new), has no `prepared_paths` parameter, its docstring states both fields and names no other method's contract, and the freshness suite reports the same outcomes as the characterization baseline (AC-1, AC-2).

## Out of Scope
- `commit_url_group`'s live `prepared_paths` (routing) and its `IntegrityError` handling (seq 03); the decision method (seq 02); the log id (seq 03); test updates (seq 04/05); mutation runs (plan Phase 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Implemented 20261218: mutation witnesses recorded; gates and mypy pass; directory suite 591 passed |
| 2 | N/A: test owners are seq 04/05 | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Implemented 20261218: mutation witnesses recorded; gates and mypy pass; directory suite 591 passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation owned by seq 06/07 |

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
- **Requirement ID**: `REQ-001` (`CommitResult` (new), restated contract); `REQ-002` (dead parameter deleted)
- **Source issue**: issues/20261214-215051_ingestrev007_dead-commit-parameters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180501_ingestrev007_dead-commit-parameters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-114349
- **Related target files**: `scripts/rag/ingestion/transaction_commit.py`
