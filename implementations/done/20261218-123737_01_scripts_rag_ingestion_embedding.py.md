# Implementation procedure: scripts/rag/ingestion/embedding.py

## Goal

Receive `ChunkFactory` into `scripts/rag/ingestion/embedding.py` as its own class, delete the pass-through `ChunkFactory._embed_and_store` so `prepare` submits `self._embed_service.embed_and_store` directly, and make the module docstring name both classes (REQ-001, REQ-002, REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit (candidate A of the merge Plan)

## Assumptions
- Verification 20261218 at HEAD `09c92f60d`: superseded on size only — the ingestrev001 batch (`c16f60dca`) and the ingestrev005 batch (`a1eb72837`) grew this file after the 5182 B measurement; live: `EmbeddingService` (class docstring "Generate embeddings for chunk files via external API.") at `:33` and `embed_and_store` live here; the module already imports `time`, `httpx`, `IngestionFailureReason`, `PreparedChunk`, `Path` and defines a module-level `logger` at `:30`; only the `concurrent.futures` import is added by the move. File is 6147 B; merged size about 9.2 KB, far under the 32768 B gate; the file is not in `tools/check_module_size_baseline.txt` (re-confirmed).
- The class being moved (from `scripts/rag/ingestion/chunk_preparation.py`, 3342 B after the landed ingestrev011 batch `20261218-122911` rewrote its docstring): `ChunkFactory` at `:24`, `__init__(embed_service, workers)` at `:27`, `prepare` at `:36` returning the four-element tuple `(prepared_chunks, prepared_paths, failed_paths_with_reasons, embed_failed_count)` with one `ThreadPoolExecutor` per call and `executor.submit(self._embed_and_store, doc_id, path)` at `:46`, the wrapper `_embed_and_store` at `:71-76` (one-statement pass-through, deleted here), `_log_ingest_failure` at `:77` — all shifted +1 line from the recorded anchors by the landed 122911 docstring. The ingestrev008 batch `20261218-120233` has landed (commit `2d6b55bc6`): its seq 04 removed the unreachable `else` re-test branch in `prepare`, so the source file is in its final shape at HEAD; the ingestrev011 batch `20261218-122911` has landed (commit `09c92f60d`) and its preparation wording is carried into the merged module docstring here.
- Landing order (plan Dependencies): satisfied — the ingestrev001 batch `20261218-101924` (`c16f60dca`: the `EmbeddingService` here already carries the read-once callable the factory consumes), ingestrev003 `20261218-104852`, ingestrev005 `20261218-111732` (`a1eb72837`: its worker-count ownership sentence in this module's docstring stays intact), ingestrev007 `20261218-114349`, ingestrev008 `20261218-120233`, ingestrev009 `20261218-121230`, ingestrev010 `20261218-122025` and ingestrev011 `20261218-122911` have all landed before this verification. Within this Plan, candidate A lands as one phase with seq 02, 05, 07, 08.
- Em dash rule (plan Step 2 correction, re-confirmed): `embedding.py` is absent from `tools/check_docstrings_baseline.txt` because its module docstring carries em dashes; the rewritten module docstring must keep at least one em dash or the gate reports a new violation.
- Patch targets: `rag.ingestion.embedding.time.sleep` is patched 3 times in `tests/rag/ingestion/test_ingester.py` and stays resolvable because the merge goes into this module (the direction reason the Issue gives).

## Design decisions
- Copy `ChunkFactory` below `EmbeddingService` unchanged in name, constructor and `prepare` contract (four-element result tuple, one executor per call), with its class docstring kept verbatim (REQ-001, REQ-004). Do not merge the two classes.
- Delete the wrapper and submit `self._embed_service.embed_and_store` directly in `prepare` (REQ-002); the failure vocabulary (`IngestionFailureReason`, reason strings), the caught exception set and the `embed_failed` counting are identical.
- The moved class resolves its logger through this module's existing module-level `logger`; the source file's duplicate `logger = Logger(...)` line is not carried over (the logger name recorded in log records changes from the old module name to `rag.ingestion.embedding` — an accepted consequence of the move, no test asserts the old name).
- Rewrite the module docstring to name both classes while keeping the ingestrev005 ownership sentence and at least one em dash (REQ-004, AC-5). Verification finding 20261218: the ownership sentence currently cites the source module path in parentheses (`ChunkFactory (scripts/rag/ingestion/chunk_preparation.py), the only collaborator that receives it`); after the move `ChunkFactory` is in this module, so the parenthetical path must be dropped from the sentence or the REQ-005 grep read-back fails on this very file.

## Alternatives considered
- Keeping `_embed_and_store` as a thin seam for future hooks: rejected (plan Problem) — it carries nothing the type system does not already provide and forced the re-tests the ingestrev008 Plan removes.
- Moving `EmbeddingService` into a chunk module instead: rejected (plan Risk section) — the `rag.ingestion.embedding.time.sleep` patch targets live here and must keep resolving.

## Implementation
### Target file
`scripts/rag/ingestion/embedding.py`

### Procedure
- Add `from concurrent.futures import ThreadPoolExecutor, as_completed` to the imports; append the final-shaped `ChunkFactory` class (from seq 02's source file) below `EmbeddingService` with the wrapper removed and the `executor.submit` line calling `self._embed_service.embed_and_store` directly; rewrite the module docstring per Design decisions.

### Method
- Plan Phase 1, first document of candidate A: land together with seq 02 (delete), seq 05 (import line) and seq 07/08 (test retargets) in one commit unit, then run the Phase 1 checks before candidate B starts.

### Details
- `rg -n "_embed_and_store" scripts tests` must report nothing after the phase (AC-2); `ChunkFactory` in this file keeps one `ThreadPoolExecutor(max_workers=self._workers)` inside `prepare`.

## Compatibility considerations
- `tests/rag/ingestion/test_ingester.py` and `tests/rag/ingestion/test_rag_ingester.py` exercise `ChunkFactory` (retargeted by seq 07/08 in the same phase); behavior assertions are unchanged (REQ-002).
- Mutation check recorded by the plan (REQ-007): removing the `embed_failed` counting condition in `prepare` must fail the failure-reason test for `ChunkFactory.prepare` added by the ingestrev008 batch; record the failing run as evidence, then restore.
- Coverage: the moved lines are new lines in this module and are measured by `diff-cover` in Phase 4.

## Security considerations
N/A: pure relocation of existing code.

## Rollback considerations
- Reverting the candidate A commit restores the separate module; no data or state is touched.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/embedding.py` | read-back | `rg -n "class ChunkFactory" scripts/rag/ingestion/embedding.py` | Class present below EmbeddingService (AC-1) |
| Wrapper removal | read-back | `rg -n "_embed_and_store" scripts tests` | No hits (AC-2) |
| Behavior | regression | `uv run pytest tests/rag/ingestion -q` | Green, count unchanged (AC-2, AC-6) |
| Patch targets and imports | static gates | `uv run python tools/check_mock_patch_targets.py`; `PYTHONPATH=scripts uv run lint-imports` | Clean (AC-5) |
| Docstrings and sizes | gates | `uv run python tools/check_docstrings.py`; `uv run python tools/check_module_size.py` | No new violation; baseline unchanged; size under gate (AC-5) |
| Mutation check | evidence | temporary removal of the `embed_failed` counting condition | Failure-reason test fails, then restore (REQ-007) |

## Completion criteria
- `ChunkFactory` lives in this module as its own class with unchanged contract minus the wrapper, `prepare` submits the service method directly, the module docstring names both classes with an em dash kept, and the gates and test counts are unchanged (REQ-001, REQ-002, REQ-004, AC-1, AC-2).

## Out of Scope
- The old module's deletion (seq 02), import lines elsewhere (seq 05, 07, 08), candidate B (seq 03, 04, 06, 09), docs (seq 10, 11), the worker-count ownership sentence (ingestrev005 batch), class renames or signature changes (REQ-004).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| Implement the change described in Implementation > Procedure/Method/Details (candidate A) | Completed | 20261218-233704 | 20261218-233704 | mutation check (REQ-007): embed_failed counting removed in moved prepare -> test_prepare_records_failure_reason_strings failed (1 failed); restored identical, 1 passed | mutation check (REQ-007): embed_failed counting removed in moved prepare -> test_prepare_records_failure_reason_strings failed (1 failed); restored identical, 1 passed | reconciliation finding: the ingestrev011 prerequisite was already satisfied at execution time (09c92f60d landed the post-merge wording); em dash kept, duplicate logger line not carried over |
| 2 | N/A: pure move, no new tests; retargeted tests belong to seq 07 | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs handled by seq 10, 11 |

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
- **Requirement ID**: `REQ-001` (class moved, contract unchanged); `REQ-002` (wrapper deleted, direct submit); `REQ-004` (no rename, no signature change)
- **Source issue**: issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-181311_ingestrev012_merge-small-ingestion-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-123737
- **Related target files**: `scripts/rag/ingestion/embedding.py`
