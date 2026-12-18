## Goal

Make the `scripts/rag/ingestion/ingester.py` module docstring list exactly the seven concern classes the module constructs, grouped by construction site, name the per-run read cache as a helper, and keep the pipeline-position line (REQ-001, REQ-005, REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verification 20261218 at HEAD `9eb36c169` plus the landed 121230/122025 batches: superseded — the file is no longer unchanged since the evidence revision `632771286` (the ingestrev001/003/004/005/006/007 batches and the ingestrev009 `20261218-121230` and ingestrev010 `20261218-122025` batches already landed); the docstring text anchors still hold, re-measured live: the module docstring at `:2-9` says "Thin orchestrator delegating to 7 concern-specific classes" at `:4` listing six names at `:5-6` (FileRouter, EmbeddingService, ChunkFactory, DocumentStore, TransactionManager, ChunkGroupingStrategy), and the line `Pipeline position: crawler -> chunk_splitter -> ingester` is at `:8`. Construction sites re-measured: `EmbeddingService(` at `:184`, `ChunkGroupingStrategy(` at `:190`, `FileRouter(` at `:193` (all in `RagIngester.__init__`, alongside the per-run read cache `ChunkReadCache()` at `:182`); `DocumentManager(db)` at `:284` and `DocumentStore(db, doc_manager)` at `:285` (in `ingest_all`); `ChunkFactory(` at `:431` (in `ingest_url_group`); `TransactionManager(` at `:522` (in `commit_url_group`). File is 28119 B; the 32768 B module-size limit leaves 4649 B of headroom, ample for the short docstring growth.
- Landing order (plan Dependencies): satisfied — the ingestrev001 batch `20261218-101924` (its phase 3 added the per-run read cache built in `RagIngester.__init__` — the docstring names it in prose without re-declaring its class name) and the ingestrev005 batch `20261218-111732` (the `embedding.py` ownership sentence the neighboring wording must agree with) both landed before this verification. Re-anchored by docstring text.
- Em dash rule (plan Background, re-confirmed): `ingester.py` is baselined `missing separator` in `tools/check_docstrings_baseline.txt`; writing an em dash into the new docstring would fix the baselined violation and make the gate report a stale entry. The rewritten docstring must contain no em dash and the baseline file must stay unchanged.
- Cross-batch on this file: the ingestrev003/005/006/007/009/010 batches edit `ingester.py` bodies and other docstrings; this row touches the module docstring only (plan Assumptions): compatible.

## Design decisions
- First sentence says seven and the list names seven, each class cited exactly once: `EmbeddingService`, `ChunkGroupingStrategy`, `FileRouter` built for the whole `RagIngester` lifetime; `DocumentManager`, `DocumentStore` built per run in `ingest_all`; `ChunkFactory` built per URL group in `ingest_url_group`; `TransactionManager` built per commit in `commit_url_group` (REQ-001; each grouping statement is checkable against the construction line named in Assumptions — REQ-006).
- One sentence names the per-run read cache built with `RagIngester` as a helper that is not one of the seven concern classes (REQ-001), in plain prose without naming the cache class (owned by the ingestrev001 batch).
- Keep the existing style: path line, blank line, description; keep the `Pipeline position: crawler -> chunk_splitter -> ingester` line unchanged (REQ-001, plan Implementation Intent). No em dash (REQ-005).

## Alternatives considered
- Adopting the em-dash docstring standard for this module: rejected (plan UNK-01) — it would stale the baseline entry and belong to a separate whole-tree decision.
- Dropping the count from the first sentence: rejected — the plan's AC-1 checks the count against the list (`rg` read-back), and the count is the sentence a newcomer reads first.

## Implementation
### Target file
`scripts/rag/ingestion/ingester.py`

### Procedure
- Rewrite only the module docstring lines at `:2-9` per Design decisions; touch no executable line and no other docstring.

### Method
- Plan Phase 1, last docstring edit of the batch (after the 001 and 005 batches landed); confirm with `git diff` that only docstring lines changed, then run the Phase 2 gates.

### Details
- `rg -n "concern-specific classes" -A 6 scripts/rag/ingestion/ingester.py` must show all seven names (AC-1); `tools/check_docstrings.py` must keep reporting the same grandfathered count with no new or stale entry (AC-4).

## Compatibility considerations
- Docstring-only change: `uv run pytest tests/rag/ingestion -q` must stay green with an unchanged collected count (AC-6).
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` carries no class inventory of the orchestrator (plan Background, re-confirmed) and is read back, not edited.

## Security considerations
N/A: docstring-only change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/ingester.py` | read-back | `rg -n "concern-specific classes" -A 6 scripts/rag/ingestion/ingester.py` | Seven names, count seven (AC-1) |
| Docstring gate | baseline integrity | `uv run python tools/check_docstrings.py`; `git diff tools/check_docstrings_baseline.txt` | No new violation, no stale entry; baseline unchanged (AC-4) |
| Diff purity | docstring-only | `git diff scripts/rag/ingestion/ingester.py` | Docstring lines only (AC-4) |
| Behavior | regression | `uv run pytest tests/rag/ingestion -q` | Green, count unchanged (AC-6) |
| Gates | Static | `uv run ruff check`; `uv run mypy scripts`; `uv run python tools/check_module_size.py` | Green (AC-6) |

## Completion criteria
- The docstring names seven classes and says seven, grouped by construction site, names the read cache as a helper, keeps the pipeline-position line, contains no em dash, and the docstring gate and test counts are unchanged (REQ-001, AC-1, AC-4, AC-6).

## Out of Scope
- Class moves, renames or signature changes; the class docstrings; the worker-count ownership sentence (ingestrev005 batch); the read cache itself (ingestrev001 batch); the docstring standard and baseline (UNK-01); the `rules/` naming drift.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | N/A: docstring-only row, no tests added by this Plan | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs read back only; no doc row |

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
- **Requirement ID**: `REQ-001` (seven classes, grouped, helper named); `REQ-005` (em dash rule, baseline unchanged); `REQ-006` (sentences checkable against construction sites)
- **Source issue**: issues/20261214-215055_ingestrev011_module-docstring-class-miscount.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-181129_ingestrev011_module-docstring-class-miscount.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-122911
- **Related target files**: `scripts/rag/ingestion/ingester.py`
