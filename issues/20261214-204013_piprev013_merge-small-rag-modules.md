# Two rag modules contain no code at all, and the layer splits its vocabulary across three modules of 838 to 1696 bytes

## Priority
Low

## Summary
`scripts/rag/` contains 22 modules, and the smallest carry no behavior: `scripts/rag/maintenance.py` (119 B) is a docstring plus `from __future__ import annotations` with zero importers, yet it is the sanctioned `chunks_fts` writer in the DESIGN-2 gate (`tests/rag/test_fts_sync.py:345-351`); `scripts/rag/mcp/` is a package whose only file is a 34-byte docstring `__init__.py`, with nothing inside it and no importer anywhere. The vocabulary is also split three ways with no stated reason: pipeline enums in `scripts/rag/enums.py` (1253 B), the rag exception hierarchy *and* the `IngestionFailureReason` StrEnum in `scripts/rag/exceptions.py` (1696 B, `:51`), and the pipeline's in-process result/protocol types in `scripts/rag/types.py` (838 B) plus `scripts/rag/stage.py` (1954 B), while the DTO family sits in three modules (`models_config.py` 865 B, `models_data.py` 2736 B, `models_result.py` 3110 B) that one docs page documents as a single family (`docs/21_rag/rag_04_dto-models-types.md:2` lists all four files in its title). This issue decides which sub-2KB modules to merge and what to do with the two empty placeholders.

## Background
Evidence label for every bullet: `Explicit in code`, verified by repository scan on 2026-12-14.

Byte sizes (`stat -c%s`, 2026-12-14), rag tree only:

| module | bytes | contents |
| `scripts/rag/mcp/__init__.py` | 34 | docstring only |
| `scripts/rag/stages/__init__.py` | 37 | docstring only |
| `scripts/rag/__init__.py` | 79 | shebang plus docstring |
| `scripts/rag/maintenance.py` | 119 | docstring plus `from __future__ import annotations` |
| `scripts/rag/types.py` | 838 | `RagQuery` (`:27-31`), `PipelineRunResult` (`:35`), `__all__` (`:19`) |
| `scripts/rag/models_config.py` | 865 | `RagConfigImpl` (`:13`) |
| `scripts/rag/enums.py` | 1253 | six `StrEnum` classes (`:11,22,31,41,50,58`) |
| `scripts/rag/stages/fusion.py` | 1490 | `FusionStage` |
| `scripts/rag/exceptions.py` | 1696 | ten exception classes (`:11-47`) plus `IngestionFailureReason` (`:51`) |
| `scripts/rag/stages/mqe.py` | 1781 | `MqeStage` |
| `scripts/rag/stage.py` | 1954 | `StageResult` (`:28`), `PipelineContext` (`:41`), `PipelineStage` (`:58`), `__all__` (`:19`) |
| `scripts/rag/stages/augment.py` | 2048 | `AugmentStage` |
| `scripts/rag/stages/rerank.py` | 2456 | `RerankStage` |
| `scripts/rag/models_data.py` | 2736 | seven dataclasses (`:17,25,46,60,72,85,104`) |
| `scripts/rag/diagnostics.py` | 2836 | `PipelineDiagnostics` |

The two code-free modules:
- `scripts/rag/maintenance.py`: full content is a module docstring ("RAG-specific database maintenance operations.") and `from __future__ import annotations`. `rg -n "rag\.maintenance|from rag import maintenance" scripts tests` returns no importer. It is nonetheless listed in the DESIGN-2 allowlist as a sanctioned direct writer of `chunks_fts`: `tests/rag/test_fts_sync.py:345-351` names `scripts/db/schema_sql.py`, `scripts/agent/services/rag_maintenance_service.py`, and `scripts/rag/maintenance.py`. The allowlist's other rag-side entry, `scripts/agent/services/rag_maintenance_service.py`, is live: it is imported at `scripts/agent/startup_banner.py:18` and `scripts/agent/commands/cmd_session.py:49`. Consequence: the allowlist grants write permission to a file that contains no statement, so the gate's rag-side entry is currently decorative.
- `scripts/rag/mcp/`: the directory contains `__init__.py` (34 B, a docstring) and nothing else. `rg -n "rag\.mcp|from rag import mcp" scripts tests` returns only the file itself and an unrelated test comment about generator names (`tests/tools/test_generate_reference_table.py:5,116` refer to "rag/mcp/deployment generators", i.e. three generators in `tools/generate_reference_table.py`, not this package). No docs page mentions `rag/mcp/` (`rg -n "rag/mcp/" docs` returns nothing).
- The import-linter contracts keep `rag` from importing `mcp_servers` (`.importlinter`, contract `rag-no-agent-or-mcp_servers`), and the MCP-facing rag code lives in `scripts/mcp_servers/rag_pipeline/`, so `rag/mcp/` is a namespace with no defined purpose in the repository.

The vocabulary split:
- `scripts/rag/enums.py` holds six `StrEnum` classes; three are dead per `piprev004` (`HitKind`, `SearchBackend`, `MqeStatus`) and one of the remaining three is only 1/6 used (`PipelineStageName`, `piprev010`).
- `scripts/rag/exceptions.py` holds the exception hierarchy *and* `IngestionFailureReason` (`:51-59`), a `StrEnum` whose only consumers are ingestion modules: `scripts/rag/ingestion/chunk_splitter.py:33` imports it from `rag.exceptions` and uses it at `:93,103,106-118`. So an enum already lives outside the enums module, and the module that documents itself as "Exception hierarchy for the RAG and ingestion layer" (`:1-3`) is the rag/ingestion vocabulary boundary in practice.
- `scripts/rag/types.py` holds `PipelineRunResult` (`:35`), the pipeline's return type, while `scripts/rag/stage.py` holds the types the pipeline passes around (`PipelineContext`, `PipelineStage`, `StageResult`). Both are imported together by the pipeline: `scripts/rag/stage_lifecycle.py:23` imports `rag.stage` and `:25` imports `rag.types`.
- `scripts/rag/models_config.py` holds exactly one dataclass, `RagConfigImpl`, and is imported by `scripts/rag/config_resolution.py`, `scripts/rag/stage_lifecycle.py:18`, and the test suite.
- The docs already treat the DTO modules as one family: `docs/21_rag/rag_04_dto-models-types.md:2`'s title is "DTO Models and Types (`scripts/rag/models_data.py`, `models_result.py`, `models_config.py`, `types.py`)". Mention counts (2026-12-14): `models_data.py` 9, `models_result.py` 7, `rag/exceptions.py` 6, `models_config.py` 6, `rag/types.py` 5, `rag/stage.py` 4, `rag/enums.py` 0, `rag/maintenance.py` 0, `rag/mcp/` 0 matches across `docs/`.

Gate facts that constrain any merge or deletion:
- `tools/check_module_size.py` enforces a 32768 B ceiling and `tools/check_module_size_baseline.txt` is empty (0 lines), so no rag module is grandfathered and no merge in this issue can produce a stale size-baseline entry.
- `tools/check_docstrings.py` fails on stale baseline entries (`tools/check_docstrings.py:219-232` reports "STALE BASELINE ENTRIES ... remove them (--update-baseline)"), and the rag rows in `tools/check_docstrings_baseline.txt` are `:202-236`, including `rag/enums.py` (`:203`), `rag/exceptions.py` (`:204`), `rag/mcp/__init__.py` (`:223`), `rag/models_config.py` (`:224`), `rag/models_data.py` (`:225`), `rag/models_result.py` (`:226`), `rag/stage.py` (`:228`), `rag/stages/__init__.py` (`:229`), `rag/stages/augment.py` through `rag/stages/search.py` (`:230-234`), and `rag/types.py` (`:235`). Deleting or merging any of those files therefore requires the baseline edit in the same commit, and the repository's current baseline already fails on two pre-existing stale rows unrelated to this issue (recorded in `piprev014`).

## Problem
- A file in a security-adjacent allowlist that contains no code is the worst kind of allowlist entry: a reviewer reading `tests/rag/test_fts_sync.py:345-351` believes the rag layer owns a sanctioned `chunks_fts` write path, and a future contributor could add one there expecting it to be sanctioned by precedent.
- An empty package (`scripts/rag/mcp/`) advertises an architectural boundary nobody implements: `rag` may not import `mcp_servers`, and the natural question "where does rag expose MCP-facing code?" has two answers today (`rag/mcp/`, empty; `scripts/mcp_servers/rag_pipeline/`, live).
- The vocabulary split makes every change touch multiple modules: adding a stage status touches `enums.py`, adding an ingestion failure reason touches `exceptions.py`, and adding a pipeline return field touches `types.py` while the pipeline's other types live in `stage.py`. Four modules under 2 KB each hold one concept family.
- `models_config.py` at 865 B for one dataclass is the layer's most-imported config type sitting in its own file, so the DTO family has four files where the docs describe one subject.
- None of this is caught by a gate: `tools/check_module_size.py` only enforces an upper bound, so fragmentation has no signal and drifts by adding one-file-per-name.

## Reason for Change
- Reviewer cost: reading the rag layer's vocabulary requires opening four small modules and knowing that `IngestionFailureReason` is in the "exceptions" file.
- Gate integrity: the `chunks_fts` allowlist should list files that can write, not files that exist.
- Docs alignment: the docs already describe the DTO modules as one family; the module layout should match, or the docs should state why four files exist.

## Implementation Intent
Two independent parts; the placeholder decision does not block the merges.

1. Placeholder decision (`scripts/rag/maintenance.py`, `scripts/rag/mcp/`) - owner decision:
   - Option A (recommended): delete both. `scripts/rag/maintenance.py` has zero importers and zero statements; its allowlist entry at `tests/rag/test_fts_sync.py:348` must be deleted in the same commit, leaving the two real writers (`scripts/db/schema_sql.py`, `scripts/agent/services/rag_maintenance_service.py`). `scripts/rag/mcp/` has zero importers and zero modules; `tools/check_docstrings_baseline.txt:223` must be deleted in the same commit.
   - Option B: keep them and state the reservation. If `rag/maintenance.py` is where rag-side `chunks_fts` maintenance is planned, the module must gain its first function (or a docstring that names the planned work) and the allowlist entry stays; if `rag/mcp/` is the planned rag-side MCP surface, a docs page must say what it will contain, because today no document mentions it.
   - Do not keep a file in a write-permission allowlist without either code or a written intent.
2. Merge candidates (each is a pure move; no name, no behavior, and no signature changes):
   - Candidate 1: `scripts/rag/types.py` into `scripts/rag/stage.py` (838 + 1954 = 2792 B). `PipelineRunResult` and the pipeline context/protocol types are one concept set, both imported by the same callers (`scripts/rag/stage_lifecycle.py:23,25`), and `types.py`'s other name (`RagQuery`) is deleted by `piprev004`, leaving one class in 838 B. Update `__all__` (`scripts/rag/stage.py:19`, currently without `PipelineRunResult`) and `scripts/rag/types.py:19-23`.
   - Candidate 2: `scripts/rag/models_config.py` into `scripts/rag/models_data.py` (865 + 2736 = 3601 B). Both are dataclass-only DTO modules, and `docs/21_rag/rag_04_dto-models-types.md:2` already documents them as one family. Do not also fold in `models_result.py` in the same step unless the owner wants one `models.py` (6711 B); record that as the wider option.
   - Candidate 3: `scripts/rag/enums.py` into `scripts/rag/exceptions.py` (1253 + 1696 = 2949 B), which removes the existing incoherence that `IngestionFailureReason` is an enum in the exceptions module (`scripts/rag/exceptions.py:51`) consumed by `scripts/rag/ingestion/chunk_splitter.py:33`. Name the result honestly (the module's own docstring already says "Exception hierarchy for the RAG and ingestion layer", `:1-3`). Do not merge the other direction (enums absorbing exceptions): `piprev010` shrinks `enums.py` to at most one enum, and an exceptions module absorbing enums keeps the smaller module name meaningful.
   - Rejected candidate - merging the stage modules under `scripts/rag/stages/` (`fusion.py` 1490, `mqe.py` 1781, `augment.py` 2048, `rerank.py` 2456): rejected. They are 2.0-2.5 KB of behavior each, not stubs; each module is one `PipelineStage` implementation with its own logging target (`scripts/rag/stages/search.py:19`), and no doc or code states a per-stage-file rule to preserve or break (`rg -n "stages/" docs/21_rag/rag_03_04_query_pipeline-search-stages.md` returns no layout statement). A single stages module would merge five independent failure-handling policies reviewed separately in `piprev012` and make `tests/rag/test_rag_stages.py`'s patch targets (`patch("rag.stages.search.RagRepository")`, `:145`) ambiguous.
   - Rejected candidate - merging `scripts/rag/diagnostics.py` (2836 B) or `scripts/rag/db_connection.py` (2932 B): rejected, they are above 2 KB and each is a distinct concern with its own tests (`tests/rag/test_diagnostics.py`, `tests/rag/test_db_connection.py`).
3. Sequencing rule: each merge is its own commit, and every commit in this issue must include the `tools/check_docstrings_baseline.txt` rewrite (`--update-baseline`) because the merged-away paths are baseline rows (`:203,204,223-226,228,235`).

## Target Files or Areas
- `scripts/rag/maintenance.py` - deletion or first implementation
- `scripts/rag/mcp/__init__.py` and `scripts/rag/mcp/` - deletion or documented reservation
- `scripts/rag/types.py` (`:19-23`, `:27-31`, `:35`) and `scripts/rag/stage.py` (`:19`, `:28`, `:41`, `:58`) - candidate 1
- `scripts/rag/models_config.py` (`:13`) and `scripts/rag/models_data.py` (`:17-104`) - candidate 2
- `scripts/rag/enums.py` (`:11-58`) and `scripts/rag/exceptions.py` (`:11-59`) - candidate 3
- `tests/rag/test_fts_sync.py` (`:345-351`) - DESIGN-2 allowlist edit
- `tools/check_docstrings_baseline.txt` (`:202-236`, rag rows)
- Importers to rewire per candidate: `scripts/rag/config_resolution.py`, `scripts/rag/stage_lifecycle.py` (`:18`, `:23`, `:25`), `scripts/rag/pipeline.py`, `scripts/rag/diagnostics.py`, `scripts/rag/repository.py`, `scripts/rag/llm_client.py`, `scripts/rag/llm_prompts.py`, `scripts/rag/augment.py`, `scripts/rag/ingestion/chunk_splitter.py` (`:33`), and the matching `tests/rag/**` and `tests/agent/**` imports
- `docs/21_rag/rag_04_dto-models-types.md` (`:2` title and its section headings), `docs/21_rag/rag_05_04-error-handling-reference.md` (`:101,116` name `scripts/rag/exceptions.py`), `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`, `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`, `docs/40_shared/shared_02_01_types_and_protocols-core-types.md` (`:50`, `:60`)

## Required Changes
- Deleting `scripts/rag/maintenance.py` and editing `tests/rag/test_fts_sync.py:345-351` must be one commit: leaving the allowlist entry is a stale claim in a test whose purpose is to pin sanctioned writers.
- Deleting `scripts/rag/mcp/__init__.py` and removing `tools/check_docstrings_baseline.txt:223` must be one commit; the gate reports stale baseline entries (`tools/check_docstrings.py:219-232`).
- Every merge must keep the moved names importable under the surviving module and update every importer in the same commit: `rg -n "from rag.types import|from rag.models_config import|from rag.enums import|from rag.exceptions import" scripts tests` must return zero matches for merged-away paths after the commit.
- `__all__` must be merged, not replaced: `scripts/rag/types.py:19-23` and `scripts/rag/stage.py:19` both declare `__all__`, and candidate 1 must produce one list containing `PipelineRunResult`.
- `scripts/rag/exceptions.py`'s `from __future__ import annotations` and `scripts/rag/models_data.py:12-13`'s `if TYPE_CHECKING: import RagHit` (used only by `TwoStageFetchResult`) must survive their merges.
- Docs that name a merged-away path must be rewritten in the same commit as the merge, otherwise the docs point at files that no longer exist: `docs/21_rag/rag_04_dto-models-types.md:2` and its headings, `docs/21_rag/rag_05_04-error-handling-reference.md:101,116` for `scripts/rag/exceptions.py`, and `docs/40_shared/shared_02_01_types_and_protocols-core-types.md`.
- Guard tests for the two placeholder deletions must follow the repository's removal style (`tests/agent/test_rag_get_cfg.py:161-165`, `tests/audit_store/test_removed_audit_names.py`), asserting the removed module cannot be imported (`pytest.raises(ImportError)` on `import rag.maintenance`).

## Constraints
- This issue changes no behavior, no name, and no signature: a merge that renames a class or changes a docstring's claims belongs to `piprev004`, `piprev010`, or `piprev014`, not here.
- Do not merge and delete in one commit: land the placeholder decision (part 1) separately from each merge (part 2) so a `check_docstrings.py` or `check_module_size.py` failure is attributable.
- Do not touch the `DESIGN-2` test's regex or its sanctioned db-side entry (`scripts/db/schema_sql.py`); only the `scripts/rag/maintenance.py` entry is in scope.
- Do not merge `scripts/rag/ingestion/**` modules in this issue: the ingestion tree is the ingester/crawler/chunk reviews' scope, and `scripts/rag/ingestion/chunk_splitter.py:33` is rewired only as an importer of candidate 3's surviving module.
- Do not re-decide which names are dead (`piprev004`), which enum values are reserved (`piprev010`), or the exception taxonomy (`piprev012`); a merge moves whatever those issues leave behind.
- Keep the import-linter contracts intact (`PYTHONPATH=scripts uv run lint-imports`): merges inside `rag` are neutral, but `scripts/rag/exceptions.py` is imported by ingestion and by `mcp_servers`-adjacent code paths only through `rag`, and no merge may create a `rag` to `mcp_servers` or `rag` to `agent` import.
- `tools/check_module_size.py` must stay green: candidate 2's widest form (a single `models.py` at 6711 B) is well under the 32768 B gate, but the merged file must not absorb any oversize module in the same commit.

## Acceptance Criteria
- `rg -n "rag\.maintenance|rag\.mcp" scripts tests docs` returns no match after part 1 under Option A, and `scripts/rag/maintenance.py` is absent from `tests/rag/test_fts_sync.py`'s allowlist; under Option B the file gains the implementation or documentation that justifies its allowlist entry.
- After the merges this issue adopts, `scripts/rag/` contains no module under 900 B other than package `__init__.py` files (`rg` over `stat -c%s` output), and the merged module count drops by exactly the number of adopted candidates.
- `uv run python tools/check_docstrings.py` reports no stale baseline entry for a merged-away or deleted path, and `uv run python tools/check_module_size.py` reports `ALL OK`.
- `uv run pytest tests/rag tests/agent -q`, `uv run ruff check .`, `uv run mypy scripts`, and `PYTHONPATH=scripts uv run lint-imports` stay green with zero changes to test assertions (an import line may change; an assertion may not).

## Testing Expectations
- Before any merge, capture the current test count as the characterization baseline (`uv run pytest tests/rag tests/agent -q`), and after each merge confirm the same count with only import lines changed in the diff (`git diff --stat -- tests/` shows only files whose sole change is an import).
- Add one reintroduction guard per placeholder deletion following `tests/agent/test_rag_get_cfg.py:161-165`, e.g. asserting `import rag.maintenance` raises `ImportError` and that `scripts/rag/mcp/` does not exist.
- After candidate 1, add an assertion that `rag.stage.PipelineRunResult` is the same object as the pipeline returns (`tests/rag/test_rag_pipeline.py` already asserts result fields; extend rather than duplicate).
- After candidate 3, run `uv run pytest tests/rag/ingestion/test_chunk_splitter.py tests/rag/test_fts_sync.py -q` to confirm the ingestion importer rewires cleanly, since `scripts/rag/ingestion/chunk_splitter.py:33` is the only consumer of `IngestionFailureReason`.
- Impact set per candidate: `uv run pytest tests/rag tests/agent/test_rag_get_cfg.py tests/tools/test_check_contract_drift.py -q`.

## Documentation Impact
- `docs/21_rag/rag_04_dto-models-types.md`: the title (`:2`) lists four files; after candidate 1 and 2 it must list the surviving modules, and its section headings must name the file each type now lives in.
- `docs/21_rag/rag_05_04-error-handling-reference.md:101,116`: both state the rag error classes are defined in `scripts/rag/exceptions.py`; under candidate 3 they must name the surviving module, and the paragraph must still state that `IngestionFailureReason` is the ingestion failure vocabulary.
- `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` and `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`: update the module paths they name for the merged types.
- `docs/40_shared/shared_02_01_types_and_protocols-core-types.md:50` names `rag.models_config.*` as the ingestion-TOML DTO and `:60` instructs "Do NOT re-export these names from `scripts/rag/types.py`; always import directly from `shared.types`" - both sentences must name the surviving modules under candidate 1 and candidate 2, and the `scripts/rag/types.py` warning must move with the module rather than disappear.
- `docs/21_rag/rag_01_system_overview.md:180` names the rag maintenance path only as agent-side admin maintenance and never names `scripts/rag/maintenance.py`, so part 1 needs no change there; verify with `rg -n "rag/maintenance" docs` before editing.
- Applies under the `docs/00_index.md` task-scope mapping for the `docs/21_rag/rag_04`, `rag_03_05`, `rag_03_06`, and `rag_05_04` pages.

## Out of Scope
- Deleting dead names (`piprev004`), the `PipelineStageName` vocabulary decision (`piprev010`), and the retrieval-leg exception taxonomy (`piprev012`).
- Splitting oversize rag modules: none is oversize (`tools/check_module_size_baseline.txt` is empty) and the largest, `scripts/rag/repository.py` at 13007 B and `scripts/rag/pipeline.py` at 11993 B, are reviewed by `piprev005` and `piprev001`.
- Merging the `rag/stages/*` stage modules and the ingestion modules (see the rejected candidates).
- Docstring baseline repair for pre-existing stale entries, which `piprev014` records.

## Dependencies
- `piprev004` should land first for candidate 1: `scripts/rag/types.py`'s only other name is the dead `RagQuery`, and merging 838 B of which one of two classes is dead moves dead code before deleting it. Either order works if the owner prefers, but the merge commit must not delete names (that is `piprev004`'s diff).
- `piprev010` shrinks `scripts/rag/enums.py`; landing it before candidate 3 makes the merged vocabulary module smaller and makes the guard tests name the surviving file once.
- `piprev014` edits `docs/21_rag/rag_04_dto-models-types.md` and the docstring baseline; coordinate the baseline rewrite (`--update-baseline`) with it so two issues do not rewrite the same rows in parallel.
- `tools/check_docstrings_baseline.txt` and `tests/rag/test_fts_sync.py` are shared gates: coordinate with the owner of the DESIGN-2 gate before editing the allowlist.

## Unresolved Questions
- Why `scripts/rag/maintenance.py` exists and why the DESIGN-2 allowlist names it: `不明`. No document, comment, or ADR mentions it, it has zero importers, and the live rag maintenance code is in `scripts/agent/services/rag_maintenance_service.py`.
- What `scripts/rag/mcp/` was created for: `不明`. No file inside, no importer, no docs mention.
- Whether the owner wants the DTO family in one module or in two: `不明`. The docs treat it as one family, but `docs/21_rag/rag_04_dto-models-types.md` is organized by section rather than by file, so either layout is documentable.
- Whether a merged module name should follow the current names (`stage.py`, `models_data.py`, `exceptions.py`) or be renamed to express the concept: `不明`, and renaming widens the diff because docs name the current files.

## AI Implementation Instruction
Do part 1's evidence step first and do not delete anything: confirm the two placeholders are unreferenced (`rg -n "rag\.maintenance|from rag import maintenance|rag\.mcp|from rag import mcp" scripts tests docs`), report the DESIGN-2 allowlist consequence (`tests/rag/test_fts_sync.py:345-351`), and ask the owner for the Option A or B decision before removing a file that a security-adjacent gate names. Then land candidate 1 alone: move `PipelineRunResult` into `scripts/rag/stage.py`, merge the two `__all__` lists, rewire importers, run `uv run mypy scripts` and `uv run pytest tests/rag tests/agent -q`, and finish the commit with `uv run python tools/check_docstrings.py --update-baseline` followed by `uv run python tools/check_docstrings.py` to prove no stale entry remains. Do candidates 2 and 3 only after candidate 1 is green, one commit each, and stop if a test assertion (not an import) has to change - that means the merge is not behavior-preserving.

## Traceability
- Finding: two rag modules with zero statements (one of them in a write-permission allowlist) plus a vocabulary split across four sub-2KB modules that one docs page already treats as one family.
- Evidence: `scripts/rag/maintenance.py` (119 B, full content); `scripts/rag/mcp/__init__.py` (34 B, only file in the package); `scripts/rag/types.py:19-23,27-31,35`; `scripts/rag/stage.py:19,28,41,58`; `scripts/rag/models_config.py:13`; `scripts/rag/models_data.py:17-104`; `scripts/rag/models_result.py:19-85`; `scripts/rag/enums.py:11-58`; `scripts/rag/exceptions.py:1-3,11-59`; `scripts/rag/ingestion/chunk_splitter.py:33,93,103,106-118`; `scripts/rag/stage_lifecycle.py:18,23,25`; `scripts/agent/startup_banner.py:18`; `scripts/agent/commands/cmd_session.py:49`; `scripts/db/schema_sql.py`; `tests/rag/test_fts_sync.py:345-351`; `tests/tools/test_generate_reference_table.py:5,116`; `tools/check_docstrings.py:219-232`; `tools/check_docstrings_baseline.txt:202-236`; `tools/check_module_size_baseline.txt` (empty); `.importlinter` (contract `rag-no-agent-or-mcp_servers`); `docs/21_rag/rag_04_dto-models-types.md:2`; `docs/21_rag/rag_05_04-error-handling-reference.md:101,116`; `docs/40_shared/shared_02_01_types_and_protocols-core-types.md`; `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`.
- Related done work: `issues/done/20260926-072314_rewrite_dto_models_config_to_document_RagConfigImpl.md`, `issues/done/20261108-131010_ragrev006_rrf-merge-drops-signals.md` (module-boundary precedent for keeping retrieval code in `repository.py`).
- Related open issues: `piprev001`, `piprev004`, `piprev005`, `piprev010`, `piprev012`, `piprev014`.
