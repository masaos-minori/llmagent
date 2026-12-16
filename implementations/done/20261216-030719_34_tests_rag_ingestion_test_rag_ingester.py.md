## Goal

- Re-point `tests/rag/ingestion/test_rag_ingester.py:11` from `rag.exceptions` to `rag.enums`, with no assertion change (REQ-007).

## Scope

**Release unit**: ingestion enum moved to the enum module

## Assumptions

- Verified at HEAD 146f02001: `:11` is `from rag.exceptions import IngestionFailureReason`, the first line of the rag import block that continues with `from rag.ingestion import ingester as ingester_module` at `:12` and the multi-line `from rag.ingestion.ingester import (` block at `:17-22`.
- The file patches `ingester_module` attributes rather than `rag.exceptions`, so no patch string changes in this commit (Plan row evidence, `AC-8`).
- No closed Plan owns a target row on this file, so its state at execution time is HEAD apart from commit 3 (Plan row evidence).

## Design decisions

- Change the module name only, leaving the `ingester_module` alias import and every patch target alone: the test's patching strategy is the reason it is a separate file from seq 33 (Plan row responsibility).
- Land it in commit 3 with the rest of the enum unit (Plan Release unit 3 reason).

## Alternatives considered

- Drop the enum import and compare reason strings: rejected - it changes expectations, which `AC-8` forbids.
- Patch `rag.exceptions.IngestionFailureReason` to keep the import alive: rejected - the module no longer declares the name after seq 24, so such a patch target would fail `tools/check_mock_patch_targets.py`.

## Implementation

### Target file
`tests/rag/ingestion/test_rag_ingester.py`

### Procedure

1. Re-locate the rag import block and the `from rag.ingestion import ingester as ingester_module` line by content (Plan Phase 1).
2. Rewrite `:11` as `from rag.enums import IngestionFailureReason` (Plan Phase 4, REQ-007).
3. Confirm the `ingester_module` alias, the multi-line ingester import, and every patch target are byte-identical (Plan row responsibility).
4. Run `uv run pytest tests/rag/ingestion/test_rag_ingester.py -q` and `uv run ruff check tests/rag/ingestion` (Plan Phase 4 gate list).

### Method

- One import-line module change; no body edits.

### Details

- This file is the module-alias-style counterpart of `tests/rag/ingestion/test_ingester.py` (seq 33): the Plan rewires both so neither keeps a stale `rag.exceptions` import while the other proves the behavior (Plan rows 33 and 34).
- `PreparedChunk` at `:24` still comes from `rag.models_data`, which commit 2 already extended with `RagConfigImpl` (seq 06); nothing here depends on that addition.

## Compatibility considerations

- The file's collected count is unchanged by this Plan (Plan AC-8).

## Security considerations

- No behavior change; the failure vocabulary the test asserts is unchanged.

## Rollback considerations

- Reverting commit 3 restores the import line with the enum's old home (Plan Release unit 3 reason).

## Validation plan

- `rg -n "rag\.exceptions" tests/rag/ingestion/test_rag_ingester.py` returns no match, and the `rag.enums` line returns one match (AC-4).
- `uv run pytest tests/rag/ingestion/test_rag_ingester.py -q` is green with unchanged expectations, and `uv run python tools/check_mock_patch_targets.py` is green (AC-4, AC-8).

## Completion criteria

- The alias-style ingester test imports `IngestionFailureReason` from `rag.enums`, and its alias import and patch targets are unchanged (REQ-007; AC-4).

## Out of Scope

- the alias-style patching the file performs; the production ingester (seq 29); `tests/rag/ingestion/test_ingester.py` (seq 33).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the import block and the alias import | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence executed in piprev013 commits d583ba334 |
| 2 | Re-point the import to `rag.enums` | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-4 executed in piprev013 commits d583ba334 |
| 3 | Run the test module and ruff | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-4, AC-8 executed in piprev013 commits d583ba334 |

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
- **Requirement ID**: REQ-007
- **Source issue**: issues/done/20261214-204013_piprev013_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-140156_piprev013_merge-small-rag-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-030719
- **Related target files**: `tests/rag/ingestion/test_rag_ingester.py`

## Execution Result (2026-12-16)
- Verified at `:11` as cited and executed in Commit 3 (d583ba334) in place; the module's tests pass unchanged.
