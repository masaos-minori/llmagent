## Goal

Update the single builder call in `tests/rag/ingestion/test_ingester.py` from write_error_metadata to `build_error_metadata` (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verification 20261218 at HEAD `0ae160159`: superseded — the file is not unchanged since the evidence revision `632771286`; the ingestrev007 batch `20261218-114349` (seq 05: two result-log tests) and the ingestrev008 batch `2d6b55bc6` (seq 05: two pinning tests) added tests to this file, moving the recorded call site from `:1671` to `:1798`; the only reference is now metadata = ingester._file_router.write_error_metadata(path, "parse_failed") at `test_ingester.py:1798` (confirmed by rg at HEAD); the assertion after it checks sidecar metadata content and is unchanged.
- The rename itself is owned by seq 01 (`scripts/rag/ingestion/file_routing.py`); this row is the same-change call-site update the plan requires (REQ-002: "update `route()` and the two test call sites in the same change").
- Cross-batch on this file: the ingestrev005 batch `20261218-111732` (whitespace test), the ingestrev007 batch `20261218-114349` (seq 05, two result-log tests) and the ingestrev008 batch `20261218-120233` (seq 05, two pinning tests) each edit different tests in this file (plan Assumptions): compatible in any landing order.

## Design decisions
- One-line rename of the method reference; the accessed attribute path `ingester._file_router` and the arguments are unchanged (the builder stays public per plan UNK-03).

## Alternatives considered
- Keeping the old call working via an alias: rejected by the plan (Out-of-Scope: "a compatibility alias for the old method name (none is kept)") — the read-back `rg -n "write_error_metadata" scripts tests docs/21_rag` must report nothing (AC-2).

## Implementation
### Target file
`tests/rag/ingestion/test_ingester.py`

### Procedure
- Replace write_error_metadata with `build_error_metadata` in the call at `:1798` (re-anchor by statement text); touch nothing else in the file.

### Method
- Plan Phase 3, in the same commit as seq 01's rename and seq 02's `_metadata` switch; run `uv run pytest tests/rag/ingestion/test_ingester.py -q` after.

### Details
- The test asserts metadata keys returned by the builder; the rename changes no behavior, so the assertions stay identical.

## Compatibility considerations
- Part of the batch-wide rename: after seq 01/02/03 no write_error_metadata reference remains anywhere (AC-2 readback).

## Security considerations
N/A: single-reference rename in a test.

## Rollback considerations
N/A: revert the commit (revert together with seq 01 — the name must move atomically).

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_ingester.py` | existing sidecar-metadata test | `uv run pytest tests/rag/ingestion/test_ingester.py -q` | Green with the renamed call (AC-2) |
| Readback | rename complete | `rg -n "write_error_metadata" scripts tests docs/21_rag` | No hits (AC-2) |
| Gates | Static | `uv run ruff check` | Green |

## Completion criteria
- The call site uses `build_error_metadata`, the test's assertions are unchanged and green, and no old-name reference remains in the repository (AC-2).

## Out of Scope
- The production rename and extraction (seq 01); `test_file_routing.py`'s changes (seq 02); every other test in this file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Call site renamed at test_ingester.py:1798; assertions unchanged; directory green |
| 2 | N/A: test owner is seq 02 | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Call site renamed at test_ingester.py:1798; assertions unchanged; directory green |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation owned by seq 04/05 |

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
- **Requirement ID**: `REQ-002` (call-site update for the honest builder name)
- **Source issue**: issues/20261214-215053_ingestrev009_error-metadata-write-observability.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180831_ingestrev009_error-metadata-write-observability.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-121230
- **Related target files**: `tests/rag/ingestion/test_ingester.py`
