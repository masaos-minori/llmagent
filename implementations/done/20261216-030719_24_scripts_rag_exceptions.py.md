## Goal

- Delete the `IngestionFailureReason` block (`:51-59`) and the `from enum import StrEnum` import (`:8`) from `scripts/rag/exceptions.py`, so the module holds only exception classes and no unused import (REQ-005).

## Scope

**Release unit**: ingestion enum moved to the enum module

## Assumptions

- Verified at HEAD 146f02001: `:8` is `from enum import StrEnum`, used only by `IngestionFailureReason` at `:51`; the file's declarations after `:8` are exception classes ending with `RagPipelineError` (`:47-48`) immediately before the enum block at `:51-59`.
- `Gated`: `plans/done/20261215-082930_piprev004_drop-unused-rag-vocabulary.md` phase 6 - that Plan's `REQ-007` deletes `EmbeddingSchemaError`, `SearchQueryError`, and `UnknownMetadataError` from this file, shrinking it to 1332 B and moving the `IngestionFailureReason` block's position below the HEAD number recorded here
- Verified at HEAD 146f02001: `:1-3` is the docstring `"""scripts/rag/exceptions.py` / blank / `Exception hierarchy for the RAG and ingestion layer.`", which `tools/check_docstrings_baseline.txt:202` records as a grandfathered `missing separator` row that this Plan must not touch (AC-4).
- `ChunkFormatError`, `PipelineValidationError`, and `TokenizationError` remain in the module after this commit, which is what keeps the docstring's "and ingestion layer" claim true (Plan row evidence).

## Design decisions

- Delete the `StrEnum` import in the same commit as the class: `ruff` `F401` is enabled, so an unused import left behind would fail the commit's own gate run (Plan row evidence, REQ-005).
- Change nothing else: the exception hierarchy, the module docstring, and every other class stay byte-identical, so the diff is two deletions (Plan row responsibility).
- Leave the baseline row `rag/exceptions.py` (`:202`) in place, because the first docstring line is untouched - the Plan's `AC-4` names that row as not touched (seq 04, AC-4).

## Alternatives considered

- Keep `from enum import StrEnum` for possible future enums: rejected - `ruff` `F401` reports it, and an unused import that gates a later commit is the kind of decoration this Plan exists to remove (Plan row evidence).
- Rewrite the module docstring to drop "and ingestion layer": rejected - three ingestion-facing exception classes remain, so the sentence stays true, and editing it would make the grandfathered baseline row `:202` a coordination problem this Plan does not need (Plan row evidence, AC-4).
- Move the enum by re-export: rejected already at seq 23.

## Implementation

### Target file
`scripts/rag/exceptions.py`

### Procedure

1. Re-locate the enum block by its docstring `"""Reason why a chunk ingestion failed."""` and its six members, and confirm which exception classes the module holds after `piprev004` phase 6 landed (Plan Phase 1).
2. Delete the class block (class line, docstring, and six members) together with the blank lines that separate it from `RagPipelineError` and the following class (Plan Phase 4, REQ-005).
3. Delete `from enum import StrEnum` at `:8` and confirm no remaining line references `StrEnum` (Plan Phase 4, REQ-005).
4. Commit it with seq 23 and seq 25 to seq 35 as commit 3 and run `uv run ruff check .`, `uv run mypy scripts`, and `uv run pytest tests/rag/ingestion -q` (Plan Phase 4 gate list).

### Method

- Two deletions: a nine-line class block and one import line; no other line changes.

### Details

- The module measures 1696 B at HEAD, 1332 B after `piprev004` `REQ-007`, and about 960 B after this deletion, which is above the 900 B line the Issue mentions but is not enforced by any tool - the Plan records that as `UNK-02` (Plan row evidence, `UNK-02`).
- Every remaining class uses annotation syntax the `from __future__ import annotations` line at `:6` supports, and that line stays (Plan row evidence).

## Compatibility considerations

- Six production modules and four test modules import `IngestionFailureReason` from this file at HEAD; all ten are rewired in the same commit (seq 25 to seq 34), so no importer is left dangling (Plan row evidence).
- `ChunkFormatError` and `PipelineValidationError` keep their home, so the rewired importers split rather than move wholesale (seq 25).

## Security considerations

- No behavior change: the enum's values and members are unchanged and now live in `enums.py`, so stored failure reasons keep their values (Plan REQ-005, AC-4).

## Rollback considerations

- Reverting commit 3 restores the enum block and the import together with the append and the rewires (Plan Release unit 3 reason).

## Validation plan

- `rg -n "IngestionFailureReason|StrEnum" scripts/rag/exceptions.py` returns no match, and `rg -n "^class" scripts/rag/exceptions.py` reports only exception classes (AC-4).
- `uv run ruff check scripts/rag/exceptions.py` reports no `F401`, and `git diff -- scripts/rag/exceptions.py` shows only deletions (AC-4).
- `grep -n 'rag/exceptions' tools/check_docstrings_baseline.txt` still reports the `:202` row, and `uv run python tools/check_docstrings.py` reports 254 grandfathered rows with no stale-entry block (AC-4, AC-6).

## Completion criteria

- `scripts/rag/exceptions.py` declares no enum and no longer imports `StrEnum`, its exception hierarchy and docstring are unchanged, and its baseline row still exists (REQ-005; AC-4).

## Out of Scope

- the enum declaration itself (seq 23); the import rewires (seq 25 to seq 34); the exception-class deletions `piprev004` owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the enum block and the surviving exception classes after `piprev004` phase 6 landed | Completed | 2026-12-16 | 2026-12-16 | REQ-005 evidence; Gated: plans/done/20261215-082930_piprev004_drop-unused-rag-vocabulary.md phase 6 - deletes three exception classes from this file executed in piprev013 commits d583ba334 |
| 2 | Delete the `IngestionFailureReason` block | Completed | 2026-12-16 | 2026-12-16 | REQ-005, AC-4 executed in piprev013 commits d583ba334 |
| 3 | Delete the now-unused `from enum import StrEnum` import | Completed | 2026-12-16 | 2026-12-16 | REQ-005, AC-4 executed in piprev013 commits d583ba334 |
| 4 | Run ruff, mypy, the ingestion tests, and the docstring check | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-4, AC-6 executed in piprev013 commits d583ba334 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | —

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-005
- **Source issue**: issues/done/20261214-204013_piprev013_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-140156_piprev013_merge-small-rag-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-030719
- **Related target files**: `scripts/rag/exceptions.py`

## Execution Result (2026-12-16)
- Verification at HEAD 287ba4fb4: the declaration block sits at `:39-47`, not the plan-cited `:51-59`, because piprev004 `REQ-007` deleted three exception classes above it; the module is 1326 B matching the plan's post-piprev004 figure, and `from enum import StrEnum` at `:8` is used by nothing else in the file.
- Executed in Commit 3 (d583ba334): the block deleted verbatim (it reappears byte-identically in `enums.py`), the `StrEnum` import deleted in the same commit (ruff `F401` is enabled), and the module docstring and exception hierarchy untouched; 1326 B to 951 B. The baseline row `rag/exceptions.py` (`:201`) stays valid.
- Gate: `tests/rag/ingestion` plus `tests/mcp_servers/rag_pipeline` plus `test_removed_rag_names.py` 769 passed.
- Batch verification delta recorded here because no procedure row exists for it: two test modules created after this plan by the closed `piprev008` and `piprev009` Plans import `RagConfigImpl` (`tests/rag/test_removed_pipeline_counters.py:17`, `tests/rag/test_removed_rag_config_fields.py:23`), so commit 2 rewired 11 `rag.models_config` sites rather than the plan's nine, and `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41` names `PipelineRunResult.augment_result` and moved with the module in commit 4. REQ-007 covers stranded importers by content, and the commit messages of 39304e50e and dceb572f1 carry the evidence.
