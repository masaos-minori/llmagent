## Goal

- Re-point `tests/rag/ingestion/test_ingester.py:25` from `rag.exceptions` to `rag.enums`, with no assertion change, so the ingester test asserts against the enum's new home (REQ-007).

## Scope

**Release unit**: ingestion enum moved to the enum module

## Assumptions

- Verified at HEAD 146f02001: `:25` is `from rag.exceptions import IngestionFailureReason`, the first line of a rag import block that continues with `rag.ingestion.chunk_preparation` (`:26`), `rag.ingestion.document_manager` (`:27`), `rag.ingestion.document_persistence` (`:28`), `rag.ingestion.file_routing` (`:29`), `rag.ingestion.ingester` (`:30`), `rag.ingestion.transaction_commit` (`:31`), and `rag.models_data` (`:32`).
- `rag.enums` sorts before every `rag.ingestion` line in the block, so the re-pointed line keeps its first position (Plan row evidence, `pyproject.toml:110`).
- The Frozen `piprev006` Plan names this file's `extra={...}` call sites in its reference table without owning a row on it, so the reason-payload assertions to compare against are that Plan's state (Plan row evidence).

## Design decisions

- Change the module only: the test asserts which reason a rejected group carries, which is a behavior the Plan must not touch (`AC-8`) (Plan row responsibility).
- Land it in commit 3 with the production ingester's split (seq 29) so the commit's test run is the proof the enum has exactly one home (Plan Release unit 3 reason).

## Alternatives considered

- Import the enum through `rag.ingestion.ingester`'s namespace: rejected - that would depend on the production module re-exporting it, which seq 29 deliberately does not do.
- Skip the rewire and let commit 3's ingestion-suite run fail: rejected - the Plan's `AC-4` asserts no `from rag.exceptions import ... IngestionFailureReason` match anywhere in `scripts tests`.

## Implementation

### Target file
`tests/rag/ingestion/test_ingester.py`

### Procedure

1. Re-locate the rag import block by content (Plan Phase 1) and record the file's collected count.
2. Rewrite `:25` as `from rag.enums import IngestionFailureReason` (Plan Phase 4, REQ-007).
3. Confirm the reason assertions, fixtures, and patch targets are byte-identical (Plan row responsibility).
4. Run `uv run pytest tests/rag/ingestion/test_ingester.py -q` and `uv run ruff check tests/rag/ingestion` (Plan Phase 4 gate list).

### Method

- One import-line module change; no body edits.

### Details

- This file is the largest consumer of the enum among the four test rewires: it asserts routing, transaction, and failure-reason outcomes across the whole ingestion pipeline (Plan row evidence).
- `VerificationState`, `RagIngester`, `FileRouter`, `RoutingResult`, and `RoutingStatus` keep their homes, so no other import line in the block changes (seq 28, seq 29).

## Compatibility considerations

- The collected count of `tests/rag/ingestion` (514 at HEAD 146f02001) must be unchanged after commit 3 apart from deltas the earlier Plans already landed (Plan Phase 1 baselines, AC-8).

## Security considerations

- The failure-reason assertions are the test-side guarantee of the recorded ingestion audit trail; they are unchanged (Plan REQ-007, AC-4).

## Rollback considerations

- Reverting commit 3 restores the import line with the enum's old home (Plan Release unit 3 reason).

## Validation plan

- `rg -n "rag\.exceptions" tests/rag/ingestion/test_ingester.py` returns no match, and `rg -n "^from rag\.enums import IngestionFailureReason" tests/rag/ingestion/test_ingester.py` returns one match (AC-4).
- `uv run pytest tests/rag/ingestion/test_ingester.py -q` is green with unchanged expectations, and `uv run python tools/check_mock_patch_targets.py` reports the same target set as the Phase 1 baseline (AC-4, AC-8).

## Completion criteria

- The ingester test imports `IngestionFailureReason` from `rag.enums` and its assertions and patch targets are unchanged (REQ-007; AC-4).

## Out of Scope

- the ingestion assertions and fixtures; the production ingester (seq 29); `tests/rag/ingestion/test_rag_ingester.py` (seq 34).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the import block and record the collected count | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence executed in piprev013 commits d583ba334 |
| 2 | Re-point the import to `rag.enums` | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-4 executed in piprev013 commits d583ba334 |
| 3 | Run the ingester tests, ruff, and the patch-target check | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-4, AC-8 executed in piprev013 commits d583ba334 |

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
- **Related target files**: `tests/rag/ingestion/test_ingester.py`

## Execution Result (2026-12-16)
- Verified at `:25` as cited and executed in Commit 3 (d583ba334) in place; the module's tests pass unchanged.
