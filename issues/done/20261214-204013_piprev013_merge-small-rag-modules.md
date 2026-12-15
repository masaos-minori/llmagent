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

## Adversarial Verification (2026-12-15)
Verification method: re-read every cited site at HEAD `7f878cd0fedc9ddde8692dce62d4445a2361b2d0`, ran the three
gates this issue touches (`tools/check_docstrings.py`, `tools/check_module_size.py`,
`tools/check_contract_drift.py`), enumerated importers and `__all__` membership with an AST/regex scan over
`scripts tests tools docs config registry .github`, measured sizes with `stat -c%s`, read the two placeholder
files' git history, and compared every docs line and module this issue would edit against the 13 Frozen Plans
(`plans/20261215-*`). No behavior claim required a probe test: the issue asserts file layout, sizes, and gate
behavior, all directly observable. No production file was modified.

### Confirmed as written
- `scripts/rag/maintenance.py` (119 B) is a module docstring plus `from __future__ import annotations` and has no
  importer: `rg -n "rag\.maintenance|from rag import maintenance" scripts tests` returns only the DESIGN-2
  allowlist string itself (`tests/rag/test_fts_sync.py:349`). Git history explains the entry: the file held
  `RagDbMaintenanceService` (`rotate`, `rebuild_fts`) until commit `5c969a02d` ("refactor: delete dead-code
  RagDbMaintenanceService class", -49 lines), and `git show 5c969a02d^:tests/rag/test_fts_sync.py` shows the
  allowlist already named `scripts/rag/maintenance.py` at `:241`, so the permission outlived the code it
  sanctioned. The live writers the gate actually pins are `scripts/db/schema_sql.py:59-71` and
  `scripts/agent/services/rag_maintenance_service.py:71,73,179`.
- DESIGN-2 gate mechanics: the allowlist literal is `tests/rag/test_fts_sync.py:346-350`, the scan bases are
  `scripts/rag`, `scripts/agent`, `scripts/db`, and the assertion is `assert offenders == []` (`:364`). The
  allowlist only *permits*, so deleting the file while keeping the entry leaves the test green - the gate cannot
  catch the stale entry, which is the consequence `:32` and `:48` describe.
- `scripts/rag/mcp/`: `__init__.py` (34 B) is the only file, and `rag.mcp` has zero references in `scripts`,
  `tests`, `docs`, `config`, `registry`, or `.github` besides `tests/tools/test_generate_reference_table.py:5,116`
  (generator names in `tools/generate_reference_table.py`) and the baseline row. `.importlinter` declares 10
  contracts, all `type = forbidden`, and none names `rag.mcp`, so removing the package changes no contract.
- Baseline facts: `tools/check_docstrings_baseline.txt` is 258 lines of `<relpath>\t<issue kind>` keyed relative
  to `scripts/` (not `scripts/rag/...`), and the rag block is `:202-236` with `rag/enums.py` `:203`,
  `rag/exceptions.py` `:204`, `rag/mcp/__init__.py` `:223`, `rag/models_config.py` `:224`,
  `rag/models_data.py` `:225`, `rag/models_result.py` `:226`, `rag/stage.py` `:228`, `rag/types.py` `:235` - all
  as cited. `scripts/rag/maintenance.py` has **no** baseline row (its docstring passes the checker), so Option A's
  maintenance deletion needs no baseline edit at all; only the allowlist edit must share that commit.
- Gate state at HEAD: `check_module_size.py` limit is 32768 B (`tools/check_module_size.py:5`), its baseline file
  is 0 lines, and it prints `ALL OK`; `check_contract_drift.py` prints `No drift found.`; `check_docstrings.py`
  prints `OK - no new violations (258 grandfathered in the baseline).`
- Merge safety against mock patching: `rg -n 'patch\("rag\.(enums|types|models_config|models_data|exceptions|stage)\.'`
  over `scripts tests` returns nothing, so no candidate moves a patched name, and `tools/check_mock_patch_targets.py`
  is green at HEAD. The stage-module patch target the rejected candidate relies on is exact
  (`tests/rag/test_rag_stages.py:145` patches `rag.stages.search.RagRepository`).
- `IngestionFailureReason` consumers are the ingestion modules
  `chunk_splitter.py`, `chunk_preparation.py`, `chunk_grouping.py`, `file_routing.py`, `ingester.py`,
  `embedding.py` plus `tests/rag/ingestion/{test_chunk_grouping,test_ingester,test_chunk_splitter,test_rag_ingester}.py`;
  the only docs mention is `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:142`.
- Docstring quotes: `scripts/rag/exceptions.py:1-3` is "Exception hierarchy for the RAG and ingestion layer.",
  `scripts/rag/models_data.py:12-13` is the TYPE_CHECKING `RagHit` import used by `TwoStageFetchResult`, and
  `docs/21_rag/rag_01_system_overview.md:180` never names `scripts/rag/maintenance.py`.
- Importer sets measured at HEAD (`^\s*(from rag\.<m> import|import rag\.<m>)`, site counts): `rag.types` 2
  `scripts/` + 5 `tests/`; `rag.stage` 10 + 9; `rag.models_config` 3 + 7; `rag.models_data` 13 + 7 (one of them
  `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`); `rag.enums` 12 + 4; `rag.exceptions` 14 + 27.
- Sizes in the `:14-29` table match `stat -c%s` at HEAD for every row.

### Corrections to the issue text
1. `:7` "22 modules": the `scripts/rag/` tree holds 51 `.py` files - 20 at the top level, 6 in `stages/`, 24 in
   `ingestion/`, 1 in `mcp/`. 26 if the ingestion subtree is excluded. No reading of "22" matches the tree.
2. `:45` "the repository's current baseline already fails on two pre-existing stale rows unrelated to this issue
   (recorded in `piprev014`)": **false at HEAD**. `tools/check_docstrings.py` reports zero new violations and
   prints no `STALE BASELINE ENTRIES` block, and `piprev014` records six stale docstring or comment *claims* in
   `scripts/rag/`, not stale baseline rows. The real coupling is narrower and stronger than the issue states: both
   issues can delete baseline row `:228` (`rag/stage.py`, "missing separator") and both can edit
   `scripts/rag/stage.py` (piprev014's owner-decision item at `:28-32`). `:128`'s "docstring baseline repair for
   pre-existing stale entries, which `piprev014` records" must be read as piprev014's docstring-claim fixes.
3. `:72` "every commit in this issue must include the `--update-baseline` rewrite": `--update-baseline` rewrites
   **all 258 entries** from the current violation set (`write_baseline`, `tools/check_docstrings.py:158-165`,
   called at `:205-210`). Used per commit it rewrites rows this issue does not touch (colliding with piprev014's
   own baseline coordination) and silently grandfathers any *new* violation a merge introduces instead of failing.
   The safe form is to delete the specific rows for merged-away paths (`:203`, `:223`, `:224`, `:235` as
   applicable) and then run the checker to prove no stale entry remains. Related rule the issue does not state:
   a merge that rewrites the *surviving* module's first docstring line - which `check_docstrings.py` compares
   against `scripts/<relpath>` (`:69-104`) and which "missing separator" rows (`rag/stage.py:228`,
   `rag/exceptions.py:204`, `rag/models_data.py:225`) are about - turns that surviving row stale in the same
   commit, so that row must be deleted too.
4. `:37` and `:69` "piprev010 shrinks `enums.py` to at most one enum": **false**. Frozen piprev004 `REQ-006`
   deletes `HitKind`, `SearchBackend`, and `MqeStatus` and explicitly keeps `PipelineStageName`, `PipelineOutcome`,
   and `StageStatus` (`plans/20261215-082930_piprev004_drop-unused-rag-vocabulary.md:35,51`), and Frozen piprev010
   renames the first into `RefinerStageName`. Three enums survive. Measured byte effect: 1253 B minus the three
   deleted enum blocks = 792 B before piprev010's shrink of the six-member class. `enums.py` therefore lands
   **under the 900 B floor this issue's own acceptance criterion sets**, which makes candidate 3 mandatory rather
   than optional once the pipeline lands. The same arithmetic makes candidates 1 and 2 mandatory too, measured by
   applying each Frozen Plan's own deletions to the file text: `types.py` 838 B -> 678 B after piprev004 `REQ-005`
   deletes `RagQuery` (`scripts/rag/types.py:21` `__all__` entry 16 B, `:26-31` declaration 143 B; piprev004 cites
   the block as `:26-31`), and `models_config.py` 865 B -> 821 B after piprev009 `REQ-007` deletes `embed_retry` and
   `embed_workers` (`scripts/rag/models_config.py:36-37`, 44 B;
   `plans/20261215-110742_piprev009_sqlite-default-conflict.md:43`). So after the Frozen pipeline lands, three of
   the four modules this issue proposes to merge sit below 900 B, and acceptance criterion 2 cannot be met by
   leaving the split as it is.
5. `:69` "Do not merge the other direction (enums absorbing exceptions)": the rejection rests on the premise
   corrected in item 4, and the measured docstrings point the other way. `scripts/rag/enums.py:1-3` already reads
   "StrEnum definitions for the RAG and ingestion layer." and `exceptions.py:1-3` reads "Exception hierarchy ...".
   Moving `IngestionFailureReason` into `enums.py` keeps both module names true to their content and rewires 10
   importer files; the issue's direction moves three live *stage* enums into a module named `exceptions` and
   rewires 12 `scripts/` files plus 4 test files, then leaves a module whose name contradicts its content unless
   it is renamed (which `:95` forbids). Both directions are behavior-preserving; the smaller diff and honest names
   favor the reverse move. See `## Proposed Realization Approach` item 3.
6. `:39` and `:82` line citations in `scripts/rag/stage_lifecycle.py`: the imports are `rag.enums` `:15`,
   `rag.llm_client` `:16`, `rag.models_config` `:17`, `rag.models_data` `:18`, `rag.models_result` `:19`,
   `rag.stage` `:20`, `rag.stages.*` `:21-25`, `rag.types` `:26`. The file does not import `rag.exceptions` at
   all, so `:39`'s "imports from stage.py, types.py, exceptions.py" and `:82`'s `:18,23,25` are wrong. The
   `chunk_splitter.py` citations `:33,93,103,106-118` are correct.
7. `:41` docs mention counts match neither scan form. With the qualified form `scripts/rag/<name>.py`:
   models_data 7, exceptions 6, types 5, stage 4, models_config 1, enums 0, maintenance 0, `rag/mcp/` 0. With the
   bare form `<name>.py` (which also matches other layers' files): models_data 10, exceptions 12, types 21,
   models_result 8, models_config 7, stage 7, enums 4. Consequently the `## Traceability` citation of
   `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` is not evidence for this issue: its `models_config`
   hits (`:40`, `:50`) and `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md:54` name
   `scripts/mcp_servers/github/github_models_config.py`, and `config/github_mcp_server.toml:6` is the same
   homonym.
8. `:68` and `:101` "one `models.py` (6711 B)": measured 2736 + 865 + 3110 = 4711 B, and 3556 B after piprev004
   deletes five DTOs from `models_result.py` (823 B) and two from `models_data.py` (332 B). Both are far under the
   32768 B gate, so the conclusion is unaffected; the number is not.
9. `:70` "its own logging target (`scripts/rag/stages/search.py:19`)": `:19` is `from shared.logger import Logger`;
   the per-stage target is `scripts/rag/stages/search.py:25` (`Logger(__name__, "/opt/llm/logs/search.log")`).
   The rejection decision itself stands.
10. `:105` acceptance criterion 2 needs three adjustments. `scripts/rag/mcp/__init__.py` (34 B) is a package
    `__init__.py`, so it is exempt: the sub-900 B non-init set at HEAD is maintenance.py (119), types.py (838),
    models_config.py (865), and the smallest module any candidate must leave above the floor is
    `scripts/rag/ingestion/language_resolver.py` (1102 B), so criterion 2 is satisfiable by part 1 plus candidates
    1 and 2 plus any candidate-3 variant that leaves both modules at or above 900 B. Second, the clause "the
    merged module count drops by exactly the number of adopted candidates" fails for the candidate-3 variant in
    item 5, which moves a name without deleting a module; the criterion must then count deleted modules only.
    Third, nothing enforces a lower bound: `tools/check_module_size.py` measures only the 32768 B ceiling and its
    baseline is empty, so the 900 B rule is issue-local, exactly as `:52` states.
11. `:92` guard style: the repository's removal guards are `pytest.raises(ModuleNotFoundError)` with
    `importlib.import_module` (`tests/agent/test_rag_get_cfg.py:154-159`) and `tests/audit_store/test_removed_audit_names.py`.
    `ImportError` works (`ModuleNotFoundError` is its subclass), but the existing form is `ModuleNotFoundError`.
    The guard module this issue should append to already exists in the pipeline: Frozen piprev004 creates
    `tests/rag/test_removed_rag_names.py` and Frozen piprev010 appends to it (`plans/20261215-082930_...:56`,
    `plans/20261215-*piprev010*:56`), so a third guard module is avoidable.

### Facts the issue omits that a plan must treat as target rows
- `tools/_contract_manifests.py:108` maps `config/ingester.toml` to `dto_file="scripts/rag/models_config.py"`
  (`RagConfigImpl`). `tools/check_contract_drift.py` reads every mapped `dto_file` (`_read_text` `:79-84`,
  `_dto_fields` `:202-211`, `_config_dto_drift` `:216-233`) and raises `CheckInputError: cannot read mapped source
  scripts/rag/models_config.py` if the path disappears, so candidate 2 must edit that manifest in the same commit.
  `tests/tools/test_check_contract_drift.py::test_mapping_paths_exist` (`:232-241`) asserts every mapped
  `dto_file` exists and `test_main_returns_0_for_live_repository` (`:273`) runs the checker against the live
  repository; both fail on an unmigrated manifest. `:137` (`ChunkSettings` <- `config/chunk_splitter.toml`,
  `dto_file="scripts/rag/models_data.py"`) needs the same treatment only in the single-`models.py` form. The issue
  lists `tests/tools/test_check_contract_drift.py` under Testing Expectations (`:114`) but never the manifest it
  would break.
- `scripts/shared/types.py:82` is a docstring line inside the `RagConfig` protocol's "Related config types live in"
  block naming `rag.models_config.RagConfigImpl (concrete implementation of this contract)`. The issue never names
  the file. Import scans do not surface it, because the reference lives in a docstring rather than an import, so
  candidate 2 must re-point that line to `rag.models_data.RagConfigImpl` in the same commit or the merge leaves a
  live cross-reference to a deleted module inside the shared layer. The Frozen `piprev009` Plan holds the only other
  target row on this file (`plans/20261215-110742_...:65`) and its edit is the `RagConfig` protocol field deletion at
  `:74,103-108`, which does not touch `:82`; no other pending Plan holds a target row there, so the fix belongs to
  this issue's commit 2.
- `tests/agent/test_rag_get_cfg.py:161-166` (`test_pipeline_stage_result_not_in_rag_types`) does `import
  rag.types`. In the issue's direction for candidate 1 that import raises `ModuleNotFoundError`, so the guard must
  move with the type (an import-only change). The issue cites this file only as a guard-style precedent (`:92`,
  `:111`), not as a file to edit.
- `docs/40_shared/shared_02_01_types_and_protocols-core-types.md:60` is an architectural rule that names a file
  candidate 1 deletes: "Do NOT re-export these names from `scripts/rag/types.py`; always import directly from
  `shared.types`." Frozen piprev004 records reading that line as the evidence that its `__all__` edit keeps the
  rule satisfied (`plans/20261215-082930_...:78`), and `:120` correctly requires the sentence to move rather than
  disappear - but piprev004 lists that page as its own affected area, so this is an overlap, not a free edit.
- Docs and code ownership against the 13 Frozen Plans, measured by comparing `Implementation Target Files` rows
  (a file another Plan holds a target row for is not freely editable; plans that name a file only in their
  reference tables are recorded separately):
  `docs/21_rag/rag_04_dto-models-types.md` is targeted by piprev001, piprev004, and piprev010 (piprev012 names it
  only as a reference row, `plans/20261215-125921_...:79`), and
  piprev004 explicitly records that its `:2` title and its `models_data.py` / `models_result.py` / `models_config.py`
  / `types.py` section headings stay untouched "because all four modules survive; only piprev013 changes them"
  (`plans/20261215-082930_...:153`) - that sentence is the pipeline's delegation of `:117`'s work to this issue.
  `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:68,70` (section 7.4, `scripts/rag/types.py`) is
  targeted by piprev001, piprev002, piprev005, piprev006, and piprev007; `docs/21_rag/rag_05_04-error-handling-reference.md`
  by piprev004 and piprev009 (piprev007 and piprev010 name it only as reference rows, and piprev012's `:60` row is
  likewise a `Reference Files` row, so it holds no target row here);
  `docs/40_shared/shared_02_01_...` by no other Plan - piprev004 lists it only as a reference row
  (`plans/20261215-082930_...:78`), so this issue is its only writer; `scripts/rag/types.py` by
  piprev001 and piprev004; `scripts/rag/stage.py` by piprev005 only; `scripts/rag/models_config.py` by
  piprev009 only (piprev002, piprev003, piprev004, and piprev007 name it only as reference rows);
  `scripts/rag/enums.py` by piprev004 and piprev010; `scripts/rag/exceptions.py` by piprev004 (piprev012 names it
  only as a reference row); `scripts/rag/models_data.py` by piprev004; `scripts/rag/config_resolution.py` by
  piprev007 and piprev009; `scripts/rag/pipeline.py` by piprev001, piprev003, piprev008, and piprev011;
  `scripts/rag/stage_lifecycle.py` by piprev001, piprev008, and piprev011;
  `tests/agent/test_rag_get_cfg.py` by piprev009 only; `tools/_contract_manifests.py` by piprev009 only
  (piprev004, piprev007, and piprev010 name it only as reference rows); `tests/rag/test_fts_sync.py` and
  `tools/check_docstrings_baseline.txt` by no other Plan - piprev005 names that test file only as a reference row
  (`plans/20261215-085053_...:56`) and piprev003 and piprev004 name the baseline only as reference rows.
  `scripts/rag/maintenance.py`, `scripts/rag/mcp/`, the six `scripts/rag/ingestion/` importers, the four
  `tests/rag/ingestion/` test modules, `docs/21_rag/rag_00_document-guide.md`,
  `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `docs/21_rag/rag_03_01_query_pipeline-overview.md:88,90`
  and `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:25,27` are targeted by no pending Plan.
- `docs/21_rag/rag_00_document-guide.md:111` is the chapter-map row "DTO: models_data, models_result,
  models_config, types", which candidate 2 makes stale; no pending Plan targets the page.
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:142` names `scripts/rag/exceptions.py` as the home of
  `IngestionFailureReason`; it is edited only by the candidate-3 variant in item 5. No pending Plan targets it.
- `docs/21_rag/rag_03_01_query_pipeline-overview.md:88,90` and
  `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:25,27` name `scripts/rag/stage.py`; they stay
  correct in the issue's direction for candidate 1 and become stale in the reverse direction.
- `pyproject.toml`'s coverage `omit` list (`:160-183`) names only `scripts/rag/ingestion/*` files, so no candidate
  leaves a stale coverage entry; `setuptools.packages.find` includes `rag*` by pattern, so deleting the `rag/mcp`
  package needs no packaging edit. `registry/manifests/*.yaml` contains no reference to any candidate module.

## Proposed Realization Approach
Owner-decision items resolved by measurement into recommended options; each part is its own commit and no step
renames a class or changes behavior.

1. Part 1, placeholders: **Option A (delete both)**, with two measured refinements.
   - `scripts/rag/maintenance.py`: delete it and delete `tests/rag/test_fts_sync.py:349` in the same commit.
     History shows the entry outlived the class it sanctioned (`5c969a02d`), so Option B's "reserved for planned
     rag-side `chunks_fts` maintenance" has no remaining evidence: the sanctioned rag-DB maintenance owner is
     `scripts/agent/services/rag_maintenance_service.py`, and `docs/21_rag/rag_01_system_overview.md:180` already
     documents maintenance as agent-side only. No baseline row exists for this file, so no baseline edit belongs in
     this commit.
   - `scripts/rag/mcp/`: delete the package and baseline row `:223` in the same commit. Option B would require a
     document describing a planned surface, and no document, config, or contract names `rag.mcp` today; the MCP-facing
     rag surface already has one documented owner (`scripts/mcp_servers/rag_pipeline/`, documented in `docs/22_mcp/`).
   - Guards: append `test_rag_maintenance_module_removed` and `test_rag_mcp_package_removed` to
     `tests/rag/test_removed_rag_names.py`, the guard module Frozen piprev004 creates and Frozen piprev010 appends
     to, in that module's existing style rather than adding a new guard file.
2. Candidate 1 (`types.py` + `stage.py`): **adopt, in the issue's direction, keeping the name `scripts/rag/stage.py`**.
   Reasons: `stage.py` (1954 B) is the larger and more specific owner of the pipeline's in-process types, the merged
   module needs no new import to satisfy `PipelineRunResult`'s annotations (`stage.py:17` already imports
   `SearchDiagnostics`, and the TYPE_CHECKING `StageResult` import at `types.py:13` becomes local), and the four docs
   lines that name `scripts/rag/stage.py` stay correct. Merged `__all__`, measured against the lists as the Frozen
   batch leaves them: `PipelineContext`, `PipelineStage`, `StageResult`, `StageStatus`, `PipelineRunResult`,
   `SearchDiagnostics` (`RagHit` is absent because the Frozen `piprev005` Plan's `AC-2` removes that entry from
   `stage.py`'s `__all__` while keeping the import, and `RagQuery` is absent because piprev004 deletes it first;
   `PipelineRunResult` is in neither list at HEAD). `types.py:19-23` also re-exports `SearchDiagnostics`, which no
   consumer imports from `rag.types` - all 18 sites import it from `rag.models_result` - so the merged list must
   either keep that facade entry or record dropping it as a name removal, which is piprev004's kind of work, not a
   pure move. Rewire 2 `scripts/` importers
   (`pipeline.py:47`, `stage_lifecycle.py:26`), 5 test importers, and the `tests/agent/test_rag_get_cfg.py:161-166`
   guard; rewrite `docs/40_shared/shared_02_01_...:60` so the re-export prohibition names `scripts/rag/stage.py`;
   delete baseline row `:235` and, only if `stage.py`'s first docstring line is rewritten into the em-dash form, row
   `:228` too. Land after Frozen piprev004 (its `RagQuery` deletion) and after the Frozen Plans that hold a target
   row in `scripts/rag/types.py` (piprev001, piprev004) and `scripts/rag/stage.py` (piprev005, whose `AC-2` removes
   the `RagHit` entry from that module's `__all__` before this candidate unions it), and after the Frozen
   Plans that hold a target row in every rewire site this candidate touches (`scripts/rag/pipeline.py`: piprev001,
   003, 008, 011; `scripts/rag/stage_lifecycle.py`: piprev001, 008, 011; the five test importers: piprev001, 003,
   008, 009, 010).
3. Candidate 3 (`enums.py` + `exceptions.py`): adopt the **reverse move** as the recommended form, and record the
   issue's direction as the rejected alternative. Move `IngestionFailureReason` (`exceptions.py:51-59`, 346 B, 6
   members) into `scripts/rag/enums.py` together with dropping the now-unused `from enum import StrEnum` import
   (`exceptions.py:8`), and rewire the 6 ingestion importers plus 4 test importers. No module docstring edit is
   needed: `enums.py:1-4` already reads "StrEnum definitions for the RAG and ingestion layer." and stays true, and
   `exceptions.py:1-4` already reads "Exception hierarchy for the RAG and ingestion layer." and stays true after the
   move, because `ChunkFormatError`, `PipelineValidationError`, and `TokenizationError` remain ingestion-facing - so
   baseline rows `:203` and `:204` both stay valid and neither belongs in the commit. Measured consequences:
   `enums.py` 792 B after piprev004's three enum deletions plus the moved enum block, and `exceptions.py` 1332 B
   after piprev004 `REQ-007` and 960 B after also moving `IngestionFailureReason` out, so both clear the 900 B floor
   while keeping both module names true to their content; docs work is one line
   (`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:142`), and the three `scripts/rag/exceptions.py` citations in
   `docs/21_rag/rag_05_04-error-handling-reference.md` (`:67,100,116`) stay correct, which the issue's direction
   would break and `:118` would then have to rewrite against piprev004/007/009/010/012's ownership of that page.
   Baseline: delete row `:204` only if `exceptions.py`'s first docstring line changes; `enums.py` row `:203` stays
   because the module survives. Reject the issue's direction (enums into exceptions): it rewires 12 `scripts/` files
   and 4 test files for no size benefit, moves live stage enums into a module named `exceptions`, and its stated
   reason ("enums absorbs at most one enum") is corrected by verification item 4. If the owner instead wants one
   vocabulary module, name it for that concept in a separate commit, because `:95` and `:140` already treat renaming
   as out of scope for a merge.
4. Candidate 2 (`models_config.py` + `models_data.py`): **adopt, keeping the name `scripts/rag/models_data.py`**.
   Both are dataclass-only DTO modules with disjoint imports (`models_config.py` needs only `dataclass`), so the merge
   is import-union only; keep `@dataclass` mutability on `RagConfigImpl` and `@dataclass(frozen=True)` on the seven
   `models_data.py` classes unchanged. Rewire the `rag.models_config` importers - 3 `scripts/` and 7 test importers at
   HEAD, nine at execution time because the Frozen `piprev011` Plan deletes the `scripts/rag/pipeline.py` import with
   the two casts it served - edit
   `tools/_contract_manifests.py:108` in the same commit (verification item: `check_contract_drift.py` reads mapped
   sources), re-point the `RagConfig` protocol docstring at `scripts/shared/types.py:82` to
   `rag.models_data.RagConfigImpl` in the same commit, delete baseline row `:224`, and rewrite
   `docs/21_rag/rag_04_dto-models-types.md:2,19,103` plus
   `docs/21_rag/rag_00_document-guide.md:111` and `docs/40_shared/shared_02_01_...:50` (`rag.models_config.*`).
   Reject the single-`models.py` form: it is 4711 B today (3556 B after piprev004), it would strand a third
   contract row (`:137`), and `SearchDiagnostics` has 18 import sites across 13 test modules and 6 `scripts/` files, so
   folding `models_result.py` in maximizes churn for no gate benefit.
5. Sequencing: land part 1 first (it touches files no other Plan owns), then candidates 2, 3, 1 in that order, each
   as its own commit, and land the whole issue **after** the eleven Frozen Plans that share a target row with it,
   measured against their `Implementation Target Files` rows: piprev001, 004 (`scripts/rag/types.py`), piprev005
   (`scripts/rag/stage.py`), piprev009 (`scripts/rag/models_config.py`, `scripts/rag/config_resolution.py`,
   `scripts/shared/types.py`, `tools/_contract_manifests.py`), piprev004, 010 (`scripts/rag/enums.py`,
   `tests/rag/test_removed_rag_names.py`), piprev004 (`scripts/rag/exceptions.py`, `scripts/rag/models_data.py`),
   piprev001, 003, 008, 011 (`scripts/rag/pipeline.py`, `scripts/rag/stage_lifecycle.py`), piprev001, 002, 005,
   006, 007 (`docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`), and piprev001, 004, 010
   (`docs/21_rag/rag_04_dto-models-types.md`); this issue would otherwise re-edit those Plans' work. piprev012
   shares no target row - its `scripts/rag/exceptions.py` and `docs/21_rag/rag_05_04-error-handling-reference.md`
   entries are `Reference Files` rows - so no ordering between the two is justified by ownership.
   Per commit: surgical baseline-row deletion plus `uv run python tools/check_docstrings.py`
   (no blanket `--update-baseline`, verification item 3), `tools/check_contract_drift.py` and
   `tools/check_module_size.py` for the manifest and size gates, `PYTHONPATH=scripts uv run lint-imports` for the
   layering contracts, and the characterization run `uv run pytest tests/rag tests/agent tests/mcp_servers/rag_pipeline -q`
   plus `tests/tools/test_check_contract_drift.py` for candidate 2 (the rag-pipeline MCP service imports
   `rag.enums`, `rag.exceptions`, and `rag.models_data`, which this issue rewires and which `tests/rag tests/agent`
   alone would not cover).
6. Criterion repair for the plan: state acceptance criterion 2 as "no non-init module under 900 B", count deleted
   modules separately from moved names, and record that no gate enforces a lower bound. If the owner wants the 900 B
   floor enforced rather than reviewed, that is a separate follow-up issue for `tools/check_module_size.py`, not a
   side effect of this issue's merges.

## Traceability
- Finding: two rag modules with zero statements (one of them in a write-permission allowlist) plus a vocabulary split across four sub-2KB modules that one docs page already treats as one family.
- Evidence: `scripts/rag/maintenance.py` (119 B, full content); `scripts/rag/mcp/__init__.py` (34 B, only file in the package); `scripts/rag/types.py:19-23,27-31,35`; `scripts/rag/stage.py:19,28,41,58`; `scripts/rag/models_config.py:13`; `scripts/rag/models_data.py:17-104`; `scripts/rag/models_result.py:19-85`; `scripts/rag/enums.py:11-58`; `scripts/rag/exceptions.py:1-3,11-59`; `scripts/rag/ingestion/chunk_splitter.py:33,93,103,106-118`; `scripts/rag/stage_lifecycle.py:18,23,25`; `scripts/agent/startup_banner.py:18`; `scripts/agent/commands/cmd_session.py:49`; `scripts/db/schema_sql.py`; `tests/rag/test_fts_sync.py:345-351`; `tests/tools/test_generate_reference_table.py:5,116`; `tools/check_docstrings.py:219-232`; `tools/check_docstrings_baseline.txt:202-236`; `tools/check_module_size_baseline.txt` (empty); `.importlinter` (contract `rag-no-agent-or-mcp_servers`); `docs/21_rag/rag_04_dto-models-types.md:2`; `docs/21_rag/rag_05_04-error-handling-reference.md:101,116`; `docs/40_shared/shared_02_01_types_and_protocols-core-types.md`; `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`.
- Related done work: `issues/done/20260926-072314_rewrite_dto_models_config_to_document_RagConfigImpl.md`, `issues/done/20261108-131010_ragrev006_rrf-merge-drops-signals.md` (module-boundary precedent for keeping retrieval code in `repository.py`).
- Related open issues: `piprev001`, `piprev004`, `piprev005`, `piprev010`, `piprev012`, `piprev014`.
