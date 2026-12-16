## Goal

- Split `scripts/rag/ingestion/ingester.py:28` so `IngestionFailureReason` comes from `rag.enums` and `ChunkFormatError` stays on the `rag.exceptions` line, leaving the failure-reason payload call sites unchanged (REQ-007).

## Scope

**Release unit**: ingestion enum moved to the enum module

## Assumptions

- Verified at HEAD 146f02001: `:28` is `from rag.exceptions import ChunkFormatError, IngestionFailureReason`, the first line of a rag import block that continues with `rag.ingestion.chunk_grouping`, `rag.ingestion.chunk_preparation`, `rag.ingestion.document_manager`, and further ingestion modules.
- the shared-batch landing rule in the Plan's Assumptions applies to this file even though no closed Plan owns a target row on it: `piprev006` names its `extra={...}` call sites in its reference table (`:39`, `:107`) without editing it, and `piprev007` and `piprev009` also name it, so its state must be re-read at execution time rather than assumed from HEAD
- The `extra={...}` payloads that embed the reason values - the two sites `piprev006` names in its reference table (`:39` and `:107`) - are string-and-enum data the Plan forbids changing, and their line numbers move as `piprev006` and `piprev009` land before this Plan (Plan row evidence).

## Design decisions

- Split with the same shape as seq 27 and seq 28, and record the payload sites as read-only evidence rather than targets: the enum's import line is the only thing the move touches (Plan row responsibility).
- Land it in commit 3, whose blast radius the Plan describes as exactly the enum's ten importers plus one documentation sentence (Plan Release unit 3 reason).

## Alternatives considered

- Rewire the payload sites to plain strings so the enum stops being used at all: rejected - `AC-8` forbids changing enum members or values, and the recorded failure vocabulary would change type (Plan AC-8).
- Leave the import for commit 4: rejected - commit 3 deletes the name from `rag.exceptions`.

## Implementation

### Target file
`scripts/rag/ingestion/ingester.py`

### Procedure

1. Re-locate the rag import block and the reason-payload sites by content, after `piprev006` and `piprev009` landed (Plan Phase 1).
2. Insert `from rag.enums import IngestionFailureReason` above `:28` and rewrite `:28` as `from rag.exceptions import ChunkFormatError` (Plan Phase 4, REQ-007).
3. Confirm the reason values recorded in the failure rows are byte-identical (Plan row evidence, `AC-8`).
4. Run `uv run pytest tests/rag/ingestion/test_ingester.py tests/rag/ingestion/test_rag_ingester.py -q`, `uv run ruff check scripts/rag/ingestion`, and `uv run mypy scripts` (Plan Phase 4 gate list).

### Method

- One line added and one two-name line reduced to one name; no body edits.

### Details

- The ingester is the module whose failure reasons reach the database, which is why the Plan's `AC-8` patch-string and stored-vocabulary checks cover this commit (Plan AC-8).
- `VerificationState` and `RagIngester` are the names the two ingestion test modules import from here; neither changes (seq 33, seq 34).

## Compatibility considerations

- No closed Plan owns a target row on this file, but three of them name it in their reference tables, so its state at execution time is the post-`piprev009` state with shifted line numbers (Plan row evidence).

## Security considerations

- The stored failure-reason vocabulary - the audit trail for rejected chunks - is unchanged in member name and value (Plan REQ-007, AC-4).

## Rollback considerations

- Reverting commit 3 restores the two-name import line together with the enum's old home (Plan Release unit 3 reason).

## Validation plan

- `rg -n "^from rag\.enums import IngestionFailureReason" scripts/rag/ingestion/ingester.py` returns one match, and the `rag.exceptions` line lists only `ChunkFormatError` (AC-4).
- `uv run pytest tests/rag/ingestion/test_ingester.py tests/rag/ingestion/test_rag_ingester.py -q` is green with unchanged expectations (seq 33, seq 34, AC-4).
- `rg -n 'patch\("rag\.' tests` returns the same set before and after the batch, and `uv run python tools/check_mock_patch_targets.py` is green (Plan AC-8).

## Completion criteria

- The ingester imports the enum from `rag.enums`, its recorded failure reasons are unchanged, and the ingestion tests pass (REQ-007; AC-4).

## Out of Scope

- the ingestion transaction and commit logic; the failure-payload sites `piprev006` documents; the enum declaration and deletion (seq 23, seq 24).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the import block and the reason-payload sites after `piprev006` and `piprev009` landed | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence executed in piprev013 commits d583ba334 |
| 2 | Split the import so the enum comes from `rag.enums` | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-4 executed in piprev013 commits d583ba334 |
| 3 | Run the ingester tests, ruff, and mypy | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-4, AC-8 executed in piprev013 commits d583ba334 |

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
- **Related target files**: `scripts/rag/ingestion/ingester.py`

## Execution Result (2026-12-16)
- Verified at `:28` as cited and executed in Commit 3 (d583ba334) with the same pair split; `tests/rag/ingestion/test_ingester.py` and `tests/rag/ingestion/test_rag_ingester.py` pass unchanged.
