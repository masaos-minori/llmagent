## Goal

State in `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` who writes the sidecar, what a write failure means (reported, non-fatal, exit status unchanged), and the optional journal field (REQ-008).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verification 20261218 at HEAD `0ae160159`: superseded — the ingestrev001 (`c16f60dca`), ingestrev004 (`e7bbc494e`) and ingestrev005 (`a1eb72837`) batches edited other paragraphs of this page before this procedure, shifting the anchors; the routing-result area (the "`FileRouter.route()` returns one result per attempted file ..." sentence, `:119-123` area) names no sidecar-outcome field today; the journal paragraph ("Each move attempt appends one line to the append-only `journal.jsonl` under `rag-src/`; ...", from `:125`) names no optional field; the exit-status paragraph (`:131` area) already states a conflict does not change the process exit status and stays untouched.
- The sidecar description at `:112-115` ("with a `.error.json` file ... written for every file the group routes") stays: the Plan keeps writing an attempt for every failed file; only the failure of that write becomes observable (plan Documentation Impact).
- Cross-batch: the ingestrev001 batch `20261218-101924`, the ingestrev004 batch `20261218-110544` (its `rag_02_04` row) and the ingestrev005 batch `20261218-111732` (its `rag_02_04` row) edit other paragraphs of this page (plan Assumptions): compatible in any landing order; re-anchor by paragraph text.

## Design decisions
- Extend the routing-result sentence: each per-file result also carries the sidecar-write outcome — when the `.error.json` write fails, the failure text is on the result, the file still moves, routing continues, and the exit status is unchanged (REQ-008; matches seq 01's `sidecar_error` field and plan UNK-01's non-fatal choice).
- Extend the journal sentence: the journal line gains an optional field naming the sidecar-write failure, present only when the write failed (REQ-008).
- Intent-level wording: field meanings and outcomes, not field-by-field signatures or line numbers (docs content policy).

## Alternatives considered
- A new paragraph for sidecar failures: rejected — the plan's Documentation Impact puts both statements into the existing routing-result and journal paragraphs, keeping the page's paragraph-per-concern structure.

## Implementation
### Target file
`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`

### Procedure
- Extend the two paragraphs per Design decisions; leave the statuses list, the conflict rule and the exit-status paragraph untouched (the vocabulary and exit behavior do not change).

### Method
- Plan Phase 4, after seq 01 lands (the page describes the shipped behavior); run the docs gates.

### Details
- Do not name the private method (`_write_error_sidecar`) — the page already attributes the write to the module and the router (plan Documentation Impact: "the sidecar is written by the router for a failed file").

## Compatibility considerations
- The four status names stay exactly as listed (AC-5 consistency: this doc row adds no status).
- `docs/21_rag/rag_05_02-execution-guide.md` is not edited (plan Documentation Impact: exit behavior unchanged).

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | docs gates + stale-reference scan | `uv run python tools/run_validation_gates.py`; `uv run python tools/detect_stale_references.py docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Pass (AC-6) |
| Cross-check | doc vs tested behavior | `uv run pytest tests/rag/ingestion/test_file_routing.py -q` | Test assertions and doc sentences state the same outcome |

## Completion criteria
- The page states that a failed sidecar write is reported on the per-file routing result and in an optional journal field, is non-fatal, and leaves the statuses and exit status unchanged (REQ-008, AC-6).

## Out of Scope
- The sidecar key rules (`:112-115`, unchanged); the conflict rule and retry-idempotency paragraphs; the exit-status paragraph; the failure-table row (seq 05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Routing-result and journal paragraphs extended 20261218; docs gates and detect_stale_references green |
| 2 | N/A: doc-only row | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Routing-result and journal paragraphs extended 20261218; docs gates and detect_stale_references green |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This document is the documentation update |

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
- **Requirement ID**: `REQ-008` (routing-result and journal documentation)
- **Source issue**: issues/20261214-215053_ingestrev009_error-metadata-write-observability.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180831_ingestrev009_error-metadata-write-observability.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-121230
- **Related target files**: `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`
