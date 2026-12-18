## Goal

Give `journal.jsonl` a documented place in the File Lifecycle table of `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` with its deletion policy and manual truncation condition, and name it in the Retention note (REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verification 20261218 at HEAD `ffeb61e10`: superseded on history only — the ingestrev001 (`c16f60dca`), ingestrev004 (`e7bbc494e`) and ingestrev005 (`a1eb72837`) batches edited other paragraphs of this page since the evidence revision `632771286`; the anchors still hold (measured 20261218): the File Lifecycle table at `:32-36` lists three paths — the crawl artifact, the chunk artifacts (with the generation lifecycle), and `registered/` — and carries no journal row; the Retention note at `:40` names only `rag-src/registered/` and points to `rag_01_system_overview.md` (plan Target Files row, re-confirmed).
- The truncation condition the row states comes from the plan's verified fact: a journal entry only affects a decision while its source path exists in `chunk/`, so truncating when `chunk/` holds nothing an earlier run reported moved loses no decision (plan Assumptions).
- `docs/21_rag/rag_01_system_overview.md` is read back and left unchanged: its only change since the evidence revision is `7f007387a`, the unrelated crawl-artifact-name wording fix (confirmed 20261218 via `git log`), and its "Retention of `registered/`" section (at `:71`; the decision-ownership statement the plan cites) still states that cleanup needs a separate design decision (plan Reference Files row).

## Design decisions
- Add one table row keyed `{rag_src_dir}/journal.jsonl` matching the table's existing column style (Path / Created By / Content / Deletion Policy): Created By — `file_routing.py` through `ingester.py` runs; Content — one line per routing move attempt; Deletion Policy — never deleted by the pipeline code, no automated retention, and manual truncation or archiving is safe only when `chunk/` holds no file an earlier run reported as moved, normally after a run that left `chunk/` empty (REQ-007).
- Extend the Retention note to name `journal.jsonl` beside `registered/` with the same no-automated-retention statement (REQ-007).
- Intent-level wording: no read/damage mechanics on this page (that is the `rag_02_04` row, seq 05), no numeric retention default (SHARED-006; REQ-004).

## Alternatives considered
- Stating a concrete retention number or an automated cleanup plan: rejected by the plan (Out-of-Scope; needs owner approval).
- Editing `rag_01_system_overview.md`'s retention section to cover the journal: rejected — the decision covers the journal only, not `rag-src/` as a whole (plan Documentation Impact).

## Implementation
### Target file
`docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`

### Procedure
- Add the `journal.jsonl` row to the File Lifecycle table after the `registered/` row and extend the Retention note; leave the crawl and chunk rows and the surrounding generation-lifecycle prose untouched.

### Method
- Plan Phase 3, after the code phases describe their final state; run the docs gates.

### Details
- Read back `docs/21_rag/rag_01_system_overview.md` and record that its "Retention of `registered/`" statement stays the place a future `rag-src/` retention decision would be written (plan REQ-007 third clause).

## Compatibility considerations
- The row's Deletion Policy matches seq 05's retention sentence on the other page: same rule, two audiences (plan Documentation Impact).
- No config key is added (`config/ingester.toml` stays journal-key-free, plan Reference Files row).

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` | docs gates + stale-reference scan | `uv run python tools/run_validation_gates.py`; `uv run python tools/detect_stale_references.py docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` | Pass (AC-5) |
| Read-back | no edit elsewhere | `git diff --name-only` after the phase | `rag_01_system_overview.md` unmodified |

## Completion criteria
- The File Lifecycle table carries a `journal.jsonl` row with the never-deleted-by-the-pipeline policy and the safe-truncation condition, the Retention note names the journal, and `rag_01_system_overview.md` is confirmed unchanged (REQ-007, AC-5).

## Out of Scope
- The read/damage statements (seq 05); the routing implementation (seq 01/02); any retention automation or number; `rag_01_system_overview.md`.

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
- **Requirement ID**: `REQ-007` (File Lifecycle row and Retention note for the journal)
- **Source issue**: issues/20261214-215054_ingestrev010_moved-source-journal-growth.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-181003_ingestrev010_moved-source-journal-growth.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-122025
- **Related target files**: `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`
