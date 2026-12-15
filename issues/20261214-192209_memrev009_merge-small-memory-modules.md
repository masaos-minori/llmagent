# Five sub-2 KB memory modules hold one to three names each while the package's public surface re-exports 26 of them

## Priority
Low

## Summary
`scripts/agent/memory/` contains five modules under 2 KB - `exceptions.py` (809 B), `fts_query.py` (857 B), `types.py` (1094 B), `rrf.py` (1139 B), and `enums.py` (1638 B) - that between them declare 18 manifest-listed names, and each has one or two production importers inside the same package. Two merges are defensible on consumer structure alone: `fts_query.py` plus `rrf.py` into one retrieval-helpers module, and `enums.py` plus `exceptions.py` plus `types.py` into one vocabulary module. This issue records the merge analysis, the costs (manifest entries, the generated reference table, the docstring baseline, and the `agent/shared` pointer docstrings), and the merges the review rejected.

## Background
Evidence label for every bullet: `Explicit in code`, verified by repository scan on 2026-12-14.

Package sizes (`stat -c "%s %n" scripts/agent/memory/*.py`):

| File | Bytes | Declares | Production importers inside `scripts/` |
|---|---|---|---|
| `exceptions.py` | 809 | 6 exception classes | `write_ops.py:17`, `ingestion.py:27`, `mapper.py:19`, `scoring.py:9`, `injection.py:15` |
| `fts_query.py` | 857 | `build_fts_query`, `_CANONICAL_FTS_COLUMNS` | `retriever.py:24` only |
| `types.py` | 1094 | `SourceType`, `EmbeddingErrorKind`, `EmbeddingResult` | `embedding_client.py:18` only |
| `rrf.py` | 1139 | `RRF_K`, `rrf_merge` | `retriever.py:27` only |
| `enums.py` | 1638 | `RetrievalMode`, `EventType`, `ResolutionState`, `RelationType`, `ExtractionDecision`, `DedupAction`, `DedupPolicy` | `models.py:11`, `write_ops.py:16`, `ingestion.py:22`, `mapper.py:18`, `scoring.py:8`, `extract.py:28`, `__init__.py:19` |
| `sql_constants.py` | 2050 | 5 SQL constants | handled by `memrev007`, not merged here |
| `__init__.py` | 2517 | eager re-exports (`:18-39`) plus `__all__` | package entry point |

Files at or above 2.5 KB (`services.py` 3104, `scoring.py` 3607, `models.py` 3896, `snippet_filter.py` 5058, `mapper.py` 6944, `store.py` 6983, `write_ops.py` 7447, `injection.py` 8096, `embedding_client.py` 8461, `ingestion.py` 9948, `extract.py` 12118, `retriever.py` 12422) are not merge candidates under the 2 KB review line.

Consumer structure that drives the two proposed merges:
- `fts_query.py` has zero intra-package dependencies (only `re`), and `rrf.py` depends only on `agent.memory.models` (`rrf.py:3-5`) for `EpisodicHit`. Their sole production consumer in both cases is `scripts/agent/memory/retriever.py` (`:24`, `:27`); `tests/agent/memory/test_memory_retriever.py:24,32` and `tests/agent/memory/test_memory_docs_examples.py:22` are the other importers. Two single-consumer helper modules sitting beside their consumer is the clearest merge signal in the package.
- `enums.py`, `exceptions.py`, and `types.py` hold no behavior: 16 names that are vocabulary (7 enums plus a dataclass policy pair, 6 exception classes, 3 value types). `exceptions.py` is imported by five modules, `enums.py` by six, `types.py` by one (`embedding_client.py:18`). Their dependency shape is trivially acyclic (`types.py` declares its own `StrEnum` at `:8-9`; none of the three imports another memory module), so merging them into one vocabulary module creates no cycle.

Public surface attached to these five files - the cost side of any merge:
- `registry/manifests/memory_api.yaml` lists 18 entries whose names come from these files: enums 7 (`:19`, `:24`, `:29`, `:34`, `:39`, `:44`, `:49`), exceptions 6 (`:54`, `:59`, `:64`, `:69`, `:74`, `:79`), types 3 (`:227`, `:232`, `:237`), `build_fts_query` (`:95`), `rrf_merge` (`:166`).
- Those entries render into `docs/23_agent/agent_11_04_memory-module-reference-generated.md`, which prints the owning file path per row (for example `:61` shows `scripts/agent/memory/injection.py`), so a merge changes file paths in a generated document and must go through `uv run python tools/generate_reference_table.py --manifests`, not a hand edit.
- `scripts/agent/memory/__init__.py:18-39` eagerly re-exports 26 names, including all six exceptions (`:20`), the enum pair `DedupAction, DedupPolicy` (`:19`), and the three `types` names (`:35`); a merge rewrites those import statements and their `__all__` entries.
- `tools/check_docstrings_baseline.txt:39`, `:40`, `:46` hold stale-baseline lines for `agent/memory/enums.py`, `agent/memory/exceptions.py`, and `agent/memory/types.py`. Deleting or renaming those files requires deleting their baseline lines in the same commit, because `tools/check_docstrings.py` fails on baseline entries that name files no longer present - the same coupling `mcpsrvrev017` documents for `cicd_service.py`.
- `scripts/agent/shared/enums.py:3-5` and `scripts/agent/shared/exceptions.py:3-11` are pointer docstrings that name these files as canonical sources: "ExtractionDecision, RetrievalMode -> agent.memory.enums" (`shared/enums.py:4`) and "memory errors -> agent.memory.exceptions" (`shared/exceptions.py:10`). `shared/exceptions.py` is no longer docstring-only: `startuprev001` landed and it now defines `StartupInterrupted` at `:15`, so the merge must edit the pointer lines without touching that class. `mcprev010` edits both files, so a memory-side rename of those homes must be reflected there.
- `tests/agent/memory/test_memory_docs_examples.py:14-24` imports `agent.memory.enums`, `agent.memory.rrf`, and `agent.memory.types` directly to verify documented behavior (activation gate, data model schema, RRF formula, embedding-disabled behavior), so the merge must update a doc-verification test, not only unit tests.

Merges this review rejected, with reasons:
- Merging `agent/memory/enums.py` into `agent/shared/enums.py` or `agent/services/enums.py`: `shared/enums.py` and `shared/exceptions.py` are pointer stubs whose docstrings declare canonical homes elsewhere, and the shared-vocabulary rule in `skills/DESIGN.md` is about naming one canonical source, not about physically co-locating every package's vocabulary. Moving memory enums into `shared/` would invert that contract.
- Merging `snippet_filter.py` (5058 B) into `injection.py`: both are live and `snippet_filter.py` is the module the budget classifier imports a constant from (`llm_turn_runner.py:31`, see `memrev008`); keeping it separate keeps the cross-package import point obvious.
- Merging `sql_constants.py` into `scripts/db/`: rejected in `memrev007`, which owns that file.
- Merging `exceptions.py` into `agent/services/exceptions.py`: `agent/production_config_validator.py` and the services layer already own their own exception module, and `shared/exceptions.py:10` records memory errors as a separate canonical home.
- Merging `types.py` away entirely: rejected. `EmbeddingErrorKind` and `EmbeddingResult` are live (`embedding_client.py:18` and eight test modules), so only the file's location is in question, not the types.

Size-gate context: `tools/check_module_size.py` (`DEFAULT_LIMIT = 32768`) reports `ALL OK` today. The largest merge product considered here is `enums.py` + `exceptions.py` + `types.py` at 3541 B of source plus import overhead, far under the limit, and `retriever.py` (12422 B) would grow only by import statements if the helpers were inlined into it rather than merged into a sibling file.

## Problem
- Five files carrying 18 published names mean 18 manifest rows, five docstring-baseline rows, and five import statements in every consumer that touches vocabulary; `scoring.py` alone imports three of them (`:8`, `:9`, and its `models` import at `:10`).
- `fts_query.py` and `rrf.py` are private helpers of one class pair (`FtsRetriever`, `HybridRetriever`) published as manifest entries, so two internal helper functions sit in the same public inventory as the retrievers themselves.
- `__init__.py:18-39` re-exports names eagerly from five files, which is how the package pulls in `types.py` and `enums.py` for every importer (the import cost problem `memrev001` raised; with the layer now wired for production, decided 2026-12-15, the eager import is no longer wasted, so a lazy re-export is not required by that decision) while each module is under 1.7 KB.
- The split is not documented anywhere: no docs page or manifest comment explains why vocabulary is spread across `enums.py`, `types.py`, and `exceptions.py` rather than one module, so the layout reads as accidental.

## Reason for Change
- Review line for this batch: files under 2 KB were explicitly in scope for consolidation, and these five are the memory package's whole sub-2 KB set.
- Maintainability: one vocabulary module and one helper module reduce the number of places a new event type, exception, or value type must be added, and remove two single-consumer files whose only reader is a neighbouring module.
- Inventory accuracy: the manifest and the generated reference table would list fewer owning paths, which makes the memory contract surface smaller to audit.

## Implementation Intent
Two independent commits, each behavior-neutral.

Merge 1 - retrieval helpers (Low risk, do this one first):
- Create `scripts/agent/memory/retrieval_helpers.py` containing `build_fts_query` and `_CANONICAL_FTS_COLUMNS` from `fts_query.py` and `RRF_K` and `rrf_merge` from `rrf.py`, preserving the section comments that state what each constant is for.
- Update `retriever.py:24,27` to import from the new module, delete `fts_query.py` and `rrf.py`, and update `tests/agent/memory/test_memory_retriever.py:24,32` and `tests/agent/memory/test_memory_docs_examples.py:22`.
- Update `registry/manifests/memory_api.yaml:95` and `:166` and regenerate `agent_11_04`.
- Do not inline the helpers into `retriever.py` instead: keeping them as one sibling module preserves the existing test seams (`test_memory_retriever.py` imports them directly) and avoids growing the package's largest file.

Merge 2 - vocabulary (needs the `memrev010` decision first):
- Create `scripts/agent/memory/vocabulary.py` (or fold into the surviving `types.py`, whichever the owner prefers) holding the seven enum-layer names from `enums.py`, the six exception classes from `exceptions.py`, and the three value types from `types.py`, and update the six consumer imports (`models.py:11`, `write_ops.py:16-17`, `ingestion.py:22,27`, `mapper.py:18-19`, `scoring.py:8-9`, `extract.py:28`, `injection.py:15`, `embedding_client.py:18`) plus `__init__.py:18-39`.
- Delete the three files and their three baseline lines (`tools/check_docstrings_baseline.txt:39,40,46`) in the same commit.
- Update the 16 manifest entries' owning file and regenerate `agent_11_04`.
- Update the pointer docstrings `agent/shared/enums.py:3-5` and `agent/shared/exceptions.py:3-11` so the canonical-home claims stay true.

Rejected direction, recorded so it is not re-litigated: collapsing the whole package into fewer files (for example merging `mapper.py` into `store.py`) is outside the 2 KB line and is not proposed here.

## Target Files or Areas
- Merge 1: `scripts/agent/memory/fts_query.py`, `scripts/agent/memory/rrf.py`, `scripts/agent/memory/retriever.py` (`:24`, `:27`), `tests/agent/memory/test_memory_retriever.py` (`:24`, `:32`), `tests/agent/memory/test_memory_docs_examples.py` (`:22`), `registry/manifests/memory_api.yaml` (`:95`, `:166`)
- Merge 2: `scripts/agent/memory/enums.py`, `scripts/agent/memory/exceptions.py`, `scripts/agent/memory/types.py`, `scripts/agent/memory/__init__.py` (`:18-39`), consumers `models.py:11`, `write_ops.py:16-17`, `ingestion.py:22,27`, `mapper.py:18-19`, `scoring.py:8-9`, `extract.py:28`, `injection.py:15`, `embedding_client.py:18`, `tests/agent/memory/test_memory_layer.py:22,39`, `tests/agent/memory/test_memory_types.py`, `tests/agent/memory/test_embedding_client.py:18`, `tests/agent/memory/test_memory_injection_security.py:24`, `tools/check_docstrings_baseline.txt` (`:39`, `:40`, `:46`), `registry/manifests/memory_api.yaml` (`:19-79`, `:227-237`), `scripts/agent/shared/enums.py` (`:3-5`), `scripts/agent/shared/exceptions.py` (`:3-7`)
- Both: `docs/23_agent/agent_11_04_memory-module-reference-generated.md` (generated only)

## Required Changes
- Each merge is one commit that moves code, deletes the source files, updates consumers and tests, updates the manifest rows, deletes the docstring-baseline rows for deleted files, and regenerates the reference table. A merge commit that leaves a baseline line pointing at a deleted file breaks `uv run python tools/check_docstrings.py`.
- Preserve every name's public identity: `agent.memory.<name>` re-export paths in `memory/__init__.py:__all__` must keep working so external readers (`agent/shared` pointer docstrings, `tests/agent/`) are unaffected; only the internal module paths change.
- Preserve the docstring separators the baseline currently forgives: `tools/check_docstrings_baseline.txt:39-40,46` records "missing separator" for the three vocabulary files, and the merged file must satisfy the checker outright rather than inheriting a new baseline entry.
- Keep `RRF_K = 60` and `_CANONICAL_FTS_COLUMNS = ("content", "summary")` values unchanged: this issue moves code, it does not re-tune parameters. The RRF constant's cross-area duplication (`scripts/rag/`) is tracked separately and its value is settled (`ragcrv006`, `refactor_005`, `refactor_006`).

## Constraints
- Behavior-neutral merge only: no signature changes, no name changes, no constant value changes in the same commit. Any rename (for example `types.py` to `vocabulary.py`) must be the only rename in that commit.
- Do not merge across the import-layer boundary (`skills/DESIGN.md` Shared Vocabulary): `memory/enums.py` stays inside `agent/memory/`, and `shared/enums.py`/`shared/exceptions.py` stay pointer stubs. `agent/shared/enums.py` and `agent/shared/exceptions.py` are also being edited by `mcprev010`; coordinate ordering rather than editing them twice.
- Do not delete `SourceType`, `RetrievalMode`, or `ExtractionDecision` as part of this merge; their fate is `memrev010`, and Merge 2 must be sequenced after that decision so the merged file does not need to be reshaped twice.
- `docs/23_agent/agent_11_04_memory-module-reference-generated.md` is generated: change the manifest and regenerate, never hand-edit, and keep the generated rows inside their guard comments.
- `memrev007` owns `sql_constants.py` and `memrev004` owns `mapper.py`'s pack site; do not fold either into these merge commits.

## Acceptance Criteria
- After Merge 1: `rg -n "memory\.fts_query|memory\.rrf" scripts tests registry` returns no match, `scripts/agent/memory/` no longer contains `fts_query.py` or `rrf.py`, and `registry/manifests/memory_api.yaml` lists both names against the new module.
- After Merge 2: `rg -n "memory\.enums|memory\.exceptions|memory\.types" scripts tests` returns no match, `tools/check_docstrings_baseline.txt` has no line for a deleted file, and `agent/shared/enums.py:3-5` plus `agent/shared/exceptions.py:3-11` name the surviving module.
- `uv run python tools/check_docstrings.py`, `uv run python tools/check_module_size.py`, `uv run ruff check .`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run pytest tests/agent/memory -q` stay green, and `uv run pytest tests/agent/memory/test_memory_docs_examples.py -q` still passes after its imports are updated.
- `docs/23_agent/agent_11_04_memory-module-reference-generated.md` shows the new owning paths for all 18 (or `memrev010`-reduced) rows.

## Testing Expectations
- These merges need no new tests, but they need every existing importer test to keep importing: run `uv run pytest tests/agent/memory tests/db/test_db_store_impl.py -q` before and after, and treat a changed import path as the only permitted diff in test files.
- Add one guard test for the public surface: assert that each name in `agent.memory.__all__` is importable from `agent.memory` (the package entry point), so a merge cannot silently drop a re-export. No such surface test exists today; `tests/agent/memory/test_memory_types.py` tests types, not the package inventory.
- Confirm `tests/tools/test_removed_memory_surface_scan.py` still passes, since a merge touches the retired-memory name guard (`SourceType` and friends live in the same file under review).

## Documentation Impact
- `docs/23_agent/agent_11_04_memory-module-reference-generated.md`: regenerated from the manifest (guarded block), file-path column changes for the moved names.
- `docs/23_agent/agent_11_03_memory-module-reference.md`: if it lists per-file responsibilities, update the file names; verify with `rg -n "fts_query|rrf|enums\.py|exceptions\.py|types\.py" docs/23_agent/agent_11_03_memory-module-reference.md` before writing (the current page carries no such import examples).
- `tools/check_docstrings_baseline.txt` is a tool-side inventory, not documentation, but its rows must be deleted with their files.
- Applies under the `docs/00_index.md` task-scope mapping for the memory module-reference pages.

## Out of Scope
- Deleting unused vocabulary (`SourceType`, `RetrievalMode`, `ExtractionDecision`, `DedupAction`) - `memrev010`.
- The `DedupPolicy`/`DEDUP_THRESHOLDS` threshold decision (`memrev003`).
- The SQL-constant consolidation (`memrev007`).
- The eager-import cost question (`memrev001`): this merge reduces the number of modules the eager re-export touches but does not make the re-export lazy.
- The RRF constant's cross-area consolidation with `scripts/rag/` values, and any change to `RRF_K = 60`, `_MAX_FTS_TOKENS`, or `MIN_HEADING_LINES_FOR_MARKDOWN` - those values are settled by `ragcrv006`, `refactor_005`, `refactor_006`, and `nc027`.

## Dependencies
- `memrev010` must be decided before Merge 2, because it determines which names the merged vocabulary module carries. Merge 1 has no dependency and can land immediately.
- `mcprev010` edits `agent/shared/enums.py` and `agent/shared/exceptions.py`; if it lands first, Merge 2 updates the pointer text it leaves behind. If Merge 2 lands first, `mcprev010` must not restore the old canonical-home wording.
- `memrev004`, `memrev006`, `memrev007` touch `mapper.py`, `scoring.py`, `extract.py`, `retriever.py`, and `write_ops.py`, which Merge 2 also edits; sequence them as separate commits so a merge's diff stays reviewable as a pure move.
- `memrev001` was decided 2026-12-15 as Option A (the package is wired for production). Neither merge depends on that, since both are behavior-neutral, but the package is now production code: the merged modules must stay importable from the factory construction site without a new cross-package edge, and `__init__.py`'s re-export surface becomes a runtime contract, not only a documentation one.

## Unresolved Questions
- Which merged module name the repository prefers (`retrieval_helpers.py`, `vocabulary.py`, or folding into the surviving `types.py`): `不明`. No naming convention for merged modules is recorded in `rules/coding.md` or `skills/DESIGN.md`.
- Whether the split of vocabulary across `enums.py`/`types.py`/`exceptions.py` is a deliberate mirror of `agent/services/` layout conventions: `不明`. No document states it.
- Whether the manifest may list two names with the same module path and different section groupings, or whether the manifest generator requires one section per module: `不明`; it depends on how `tools/generate_reference_table.py --manifests` groups rows (verify before editing the manifest).
- Whether `fts_query.py` and `rrf.py` should stay published manifest entries at all once merged into a private helper module: `不明`; that is the same public-surface question `memrev010` raises for other names.

## AI Implementation Instruction
Do Merge 1 first, as its own commit, and verify it end to end before touching vocabulary. For each merge: move the code verbatim, update imports, delete the source files, delete their `tools/check_docstrings_baseline.txt` rows, update the manifest rows' module paths, run `uv run python tools/generate_reference_table.py --manifests`, then run the memory suite and the docstring and module-size gates. Confirm the merge is a pure move by diffing with `git diff --stat` (expect near-equal line counts) and by checking that no constant value changed. Do not combine a merge with a rename of a public name, and do not carry `memrev010`'s deletions into these commits.

## Traceability
- Finding: sub-2 KB module set with single-consumer helpers and split vocabulary.
- Evidence: `stat` sizes for `scripts/agent/memory/*.py`; `scripts/agent/memory/fts_query.py:1-24`; `scripts/agent/memory/rrf.py:1-14`; `scripts/agent/memory/enums.py:1-76`; `scripts/agent/memory/exceptions.py:1-30`; `scripts/agent/memory/types.py:1-40`; `scripts/agent/memory/retriever.py:24,27`; `scripts/agent/memory/__init__.py:18-39`; `registry/manifests/memory_api.yaml:19-79,95,166,227-237`; `tools/check_docstrings_baseline.txt:39-46`; `scripts/agent/shared/enums.py:3-5`; `scripts/agent/shared/exceptions.py:3-11`; `tests/agent/memory/test_memory_docs_examples.py:14-24`.
- Related done work: `refactor_005`, `refactor_006` (RAG chunk concern module merges, recorded as the precedent for merge-style commits), `amem003`, `memc001`.
- Related open issues: `memrev001`, `memrev003`, `memrev004`, `memrev006`, `memrev007`, `memrev010`, `mcprev010`.
