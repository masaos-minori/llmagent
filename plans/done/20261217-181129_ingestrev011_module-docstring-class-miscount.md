## Goal
- Make the ingestion package's module docstrings a reliable map: the orchestrator docstring lists exactly the classes `ingester.py` constructs with a matching count, `chunk_preparation.py` stops attributing chunk creation to `ChunkFactory`, and `document_manager.py` and `etag_manager.py` follow the package's shebang and docstring conventions.

## Priority
Low

## Scope
- **In-Scope** (docstring and shebang edits only):
  - `scripts/rag/ingestion/ingester.py`: module docstring lists the seven constructed concern classes (`FileRouter`, `EmbeddingService`, `ChunkGroupingStrategy`, `DocumentManager`, `DocumentStore`, `ChunkFactory`, `TransactionManager`) grouped by where they are constructed, with the count matching the list, and names the per-run read cache as a helper.
  - `scripts/rag/ingestion/chunk_preparation.py`: module docstring describes parallel embedding preparation of already-written chunk artifacts and names `chunk_splitter.py` as the producer.
  - `scripts/rag/ingestion/document_manager.py`: add the package shebang and replace the one-line docstring with the sibling pattern naming its concern.
  - `scripts/rag/ingestion/etag_manager.py`: add the package shebang (the Issue lists only `document_manager.py`; the verification found this second module without one).
- **Out-of-Scope**: any class move, rename or signature change (`ChunkFactory` keeps its name); `DocumentManager`'s class docstring and the `ETagManager` docstrings (ingestrev003 and ingestrev002); the worker-pool ownership sentence in `embedding.py` (ingestrev005); the docstring standard itself (the em-dash format that `tools/check_docstrings.py` checks; 245 grandfathered entries, shrinking them is a separate decision); the `rules/` naming drift the Issue mentions (governance documents).
- **Dependencies**: after the ingestrev005 Plan (the single ownership sentence is written there) and after the ingestrev001 Plan wires the per-run read cache into `ingester.py` (the orchestrator docstring names it). If the ingestrev012 Plan merges `chunk_preparation.py` into another module before this Plan is implemented, the `chunk_preparation.py` row is absorbed into that merge and its wording moves into the merged module's docstring.
  - **Depends on**: plans/20261217-180140_ingestrev005_embedding-service-dead-workers.md | phase 2 | that phase writes the ownership sentence (the `ChunkFactory` owns the worker count) that the `chunk_preparation.py` wording must agree with
  - **Depends on**: plans/20261217-175223_ingestrev001_duplicate-chunk-artifact-parsing.md | phase 3 | that phase adds the per-run read cache to `ingester.py` that the orchestrator docstring names

## Background
The module docstring of `scripts/rag/ingestion/ingester.py` says "Thin orchestrator delegating to 7 concern-specific classes" and lists six names (`FileRouter`, `EmbeddingService`, `ChunkFactory`, `DocumentStore`, `TransactionManager`, `ChunkGroupingStrategy`); `DocumentManager` is missing.

Verified at the evidence revision:
- Seven classes are constructed in `ingester.py`: `EmbeddingService`, `ChunkGroupingStrategy` and `FileRouter` in `RagIngester.__init__`; `DocumentManager` and `DocumentStore` per run in `ingest_all`; `ChunkFactory` per URL group in `ingest_url_group`; `TransactionManager` per commit in `commit_url_group`. Docstring and code disagree by one.
- `chunk_preparation.py` opens with "Isolate chunk creation logic from ingester.py into ChunkFactory class." `ChunkFactory.prepare` creates no chunk: it submits `EmbeddingService.embed_and_store` for each already-written chunk file to a `ThreadPoolExecutor` and sorts the results. Chunk creation is `chunk_splitter.py`.
- `document_manager.py` opens with a docstring whose first line is its own path and whose body is the one line "Document management for RagIngester."

Step 2 corrections to the Issue's wording:
- Two modules lack the `#!/usr/bin/env python3` shebang, not one: `document_manager.py` and `etag_manager.py` (checked with `head -1` over every module in `scripts/rag/ingestion/`; all the others start with it).
- `tools/check_docstrings.py` accepts a module docstring when an em dash appears anywhere in the docstring text and the text starts with `scripts/<path>`; it does not require the `scripts/<path> \u2014 <description>` first line the file header describes. 245 docstrings are grandfathered in `tools/check_docstrings_baseline.txt`. Of the four target modules, `ingester.py` and `document_manager.py` and `etag_manager.py` are baselined as `missing separator` (no em dash in their docstring), while `chunk_preparation.py` is not baselined because its current docstring contains an em dash in its body. Consequences for the edits: the rewritten `ingester.py` and `document_manager.py` docstrings must stay free of em dashes (otherwise the baseline entry becomes stale and the gate fails), and the rewritten `chunk_preparation.py` docstring must keep one em dash (otherwise it becomes a new violation). `uv run python tools/check_docstrings.py` reports "OK - no new violations (245 grandfathered in the baseline)" at the evidence revision. The Issue's baseline step applies only if an edit removes a baselined violation, which this Plan avoids (UNK-01).
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` has no class inventory of the orchestrator (no count and no list), so it needs no edit; `rag_02_01` needs none either.
- `ChunkFactory(` is constructed 11 times in `tests/rag/ingestion/test_ingester.py`, which is why the class keeps its name.
- Two sibling Plans change the neighbours of these docstrings: the ingestrev001 Plan adds a per-run read cache constructed in `RagIngester.__init__` (a memo helper, not a concern class), and the ingestrev005 Plan rewrites the worker-count ownership sentence in `embedding.py`.
- `uv run mypy scripts` reports 503 source files; the ingestion tests collect 530 tests at HEAD `632771286`.
- Re-verification 20261218 (all eighteen recorded files unchanged since the evidence revision except `tools/check_docstrings_baseline.txt`): recorded baselines corrected — `uv run mypy scripts` reports 500 source files, `tests/rag/ingestion` collects 563 tests, and the docstring baseline now carries 240 grandfathered entries (`uv run python tools/check_docstrings.py` prints "OK - no new violations (240 grandfathered in the baseline)"); the five removed baseline lines are unrelated `mcp_servers/` fixes, not ingestion entries. The claims this Plan depends on hold unchanged: `rag/ingestion/document_manager.py`, `rag/ingestion/etag_manager.py` and `rag/ingestion/ingester.py` are still baselined `missing separator`, `chunk_preparation.py` is still absent from the baseline, and `check_docstrings_baseline.txt` must stay unchanged by this Plan. Anchors re-confirmed: `ingester.py` docstring "Thin orchestrator delegating to 7 concern-specific classes" at `:4` listing six names at `:5-6` and the `Pipeline position` line at `:8`; `chunk_preparation.py` docstring "Isolate chunk creation logic from ingester.py into ChunkFactory class." at `:4` with the em-dash ownership sentence at `:6-7`; `document_manager.py` and `etag_manager.py` both open with the docstring opener and no shebang, and a `head -1` sweep over `scripts/rag/ingestion/*.py` finds no third module without a shebang. `ChunkFactory(` is constructed 11 times in `tests/rag/ingestion/test_ingester.py` (re-counted). The dependent plans are archived with their procedure batches: ingestrev005 `20261218-111732` (the ownership sentence) and ingestrev001 `20261218-101924` (the per-run read cache the docstring names); ingestrev008 batch `20261218-120233` edits `chunk_preparation.py` code, this Plan its docstring.

## Problem
- The count and the list disagree in the sentence meant to tell a newcomer how the orchestrator is decomposed; the omitted class is the one whose responsibilities are contested elsewhere in this batch.
- "chunk creation logic" points at the wrong stage; a reader searching for how chunk files are produced finds an executor loop.
- Two modules look outside the package's conventions (no shebang; a docstring that names no concern).

## Reason for Change
- Other Plans of this batch cite module docstrings as the record of intent; docstrings that contradict the code make those decisions guesswork.
- The same correction pattern exists on the query side.

## Implementation Intent
Docstring-only and shebang-only edits, written after the Plans that settle the neighbouring facts (ownership of the worker count; the read cache), so each sentence is written once in its final form and is checkable against a named construction site or method (UNK-02). Keep the package's docstring style (path line, blank line, description); do not move to the em-dash standard (UNK-01).

## Requirements
- `REQ-001`: The `ingester.py` module docstring lists the seven constructed concern classes and the number in its first sentence is seven; it states which are built for the whole `RagIngester` lifetime (`EmbeddingService`, `ChunkGroupingStrategy`, `FileRouter`), per run (`DocumentManager`, `DocumentStore`), per URL group (`ChunkFactory`) and per commit (`TransactionManager`), names the per-run read cache as a helper that is not counted as a concern class, and keeps the line `Pipeline position: crawler -> chunk_splitter -> ingester`.
- `REQ-002`: The `chunk_preparation.py` module docstring says `ChunkFactory` prepares already-written chunk files for insertion by embedding them in parallel, owns the executor, dispatch and result collection, and that the files it consumes are produced by `chunk_splitter.py`; no sentence attributes chunk creation to it; `ChunkFactory` and its class docstring are unchanged.
- `REQ-003`: `document_manager.py` starts with `#!/usr/bin/env python3` and its module docstring follows the sibling pattern ("Isolate ... from ingester.py into DocumentManager class", then the one concern it owns: the existing-document skip/replace decision, document deletion and the post-ingestion consistency report), without restating freshness details that the ingestrev003 Plan assigns to the class docstring.
- `REQ-004`: `etag_manager.py` starts with `#!/usr/bin/env python3`; its docstring text is not otherwise changed here.
- `REQ-005`: The em dash rule of the Background holds: no em dash is written into the `ingester.py` and `document_manager.py` docstrings, and the `chunk_preparation.py` docstring keeps one; no executable line changes; `tools/check_docstrings_baseline.txt` is unchanged; `uv run python tools/check_docstrings.py` reports no new violation and no stale entry.
- `REQ-006`: Every new docstring sentence is checkable against a named construction site or method in the same file or package (recorded in the Implementation notes of the commit); no sentence repeats a claim another Plan rewrites.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/ingester.py` | Modify | Module docstring: seven classes listed by construction site; helper named | REQ-001, REQ-005, REQ-006; AC-1, AC-4 | Verified: six names listed, seven classes constructed (`EmbeddingService`, `ChunkGroupingStrategy`, `FileRouter`, `DocumentManager`, `DocumentStore`, `ChunkFactory`, `TransactionManager`); file is 26691 B, a short docstring growth fits the 6077 B headroom (checked in Step 3) | `tests/rag/ingestion/test_rag_ingester.py` | Verified |
| `scripts/rag/ingestion/chunk_preparation.py` | Modify | Module docstring: parallel embedding preparation; producer named | REQ-002, REQ-005; AC-2, AC-4 | Verified: first docstring line says "chunk creation logic"; `prepare` only dispatches `embed_and_store`; `chunk_splitter.py` writes the chunk files; the class docstring is accurate (checked in Step 3) | `tests/rag/ingestion/test_ingester.py` | Verified |
| `scripts/rag/ingestion/document_manager.py` | Modify | Shebang and sibling-pattern docstring | REQ-003, REQ-005; AC-3, AC-4 | Verified: first line is the docstring opener, no shebang; docstring is one generic line; sibling docstrings name an isolated concern; `missing separator` is baselined for this file and stays (checked in Step 3) | `tests/rag/ingestion/test_ingestion_freshness.py` | Verified |
| `scripts/rag/ingestion/etag_manager.py` | Modify | Shebang | REQ-004, REQ-005; AC-3, AC-4 | Verified: first line is the docstring opener; the only other module of the package without a shebang besides `document_manager.py`; the ingestrev002 and ingestrev003 Plans edit this file's body, not its first line (checked in Step 3) | `tests/rag/ingestion/test_ingester_etag_guard.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_docstrings.py` | Defines the docstring standard and the baseline mechanism; read to confirm the sibling pattern keeps the baselined violation | REQ-005 |
| `tools/check_docstrings_baseline.txt` | 245 grandfathered entries including every ingestion module; must not change | REQ-005 |
| `scripts/rag/ingestion/document_persistence.py` | Sibling docstring pattern ("Isolate document CRUD operations from ingester.py into DocumentStore class") | REQ-003 |
| `scripts/rag/ingestion/chunk_splitter.py` | Producer of the chunk files `ChunkFactory` consumes | REQ-002 |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Read back: no class inventory or count of the orchestrator's classes; no edit | REQ-001 |
| `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` | Read back for the stage descriptions; no edit | REQ-002 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001): the `ingester.py` docstring names seven classes and says seven; `rg -n "concern-specific classes" -A 6 scripts/rag/ingestion/ingester.py` shows all seven names.
- `AC-2` (REQ-002): `rg -n "chunk creation" scripts/rag/ingestion/chunk_preparation.py` returns nothing.
- `AC-3` (REQ-003, REQ-004): `head -1 scripts/rag/ingestion/*.py | sort | uniq -c` shows one shebang line for every module.
- `AC-4` (REQ-005): `git diff` shows docstring and shebang lines only; `uv run python tools/check_docstrings.py` reports no new violation and no stale entry; `tools/check_docstrings_baseline.txt` is unchanged.
- `AC-5` (REQ-006): each new sentence is traceable to a named site (listed in the commit message).
- `AC-6` (all): `uv run pytest tests/rag/ingestion -q` green with an unchanged count; `uv run ruff check`; `uv run mypy scripts`; `uv run python tools/check_module_size.py`.

## Tests
- No new test (docstring wording is not behavior). `uv run pytest tests/rag/ingestion -q` confirms nothing changed; the collected count stays at its value before this Plan.
- Gate check: `uv run python tools/check_docstrings.py` must print the same grandfathered count (240 at the 20261218 re-verification; 245 at the evidence revision) with no new or stale entry; a mutation check is a single deliberate probe: add an em dash to the new `document_manager.py` docstring and confirm the gate reports a stale entry, then remove it.
- Coverage: no executable change; `diff-cover` has nothing to measure for docstring lines.

## Documentation Impact
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` and `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`: read back and left unchanged (no class inventory; the stage descriptions already attribute chunk creation to the splitter).
- No new documents.

## Assumptions
- The package's own docstring style (path line, blank line, description) is kept and the checker's em dash rule is respected as described in the Background; moving modules to the em-dash standard would also have to move the other 14 grandfathered ingestion modules and update the baseline, a separate decision (UNK-01).
- The per-run read cache added by the ingestrev001 Plan is a helper, not a concern class; the docstring count stays seven.
- A shebang on a non-executable module is the package convention and has no runtime effect.
- Step 8b overlap judgments: ingestrev001, 003, 004, 005, 006, 007 and 009 Plans edit `ingester.py` bodies and other docstrings; this Plan edits only the module docstring (sequenced after ingestrev001 and ingestrev005 by structured dependencies): compatible. `etag_manager.py` is edited by the ingestrev002 and ingestrev003 Plans in their bodies; this Plan edits line 1 only: compatible. ingestrev008 edits `chunk_preparation.py` code, this Plan its docstring: compatible. ingestrev012 may absorb the `chunk_preparation.py` row (see Scope).
- `scripts/` is rsynced whole by `deploy/deploy.sh`; docstring edits have no runtime effect.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Should the touched modules adopt the em-dash docstring standard that `tools/check_docstrings.py` checks? | 245 modules are grandfathered; no decision to shrink the baseline for this package | Recommendation recorded and taken: no; keep the package's style and an unchanged baseline; a baseline-shrinking pass is a separate decision for the whole `scripts/` tree | False |
| UNK-02 | Should the docstring wait for the ownership and cache decisions of the neighbouring Plans? | Those facts change the sentences | Recommendation recorded and taken: yes, through the structured dependencies, so each sentence is written once in final form | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/ingester.py` | Modify | Low: module docstring | 4 | High (98% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/chunk_preparation.py` | Modify | Low: module docstring | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/document_manager.py` | Modify | Low: shebang and docstring | 0 | High (94% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/etag_manager.py` | Modify | Low: shebang | 0 | High (92% single author) | not applicable (rsynced) |

## Design
- Path B only by file count (four target rows); the change is docstring and shebang text with no executable effect; the four Path B analyses ran per `skills/issue-to-plan/workflow-path-b.md` and are trivially empty: no import edge, no consumer, no data, no operational dependency.
- Predictable fallout checks: `check_docstrings` baseline unchanged (verified by the current run: 245 grandfathered, no new violation); `ingester.py` size grows by a few lines (headroom 6077 B); no pinned count; no covered instruction file gains text.
- Release units: none.

## Implementation steps
1. **Phase 1: Docstrings and shebangs**
   - [ ] Edit the module docstring of `scripts/rag/ingestion/ingester.py` (after the ingestrev001 and ingestrev005 Plans), the module docstring of `scripts/rag/ingestion/chunk_preparation.py`, and add the shebang plus the docstring of `scripts/rag/ingestion/document_manager.py` and the shebang of `scripts/rag/ingestion/etag_manager.py`; confirm with `git diff` that only docstring and shebang lines changed (REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006).
2. **Phase 2: Verification and deployment hand-off**
   - [ ] Run `uv run python tools/check_docstrings.py`, `uv run pytest tests/rag/ingestion -q`, `uv run ruff check`, `uv run mypy scripts`, `uv run python tools/check_module_size.py` and the greps of AC-1 to AC-3 (AC-6).
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` change: commit and push first, deploying is the user's decision (approval gate); `deploy.sh` rsyncs `scripts/` whole (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Four ingestion modules | Docstring gate | `uv run python tools/check_docstrings.py` | No new violation, no stale entry, 240 grandfathered (20261218 re-verification) |
| Shebang convention | Readback | `head -1 scripts/rag/ingestion/*.py | sort | uniq -c` | One shebang line for every module |
| Docstring claims | Readback | `rg -n "concern-specific classes" -A 6 scripts/rag/ingestion/ingester.py`; `rg -n "chunk creation" scripts/rag/ingestion/chunk_preparation.py` | Seven names; no "chunk creation" hit |
| Behavior | Regression | `uv run pytest tests/rag/ingestion -q` | Green, count unchanged |
| Whole change | Lint, type, size | `uv run ruff check`; `uv run mypy scripts`; `uv run python tools/check_module_size.py` | Green |

## Risks
- **Risk**: a new docstring sentence becomes stale when a neighbouring Plan changes the fact → **Mitigation**: sequenced after the ingestrev001 and ingestrev005 Plans; each sentence names a construction site or method; no sentence restates a claim another Plan rewrites.
- **Risk**: the edit to `chunk_preparation.py` is wasted if ingestrev012 merges the file first → **Mitigation**: recorded in Scope; the wording moves with the merge.
- **Risk**: the baseline gate reports a stale entry → **Mitigation**: the sibling style keeps the baselined violation kind; `check_docstrings` runs in Phase 1.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Docstrings and shebangs | Completed | — | 20261218-205911 |  |
| 2 | Verification and deployment hand-off | Completed | — | 20261219-102905 | Verification: 2026-12-18 batch full run (see ingestrev012 step 4 note) and CI green; Deployment hand-off executed 2026-12-19 at revision 7997039ca: deploy.sh sync, binaries rebuilt, eventbus restarted after canonical schema re-creation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-122911_01_scripts_rag_ingestion_ingester.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-122911_02_scripts_rag_ingestion_chunk_preparation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-122911_03_scripts_rag_ingestion_document_manager.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-122911_04_scripts_rag_ingestion_etag_manager.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-215055_ingestrev011_module-docstring-class-miscount.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-181129
- **Evidence revision**: 6327712866db1bcc96324e36068b12f334607a5d
- **Related target files**: `scripts/rag/ingestion/ingester.py`, `scripts/rag/ingestion/chunk_preparation.py`, `scripts/rag/ingestion/document_manager.py`, `scripts/rag/ingestion/etag_manager.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (listed names are the constructed classes, count matches); confirmed: seven constructed, six listed | `scripts/rag/ingestion/ingester.py` | 1 | AC-1, AC-4 | `tests/rag/ingestion/test_rag_ingester.py` | Confirmed by repository evidence |
| REQ-005 | Constraints (docstring-only; baseline does not grow); confirmed by running check_docstrings | `scripts/rag/ingestion/ingester.py` | 1 | AC-1, AC-4 | `tests/rag/ingestion/test_rag_ingester.py` | Confirmed by repository evidence |
| REQ-006 | Constraints (every sentence checkable against a named call site) | `scripts/rag/ingestion/ingester.py` | 1 | AC-1, AC-4 | `tests/rag/ingestion/test_rag_ingester.py` | Explicit in issue |
| REQ-002 | Required Changes (no sentence attributes chunk creation to ChunkFactory); confirmed at chunk_preparation.py | `scripts/rag/ingestion/chunk_preparation.py` | 1 | AC-2, AC-4 | `tests/rag/ingestion/test_ingester.py` | Confirmed by repository evidence |
| REQ-005 | Constraints (docstring-only; baseline does not grow); confirmed by running check_docstrings | `scripts/rag/ingestion/chunk_preparation.py` | 1 | AC-2, AC-4 | `tests/rag/ingestion/test_ingester.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes (document_manager shebang and docstring); confirmed | `scripts/rag/ingestion/document_manager.py` | 1 | AC-3, AC-4 | `tests/rag/ingestion/test_ingestion_freshness.py` | Confirmed by repository evidence |
| REQ-005 | Constraints (docstring-only; baseline does not grow); confirmed by running check_docstrings | `scripts/rag/ingestion/document_manager.py` | 1 | AC-3, AC-4 | `tests/rag/ingestion/test_ingestion_freshness.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes (same shebang for every module); etag_manager.py is a second module without one, a verification finding | `scripts/rag/ingestion/etag_manager.py` | 1 | AC-3, AC-4 | `tests/rag/ingestion/test_ingester_etag_guard.py` | Derived from confirmed evidence |
| REQ-005 | Constraints (docstring-only; baseline does not grow); confirmed by running check_docstrings | `scripts/rag/ingestion/etag_manager.py` | 1 | AC-3, AC-4 | `tests/rag/ingestion/test_ingester_etag_guard.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-122911 -->
