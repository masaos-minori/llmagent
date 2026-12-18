## Goal

State in `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` when the journal is read (once per run), what a damaged line means (one warning per load, skipped), and the retention rule (REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verification 20261218 at HEAD `ffeb61e10` plus the landed 121230 batch: superseded — the ingestrev009 batch `20261218-121230` (its seq 04) has landed and extended the journal paragraph with the optional sidecar-failure sentences before this procedure; the earlier ingestrev001 (`c16f60dca`), ingestrev004 (`e7bbc494e`) and ingestrev005 (`a1eb72837`) edits also shifted the anchors. Re-measured: the journal paragraph is `:127-132` ("Each move attempt appends one line to the append-only `journal.jsonl` under `rag-src/` ... An attempt already recorded as `moved` is not re-attempted ..."), states append-only, non-fatal write failure, the sidecar-write-failure field and the no-re-attempt guarantee, and carries nothing about reading, damage or retention (plan Target Files row, re-confirmed).
- Cross-batch: the ingestrev001 batch `20261218-101924`, the ingestrev005 batch `20261218-111732` and the ingestrev009 batch `20261218-121230` (its seq 04, which extends the same paragraph with the optional sidecar-failure sentences) all landed before this procedure and edit different sentences of this page (plan Assumptions); the journal paragraph is now `:127-132` (re-anchored above).
- The plan's Issue-citation correction stands: the retried-run guarantee lives in this paragraph, not in `docs/21_rag/rag_05_02-execution-guide.md` (plan Step 2 corrections); that guide is not edited.

## Design decisions
- Extend the journal paragraph with three statements (REQ-007): the journal is read once per run (the run's first routing decision loads the recorded moves, and moves recorded during the run are honored without a re-read); a line that cannot be parsed is reported with one warning for that load and skipped, and routing proceeds on the lines that parsed; the journal is never deleted by the pipeline code and has no automated retention, and an operator may truncate or archive it only when `chunk/` holds no file an earlier run reported as moved (normally after a run that left `chunk/` empty) — edits belong between runs.
- Intent-level wording: no line numbers, no method names, no retention number (plan Documentation Impact; docs content policy).
- The existing append-only, non-fatal-write and no-re-attempt sentences stay as written; the additions extend them rather than restating them (plan Predictable fallout: keep one paragraph per concern).

## Alternatives considered
- A separate "journal retention" section: rejected — the plan's Documentation Impact puts all three statements in the existing journal paragraph, and `rag_02_01` already owns the lifecycle-table view (seq 04).

## Implementation
### Target file
`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`

### Procedure
- Extend the journal paragraph per Design decisions; leave the routing-result paragraph, the destination-conflict rule and the exit-status prose untouched.

### Method
- Plan Phase 3, after seq 01/02 land (the page describes shipped behavior); run the docs gates.

### Details
- The operator-edit rule ("between runs") is the documented counterpart of the cache: an edit made during a run is not seen until the next run (plan Operational dependency inspection).

## Compatibility considerations
- Matches seq 04's `rag_02_01` row: same retention rule, table view versus prose view (AC-5).
- `docs/21_rag/rag_01_system_overview.md` and `docs/21_rag/rag_05_02-execution-guide.md` are not edited.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | docs gates + stale-reference scan | `uv run python tools/run_validation_gates.py`; `uv run python tools/detect_stale_references.py docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Pass (AC-5) |
| Cross-check | doc vs tested behavior | `uv run pytest tests/rag/ingestion/test_file_routing.py -q` | Test assertions and doc sentences state the same read/damage outcomes (seq 03) |

## Completion criteria
- The journal paragraph states the once-per-run read, the once-per-load damage warning with routing continuing, and the no-automated-retention rule with the safe truncation condition (REQ-007, AC-5).

## Out of Scope
- The File Lifecycle table row (seq 04); the routing-result and conflict paragraphs; `rag_01_system_overview.md` and `rag_05_02` (unchanged); any retention number.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | N/A: doc-only row | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |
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
- **Requirement ID**: `REQ-007` (journal read, damage and retention statements)
- **Source issue**: issues/20261214-215054_ingestrev010_moved-source-journal-growth.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-181003_ingestrev010_moved-source-journal-growth.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-122025
- **Related target files**: `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`
