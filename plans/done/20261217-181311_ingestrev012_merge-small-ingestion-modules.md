## Goal
- Merge the two ingestion module pairs that are one concern split across two files with a one-way import (`chunk_preparation.py` into `embedding.py`, `document_persistence.py` into `document_manager.py`), delete the pass-through `ChunkFactory._embed_and_store`, keep every class, name and signature, and record the 2 KB sweep result so it is not repeated.

## Priority
Low

## Scope
- **In-Scope** (Options A and B of the Issue, recommendation taken in UNK-01; Option C is rejected):
  - Candidate A: move `ChunkFactory` into `scripts/rag/ingestion/embedding.py` as a separate class, delete `scripts/rag/ingestion/chunk_preparation.py`, delete `ChunkFactory._embed_and_store` and submit `self._embed_service.embed_and_store` directly; retarget the 11 tests that call the wrapper.
  - Candidate B: move `DocumentStore` into `scripts/rag/ingestion/document_manager.py` as a separate class, delete `scripts/rag/ingestion/document_persistence.py`, drop the `DocumentStore` to `DocumentManager` import.
  - Update every import site (`ingester.py`, `transaction_commit.py`, three test modules) and the two docs that cite a merged path; record the sweep measurements and the rejected candidates in the ingester doc.
- **Out-of-Scope**: merging any class into another class, renaming a class or changing a public signature; the rejected candidates (`__init__.py`, `etag_manager.py` into `document_manager.py`, `chunk_grouping.py` into `transaction_commit.py`, `pipeline_utils.py`, the crawler batch modules and the chunk batch modules); a numeric size policy (UNK-02); worker-count ownership, shared freshness read and unreachable-branch removal (ingestrev005, ingestrev003, ingestrev008, performed by their Plans first); a merge tool in `tools/`; `.importlinter` and `tools/check_module_size_baseline.txt` (no change expected).
- **Dependencies**: after the Plans that change the code being moved, so the moved code is already in its final shape and is moved once: ingestrev001 (read-once callable on `EmbeddingService`), ingestrev003 (freshness read, `DocumentStore` signature), ingestrev005 (worker ownership, whitespace failure), ingestrev007 (commit result type and the `DocumentStore` rename), ingestrev008 (unreachable branches in `prepare`) and ingestrev011 (docstrings of the four modules).
  - **Depends on**: plans/20261217-175223_ingestrev001_duplicate-chunk-artifact-parsing.md | phase all | the moved `EmbeddingService` and `ChunkFactory` must already carry the read-once callable
  - **Depends on**: plans/20261217-175723_ingestrev003_freshness-query-duplication.md | phase all | the moved `DocumentStore` and `DocumentManager` must already carry the shared freshness read and the reduced signatures
  - **Depends on**: plans/20261217-180140_ingestrev005_embedding-service-dead-workers.md | phase all | the worker count has one owner before `ChunkFactory` moves next to `EmbeddingService`
  - **Depends on**: plans/20261217-180501_ingestrev007_dead-commit-parameters.md | phase all | the `DocumentStore` method rename and the commit result type are settled before the move
  - **Depends on**: plans/20261217-180645_ingestrev008_unreachable-defensive-paths.md | phase all | the unreachable branches in `ChunkFactory.prepare` are gone before it moves
  - **Depends on**: plans/20261217-181129_ingestrev011_module-docstring-class-miscount.md | phase all | the docstrings of the four modules are final; this Plan merges them

## Background
The ingestion package was split out of `ingester.py` into one module per extracted class. Two pairs are one concern across two files: `chunk_preparation.py` (`ChunkFactory`) imports `EmbeddingService` from `embedding.py` and only submits `EmbeddingService.embed_and_store` to a thread pool through a one-statement pass-through; `document_persistence.py` (`DocumentStore`) imports `DocumentManager` from `document_manager.py` and receives it as a required collaborator. Neither imports in the opposite direction.

Verified at the evidence revision (sizes by `wc -c`): `__init__.py` 90 B, `document_persistence.py` 3347 B, `chunk_preparation.py` 3615 B, `embedding.py` 5282 B, `document_manager.py` 6251 B, `etag_manager.py` 6756 B, `transaction_commit.py` 5342 B, `chunk_grouping.py` 4338 B. Merged sizes would be about 8.9 KB and 9.6 KB against the 32768 B gate; no ingestion module is in `tools/check_module_size_baseline.txt`.

Import sites (`rg -n "chunk_preparation|document_persistence" scripts tests docs`): `ingester.py` (two imports), `transaction_commit.py` (`DocumentStore`), `tests/rag/ingestion/test_ingester.py` (two), `tests/rag/ingestion/test_rag_ingester.py` (two), `tests/rag/ingestion/test_ingestion_freshness.py` (one import and one comment), docs `rag_02_04` (the parallel embedding bullet) and `rag_05_05` (the `lang` allowed-set row). `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` names neither module. No `.importlinter` contract is module-level inside `rag.ingestion`.

Step 2 corrections to the Issue's wording:
- The Issue says the eleven `ChunkFactory(...)` constructions compile unchanged apart from the import line. The construction is unchanged, but eleven tests also call the private wrapper `factory._embed_and_store(doc_id, path)` (`tests/rag/ingestion/test_ingester.py`, the "_embed_and_store()" test class), so deleting the wrapper requires retargeting those 11 calls to `EmbeddingService.embed_and_store`, which they already exercise through the factory's service. `ChunkFactory(` has 12 occurrences (11 in tests, 1 in `ingester.py`); `DocumentStore(` has 64.
- The Issue's "add one test for the `(path, reason)` pair" is already added by the ingestrev008 Plan (the failure-reason string test for `ChunkFactory.prepare`); this Plan adds no new test and reuses that one for the mutation check. After the ingestrev008 Plan the failure branch is the `else` of the `PreparedChunk` test, so the Issue's mutation check on an `isinstance(result, IngestionFailureReason)` branch applies to that `else` and to the `embed_failed` counting condition.
- `docs/21_rag/rag_05_05-constraints-reference.md` also cites `document_persistence.py` (the `lang` allowed-set row), which the Issue omits.
- `tools/check_docstrings.py` accepts a docstring with an em dash anywhere in its text; the neighbouring ingestrev011 Plan keeps the baselined violations as they are, and neither deleted module is in the baseline, so no baseline change is expected; `uv run python tools/check_docstrings.py` after the move confirms it.
- The tests that patch `rag.ingestion.embedding.time.sleep` keep resolving because the merge goes into `embedding.py` (the reason the Issue gives for the direction).
- `uv run mypy scripts` reports 503 source files and the ingestion tests collect 530 tests at HEAD `632771286`; the merge removes two modules, so the mypy count becomes 501.
- Re-verification 20261218 (all twenty-one recorded files unchanged since the evidence revision): recorded baselines corrected against current HEAD — `uv run mypy scripts` reports 500 source files, so the merge takes it to 498; `tests/rag/ingestion` collects 563 tests (unchanged by this Plan). Anchors re-confirmed: `ChunkFactory(` still has 12 occurrences (11 in `tests/rag/ingestion/test_ingester.py`, 1 in `ingester.py`); `factory._embed_and_store(doc_id, path)` is called 11 times (`:304-521`); the wrapper def is at `chunk_preparation.py:77` and the single `executor.submit(self._embed_and_store, ...)` call at `:45`; the import-site inventory is exact (repo-wide name sweep: only the nine code/test files listed plus the two docs name `chunk_preparation` or `document_persistence`). The recorded `DocumentStore(` count of 64 holds but breaks down as 49 in the ingestion scope plus 14 in `tests/db/test_db_store_impl.py` and 1 in `scripts/db/store_protocols.py` — a distinct db-layer `DocumentStore` that never imports `document_persistence`, so those sites are not touched. Docstring baseline re-confirmed: of the four merged-pair modules only `rag/ingestion/document_manager.py` is baselined (`missing separator`); `embedding.py`, `chunk_preparation.py` and `document_persistence.py` are absent because their docstrings already carry an em dash — `embedding.py`'s merged docstring must keep an em dash and `document_manager.py`'s must not gain one. `.importlinter` has no `rag.ingestion` contract; no ingestion module is in `tools/check_module_size_baseline.txt`; `rag.ingestion.embedding.time.sleep` is patched 3 times in `test_ingester.py` and `import time` stays in `embedding.py`. Sizes re-measured unchanged (5282 / 3615 / 6251 / 3347 B). Import detail corrected: `document_manager.py` already imports `sqlite3` and `SQLiteHelper`, so candidate B adds only the `_VALID_LANGS` constant; `embedding.py` already imports `PreparedChunk`, `httpx` and `IngestionFailureReason`, so candidate A adds only the `concurrent.futures` import. UNK-04 resolved: `deploy/deploy.sh` uses `rsync -av --delete` for `scripts/` and `docs/`, so the deleted modules are removed from the deployed tree on the next deploy. Mutation evidence corrected at this re-verification: no test exercises the `DocumentStore.validate_lang` ValueError path (`rg validate_lang tests` finds nothing; the `lang` allowed set is enforced and tested at the crawler `parse_targets_file` boundary in `tests/rag/ingestion/test_crawler_targets_file.py:47-53`), so mutation #2 targets the `get_or_create` case discrimination, covered by the four-case freshness tests at `tests/rag/ingestion/test_ingestion_freshness.py:166-259`. The dependent Plans are archived with their procedure batches — ingestrev001 `20261218-101924`, ingestrev003 `20261218-104852`, ingestrev005 `20261218-111732`, ingestrev007 `20261218-114349`, ingestrev008 `20261218-120233`, ingestrev011 `20261218-122911` — this Plan lands after all six; at archive time the ingestrev008 batch had additionally already landed at HEAD (commit `2d6b55bc6`), so the `ChunkFactory` code to move is in its final shape and the wrapper-call line anchors shifted slightly (`:304-587` in `test_ingester.py`, 13 `ChunkFactory(` constructions after 008's two `prepare` tests); seq 01, 02, 07 of the procedure batch carry the re-confirmed anchors.

## Problem
- Two module boundaries are not concern boundaries: a one-way import and a pass-through method carry what the type system already provides, and the indirection forced the unreachable re-tests that the ingestrev008 Plan removes.
- No document or gate encourages or forbids small modules; the 2 KB sweep has to be recorded or the next review re-measures the same files.
- Ownership questions (worker count, freshness read) are harder to settle when the owners live in sibling files that depend on each other.

## Reason for Change
- Fewer files where the split adds only indirection, while keeping the splits that encode a boundary (transaction versus routing, grouping versus commit, ETag decisions versus document rows).
- The freshness read of the ingestrev003 Plan gets one owning module for the document row lifecycle.

## Implementation Intent
Pure moves of final-shaped code, one candidate per phase, each with the suite green (UNK-01, recommendation taken: Options A and B; Option C is not taken because no document states a one-class-per-file rule). Candidate A first: copy `ChunkFactory` below `EmbeddingService` in `embedding.py`, delete the wrapper, retarget the 11 wrapper tests, update the imports, delete the module. Candidate B next. Never merge two classes into one; no rename; no signature change. The merged modules keep each class's docstring; the module docstrings of `embedding.py` and `document_manager.py` name both classes (without em dashes where the file is baselined). Record the sweep result (sizes, the rejected candidates and the reason for each) in the ingester doc so it is not repeated, without a numeric policy (UNK-02).

## Requirements
- `REQ-001`: `ChunkFactory` lives in `scripts/rag/ingestion/embedding.py` as its own class with its unchanged constructor and `prepare` contract (the four-element result tuple, one executor per call); `scripts/rag/ingestion/chunk_preparation.py` is deleted; `ingester.py` and the tests import `ChunkFactory` from `rag.ingestion.embedding`.
- `REQ-002`: `ChunkFactory._embed_and_store` is deleted and `prepare` submits `self._embed_service.embed_and_store` directly; the 11 tests that called the wrapper call `EmbeddingService.embed_and_store` on the service they already build; no behavior assertion changes.
- `REQ-003`: `DocumentStore` lives in `scripts/rag/ingestion/document_manager.py` as its own class with its unchanged constructor taking a `DocumentManager`; `scripts/rag/ingestion/document_persistence.py` is deleted; `ingester.py`, `transaction_commit.py` and the three test modules import it from `rag.ingestion.document_manager`; the import from `document_manager` disappears from the moved code.
- `REQ-004`: No class is renamed or merged into another; no public signature changes; `.importlinter` and the module-size baseline are unchanged; the failure-reason vocabulary and the executor semantics are unchanged.
- `REQ-005`: `rg -n "chunk_preparation|document_persistence|_embed_and_store" scripts tests docs` returns nothing except historical statements the ingester doc makes about the merge itself; `uv run python tools/check_mock_patch_targets.py`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_docstrings.py` and `uv run python tools/check_module_size.py` are clean.
- `REQ-006`: Docs: `rag_02_04` and `rag_05_05` cite the surviving modules; `rag_02_04` records the sweep (module sizes, the two merges, the rejected candidates with reasons) as a measurement without a threshold.
- `REQ-007`: Mutation checks recorded as evidence: removing the `embed_failed` counting condition in `prepare` fails the failure-reason test added by the ingestrev008 Plan; breaking the moved `DocumentStore.get_or_create` case discrimination (always returning the skip case) fails the four-case freshness tests (the original formulation, breaking `validate_lang`, was found at the 20261218 re-verification to have no covering test: the `validate_lang` ValueError raise is a second-layer guard tested nowhere directly, the `lang` allowed set being enforced at the crawler targets-parse boundary).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/embedding.py` | Modify | Receive `ChunkFactory`; module docstring names both classes | REQ-001, REQ-002, REQ-004; AC-1, AC-2 | Verified: 5282 B; nothing in it imports `chunk_preparation`; `rag.ingestion.embedding.time.sleep` patch targets live here (checked in Step 3) | `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingester.py` | Verified |
| `scripts/rag/ingestion/chunk_preparation.py` | Delete | Source of candidate A | REQ-001, REQ-005; AC-1 | Verified: 3615 B; one class; `_embed_and_store` is a one-statement pass-through; imports `EmbeddingService` only (checked in Step 3) | same as above | Verified |
| `scripts/rag/ingestion/document_manager.py` | Modify | Receive `DocumentStore`; module docstring names both classes | REQ-003, REQ-004; AC-3 | Verified: 6251 B; imports nothing from `document_persistence.py` (checked in Step 3) | `tests/rag/ingestion/test_ingestion_freshness.py`, `tests/rag/ingestion/test_ingester.py` | Verified |
| `scripts/rag/ingestion/document_persistence.py` | Delete | Source of candidate B | REQ-003, REQ-005; AC-3 | Verified: 3347 B; one class; imports `DocumentManager`; importers are `ingester.py` and `transaction_commit.py` in scripts (checked in Step 3) | same as above | Verified |
| `scripts/rag/ingestion/ingester.py` | Modify | Import lines for `ChunkFactory` and `DocumentStore` | REQ-001, REQ-003; AC-1, AC-3 | Verified: imports `ChunkFactory` from `chunk_preparation` and `DocumentStore` from `document_persistence`; 26691 B (checked in Step 3) | `tests/rag/ingestion/test_rag_ingester.py` | Verified |
| `scripts/rag/ingestion/transaction_commit.py` | Modify | Import line for `DocumentStore` | REQ-003; AC-3 | Verified: imports `DocumentStore` from `document_persistence` (checked in Step 3) | `tests/rag/ingestion/test_ingester.py` | Verified |
| `tests/rag/ingestion/test_ingester.py` | Modify | Import lines; retarget the 11 wrapper calls | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | Verified: imports both modules; `factory._embed_and_store(doc_id, path)` is called 11 times (checked in Step 3) | itself | Verified |
| `tests/rag/ingestion/test_rag_ingester.py` | Modify | Import lines | REQ-001, REQ-003; AC-1, AC-3 | Verified: imports both modules (checked in Step 3) | itself | Verified |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Modify | Import line and one comment that names the old module | REQ-003, REQ-005; AC-3 | Verified: imports `DocumentStore` from `document_persistence`; a comment names the file (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify | Parallel embedding bullet cites the surviving module; sweep record | REQ-006; AC-5 | Verified: the parallel embedding bullet cites `chunk_preparation.py` (checked in Step 3) | N/A (doc confirmation) | Verified |
| `docs/21_rag/rag_05_05-constraints-reference.md` | Modify | The `lang` allowed-set row cites the surviving module | REQ-006; AC-5 | Verified: cites `document_persistence.py` `DocumentStore.validate_lang()` (checked in Step 3) | N/A (doc confirmation) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `.importlinter` | Contracts are package-level; confirms no edit | REQ-004 |
| `tools/check_module_size_baseline.txt` | No ingestion module is listed; confirms no edit | REQ-004 |
| `tools/check_mock_patch_targets.py` | Gate that keeps patch targets resolvable after the move | REQ-005 |
| `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` | Read back: names neither module; no edit | REQ-006 |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | Read back: no merged module path; no edit | REQ-006 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n "chunk_preparation" scripts tests docs` reports nothing; `ChunkFactory` imports from `rag.ingestion.embedding` work; the file is gone.
- `AC-2` (REQ-002): `rg -n "_embed_and_store" scripts tests` reports nothing; the 11 retargeted tests pass with unchanged assertions.
- `AC-3` (REQ-003): `rg -n "document_persistence" scripts tests docs` reports nothing; the file is gone; `DocumentStore` imports from `rag.ingestion.document_manager`.
- `AC-4` (REQ-004, REQ-007): class names, constructors and signatures are unchanged (`git diff` shows moved definitions only plus the wrapper deletion); the two mutation checks fail as stated.
- `AC-5` (REQ-005, REQ-006): `uv run python tools/check_mock_patch_targets.py`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_docstrings.py`, `uv run python tools/check_module_size.py` and `uv run python tools/check_docs_consistency.py` are clean; the docs read back intent-level.
- `AC-6` (all): `uv run pytest tests/rag -q` green with the pre-merge test count; `uv run mypy scripts` reports two source files fewer; `uv run ruff check`.

## Tests
- No new test (pure move). The failure-reason test added by the ingestrev008 Plan covers the `(path, reason)` pair and the `embed_failed` count after the wrapper removal.
- Retargeted: the 11 `_embed_and_store` tests in `tests/rag/ingestion/test_ingester.py` call `ingester._embedding_service.embed_and_store(doc_id, path)`; their patches (`ingester._client.post`, `rag.ingestion.ingester.SQLiteHelper`, `rag.ingestion.embedding.time.sleep`) are unchanged.
- Counts: the collected test count of `uv run pytest tests/rag -q` before and after the merge is equal.
- Mutation checks recorded as evidence: remove the `embed_failed` increment condition in `prepare`; break the `get_or_create` case discrimination (always return `(None, True, False)`) — the 20261218 re-verification retargeted this mutation because no test exercises the `validate_lang` ValueError path.
- Coverage: the moved code is measured by `diff-cover` as new lines in the target modules.

## Documentation Impact
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`: the parallel embedding bullet cites `embedding.py`; a short measurement record of the sweep (sizes, the two merges, the rejected candidates and the reason for each, no threshold).
- `docs/21_rag/rag_05_05-constraints-reference.md`: the `lang` row cites `document_manager.py`.
- `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` and `docs/21_rag/rag_05_04-error-handling-reference.md`: read back, no edit.
- Intent-level wording; no line numbers.

## Assumptions
- Options A and B are taken because the shape after the neighbouring Plans is one concern per pair; no document states a one-class-per-file rule (UNK-01).
- The merged modules stay far under the 32768 B gate (about 9 to 10 KB), so no size baseline changes.
- `ChunkFactory` stays a separate class: chunk writing is owned by `chunk_splitter.py` (the ingestrev011 Plan states it), so the name question is not decided here (UNK-03).
- Step 8b overlap judgments: this Plan depends on ingestrev001, 003, 005, 007, 008 and 011 (structured dependencies) and moves their final-shaped code; ingestrev002, 004, 006, 009 and 010 edit statements in `etag_manager.py`, `chunk_grouping.py`, `document_manager.py` (statement level), `ingester.py`, `transaction_commit.py` and `file_routing.py`; the module-level moves here do not touch the same statements: compatible; the ingestrev004 Plan edits `document_manager.py` and `transaction_commit.py` statements and lands before or after without conflict because the move relocates whole definitions.
- `scripts/`, `tests/` and `docs/` are rsynced whole by `deploy/deploy.sh`; deleted modules disappear from the deployed tree on the next deploy only if the deploy removes extraneous files (UNK-04).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Is one-class-per-file a standing rule, or is module-per-concern descriptive of a past refactor? | No document states a module-count rule; only a maximum-size gate exists | Recommendation recorded and taken: no such rule; merge candidates A and B (Options A and B) | False |
| UNK-02 | Should the 2 KB sweep become a documented policy with a threshold? | A numeric threshold needs approval (SHARED-006) | Recommendation recorded and taken: record the measurement only, no threshold | False |
| UNK-03 | Will `ChunkFactory` ever write chunk artifacts (making the merge wrong)? | The chunk batch's review of `chunk_splitter.py` answers it | Recommendation recorded and taken: chunk writing stays in `chunk_splitter.py`; the merge keeps the class separate so reversing it is a move | False |
| UNK-04 | Does `deploy/deploy.sh` remove files deleted from `scripts/` on the target? | None outstanding | Resolved at the 20261218 re-verification: `deploy/deploy.sh` uses `rsync -av --delete` for `scripts/` and `docs/`, so the deleted modules disappear from the deployed tree on the next deploy; the hand-off step still confirms the flags are unchanged at deploy time | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/embedding.py` | Modify | Medium: receives a class | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/chunk_preparation.py` | Delete | Medium: module deleted | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/document_manager.py` | Modify | Medium: receives a class | 0 | High (94% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/document_persistence.py` | Delete | Medium: module deleted | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/ingester.py` | Modify | Low: import lines | 4 | High (98% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/transaction_commit.py` | Modify | Low: one import | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingester.py` | Modify | Low: imports and 11 retargeted calls | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_rag_ingester.py` | Modify | Low: imports | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Modify | Low: import and comment | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify | Low: prose | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_05-constraints-reference.md` | Modify | Low: one citation | 2 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: eleven target rows, two deleted modules and moved definitions; the four Path B analyses ran per `skills/issue-to-plan/workflow-path-b.md`.
- Import graph: after the move `embedding.py` gains only the `concurrent.futures` import (`httpx`, `PreparedChunk` and `IngestionFailureReason` are already imported there); `document_manager.py` gains only the `_VALID_LANGS` constant (`sqlite3` and `SQLiteHelper` are already imported there); no new first-party edge; the former `document_persistence` to `document_manager` edge disappears; no cycle (nothing in `embedding.py` or `document_manager.py` imports the other moved class's old module).
- Consumer scan: `ChunkFactory` is constructed in `ingester.py` and tests; `DocumentStore` in `ingester.py`, `transaction_commit.py` and tests; patch targets `rag.ingestion.ingester.SQLiteHelper` and `rag.ingestion.embedding.time.sleep` keep resolving; `check_mock_patch_targets.py` guards the rest.
- Data ownership: unchanged; the moves relocate definitions.
- Error handling: unchanged; the `prepare` exception set and failure strings are identical.
- Operational dependency inspection: deleted modules on the deployed tree (UNK-04); `-m rag.ingestion.ingester` still resolves; no service entry names a merged module (`rg` over `deploy/` finds none).
- Predictable fallout checks: `radon` complexity of the moved methods unchanged; `vulture` finds no new unused name; module sizes about 8.9 KB and 9.6 KB; mypy source count drops by two; docs consistency checks compare cited paths against files that must exist.
- Release units: none; each phase leaves the suite green.

## Implementation steps
1. **Phase 1: Candidate A, move and wrapper removal**
   - [ ] Move `ChunkFactory` into `scripts/rag/ingestion/embedding.py`, delete `_embed_and_store`, submit `self._embed_service.embed_and_store` directly, delete `scripts/rag/ingestion/chunk_preparation.py`; update the imports in `scripts/rag/ingestion/ingester.py`, `tests/rag/ingestion/test_ingester.py` and `tests/rag/ingestion/test_rag_ingester.py`; retarget the 11 wrapper tests; run `uv run pytest tests/rag/ingestion -q` and `uv run python tools/check_mock_patch_targets.py` (REQ-001, REQ-002, REQ-004).
2. **Phase 2: Candidate B, move**
   - [ ] Move `DocumentStore` into `scripts/rag/ingestion/document_manager.py`, delete `scripts/rag/ingestion/document_persistence.py`; update the imports in `scripts/rag/ingestion/ingester.py`, `scripts/rag/ingestion/transaction_commit.py` and the three test modules including the comment in `tests/rag/ingestion/test_ingestion_freshness.py`; run the ingestion tests (REQ-003, REQ-004).
3. **Phase 3: Documentation**
   - [ ] Update `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` and `docs/21_rag/rag_05_05-constraints-reference.md`; run `uv run python tools/check_docs_consistency.py` and the docs gates (REQ-006).
4. **Phase 4: Verification, mutation checks and deployment hand-off**
   - [ ] Run `uv run pytest tests/rag -q`, `uv run mypy scripts`, `uv run ruff check`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`, `uv run python tools/check_docstrings.py`, `uv run python tools/check_mock_patch_targets.py`, the two mutation checks, the coverage run with `uv run diff-cover --fail-under=90` (`rules/toolchain.md` section 7) (REQ-005, REQ-007).
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` and `docs/` changes: commit and push first, deploying is the user's decision (approval gate); check whether the rsync removes deleted files (UNK-04) (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Ingestion tests | Regression after each move | `uv run pytest tests/rag/ingestion -q` | Green, count unchanged |
| Patch targets and imports | Static gates | `uv run python tools/check_mock_patch_targets.py`; `PYTHONPATH=scripts uv run lint-imports` | Clean |
| Readback | Old names gone | `rg -n "chunk_preparation|document_persistence|_embed_and_store" scripts tests docs` | No hit apart from the sweep record |
| Docstrings and sizes | Gates | `uv run python tools/check_docstrings.py`; `uv run python tools/check_module_size.py` | No new violation; sizes under the gate |
| Whole change | Type, lint, docs, coverage | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_docs_consistency.py`; `uv run pytest tests/rag -q --cov` then `uv run diff-cover --fail-under=90` | Green |

## Risks
- **Risk**: a patch target or an import silently stops resolving → **Mitigation**: `check_mock_patch_targets.py`, lint-imports and the suite run after each phase; the merge goes into `embedding.py` so the `time.sleep` patches keep their target.
- **Risk**: a hidden consumer imports a deleted module (other sessions' branches, scripts outside `scripts/`) → **Mitigation**: `rg` over `scripts`, `tests`, `docs`, `tools`, `deploy` finds only the listed sites; other open Plans that name the old paths are updated by this Plan's dependencies running after them; remaining references surface as import errors in the suite.
- **Risk**: stale deployed copies of the deleted modules → **Mitigation**: unimported, harmless; checked in the hand-off (UNK-04).
- **Risk**: the baseline docstring gate reports a stale or new entry → **Mitigation**: neither deleted module is baselined; the gate runs in Phase 4.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Candidate A, move and wrapper removal | Completed | — | 20261218-222848 |  |
| 2 | Candidate B, move | Completed | — | 20261218-222848 |  |
| 3 | Documentation | Completed | — | 20261218-222848 |  |
| 4 | Verification, mutation checks and deployment hand-off | Completed | — | 20261218-233704 | Verification and both mutation checks complete at the 2026-12-18 full run: gates pass, diff-cover >=90%; the single full-suite failure was a flake (passed on direct re-run). Deployment hand-off executed 2026-12-19 at revision 7997039ca: deploy.sh sync, binaries rebuilt, eventbus restarted after canonical schema re-creation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-123737_01_scripts_rag_ingestion_embedding.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-123737_02_scripts_rag_ingestion_chunk_preparation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-123737_03_scripts_rag_ingestion_document_manager.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-123737_04_scripts_rag_ingestion_document_persistence.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-123737_05_scripts_rag_ingestion_ingester.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261218-123737_06_scripts_rag_ingestion_transaction_commit.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-123737_07_tests_rag_ingestion_test_ingester.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-123737_08_tests_rag_ingestion_test_rag_ingester.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-123737_09_tests_rag_ingestion_test_ingestion_freshness.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-123737_10_docs_21_rag_rag_02_04_ingestion_pipeline-ingester.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-123737_11_docs_21_rag_rag_05_05-constraints-reference.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-181311
- **Evidence revision**: 6327712866db1bcc96324e36068b12f334607a5d
- **Related target files**: `scripts/rag/ingestion/embedding.py`, `scripts/rag/ingestion/chunk_preparation.py`, `scripts/rag/ingestion/document_manager.py`, `scripts/rag/ingestion/document_persistence.py`, `scripts/rag/ingestion/ingester.py`, `scripts/rag/ingestion/transaction_commit.py`, `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/ingestion/test_ingestion_freshness.py`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `docs/21_rag/rag_05_05-constraints-reference.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent Option A (move ChunkFactory into embedding.py) | `scripts/rag/ingestion/embedding.py` | 1 | AC-1, AC-2 | `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingester.py` | Explicit in issue |
| REQ-002 | Implementation Intent Option A (delete the wrapper); the 11 tests that call it are a verification finding | `scripts/rag/ingestion/embedding.py` | 1 | AC-1, AC-2 | `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingester.py` | Confirmed by repository evidence |
| REQ-004 | Constraints (no rename, no signature change, no baseline change) | `scripts/rag/ingestion/embedding.py` | 1 | AC-1, AC-2 | `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingester.py` | Explicit in issue |
| REQ-001 | Implementation Intent Option A (move ChunkFactory into embedding.py) | `scripts/rag/ingestion/chunk_preparation.py` | 1 | AC-1 | N/A | Explicit in issue |
| REQ-005 | Acceptance Criteria (greps and gates clean) | `scripts/rag/ingestion/chunk_preparation.py` | 1 | AC-1 | N/A | Explicit in issue |
| REQ-003 | Implementation Intent Option B (move DocumentStore into document_manager.py) | `scripts/rag/ingestion/document_manager.py` | 2 | AC-3 | `tests/rag/ingestion/test_ingestion_freshness.py`, `tests/rag/ingestion/test_ingester.py` | Explicit in issue |
| REQ-004 | Constraints (no rename, no signature change, no baseline change) | `scripts/rag/ingestion/document_manager.py` | 2 | AC-3 | `tests/rag/ingestion/test_ingestion_freshness.py`, `tests/rag/ingestion/test_ingester.py` | Explicit in issue |
| REQ-003 | Implementation Intent Option B (move DocumentStore into document_manager.py) | `scripts/rag/ingestion/document_persistence.py` | 2 | AC-3 | N/A | Explicit in issue |
| REQ-005 | Acceptance Criteria (greps and gates clean) | `scripts/rag/ingestion/document_persistence.py` | 2 | AC-3 | N/A | Explicit in issue |
| REQ-001 | Implementation Intent Option A (move ChunkFactory into embedding.py) | `scripts/rag/ingestion/ingester.py` | 1, 2 | AC-1, AC-3 | `tests/rag/ingestion/test_rag_ingester.py` | Explicit in issue |
| REQ-003 | Implementation Intent Option B (move DocumentStore into document_manager.py) | `scripts/rag/ingestion/ingester.py` | 1, 2 | AC-1, AC-3 | `tests/rag/ingestion/test_rag_ingester.py` | Explicit in issue |
| REQ-003 | Implementation Intent Option B (move DocumentStore into document_manager.py) | `scripts/rag/ingestion/transaction_commit.py` | 2 | AC-3 | `tests/rag/ingestion/test_ingester.py` | Explicit in issue |
| REQ-001 | Implementation Intent Option A (move ChunkFactory into embedding.py) | `tests/rag/ingestion/test_ingester.py` | 1 | AC-1, AC-2, AC-3 | `tests/rag/ingestion/test_ingester.py` | Explicit in issue |
| REQ-002 | Implementation Intent Option A (delete the wrapper); the 11 tests that call it are a verification finding | `tests/rag/ingestion/test_ingester.py` | 1 | AC-1, AC-2, AC-3 | `tests/rag/ingestion/test_ingester.py` | Confirmed by repository evidence |
| REQ-003 | Implementation Intent Option B (move DocumentStore into document_manager.py) | `tests/rag/ingestion/test_ingester.py` | 1 | AC-1, AC-2, AC-3 | `tests/rag/ingestion/test_ingester.py` | Explicit in issue |
| REQ-001 | Implementation Intent Option A (move ChunkFactory into embedding.py) | `tests/rag/ingestion/test_rag_ingester.py` | 1 | AC-1, AC-3 | `tests/rag/ingestion/test_rag_ingester.py` | Explicit in issue |
| REQ-003 | Implementation Intent Option B (move DocumentStore into document_manager.py) | `tests/rag/ingestion/test_rag_ingester.py` | 1 | AC-1, AC-3 | `tests/rag/ingestion/test_rag_ingester.py` | Explicit in issue |
| REQ-003 | Implementation Intent Option B (move DocumentStore into document_manager.py) | `tests/rag/ingestion/test_ingestion_freshness.py` | 2 | AC-3 | `tests/rag/ingestion/test_ingestion_freshness.py` | Explicit in issue |
| REQ-005 | Acceptance Criteria (greps and gates clean) | `tests/rag/ingestion/test_ingestion_freshness.py` | 2 | AC-3 | `tests/rag/ingestion/test_ingestion_freshness.py` | Explicit in issue |
| REQ-006 | Documentation Impact; rag_05_05 is a second citing document found in verification | `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | 3 | AC-5 | N/A | Confirmed by repository evidence |
| REQ-006 | Documentation Impact; rag_05_05 is a second citing document found in verification | `docs/21_rag/rag_05_05-constraints-reference.md` | 3 | AC-5 | N/A | Confirmed by repository evidence |
| REQ-007 | Testing Expectations (mutation check) | N/A: verification only, no file row | 4 | AC-4 | `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_ingestion_freshness.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-123737 -->
