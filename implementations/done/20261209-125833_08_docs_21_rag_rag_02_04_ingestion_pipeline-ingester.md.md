## Goal
Document the structured routing result, the journal, and the retry and conflict rules in the ingestion
pipeline reference.

## Scope
**Release unit**: routing recovery with its documentation

- Documentation row for REQ-003 (routing result, journal, recovery) and REQ-006, AC-3, AC-4.

## Assumptions
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:105-118` describes routing as logging-only
  behavior for move failures and sidecar writing; the claim at `:116` is the one replaced.
- `:111` names `IngestUrlResult.validation_failure()` and stays unchanged; the Plan's consumer-scan citation
  `:106` for that claim is corrected to `:111` in this cycle (`:106` is the `### 4.6 Error Handling` heading).
- The file-lifecycle wording for `registered/` and `failed/` in
  `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md:35` is read for consistency and is not modified
  (reference row).

## Design decisions
- State the observable contract (status values, conflict rule) and point to
  `scripts/rag/ingestion/file_routing.py` as the canonical source for the journal field list, per the docs
  content policy in `skills/DESIGN.md`.

## Alternatives considered
N/A: documentation-only change.

## Implementation
### Target file
`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`
### Procedure
- Replace the "file-move failure logging" claim at `:116` with the structured result: one result per
  attempted file, `shutil.move` as the mechanism, and the post-commit pending state
  `db_committed_routing_pending` (new) recorded when a move fails after a successful commit.
- Add the journal: append-only `journal.jsonl` (new) under `rag-src/`, one entry per move attempt, read by
  the recovery procedure; field names are the ones `scripts/rag/ingestion/file_routing.py` writes.
- Add the recovery rule: an attempt recorded as `moved` is not re-attempted, so a retried run finishes
  routing without duplicate DB rows.
- Add the conflict rule: an existing destination name is kept, the attempt is recorded as
  `skipped_conflict` (new), and the incoming file stays where it is.
### Method
- Keep the `### 4.6 Error Handling` section structure at `:106`; the sidecar and grouping-rejection
  sentences stay, only the move-failure sentence is replaced and the recovery sentences are added.
### Details
- The exit-status wording belongs to row 7's document; this document cross-references it instead of
  restating the exit-code conditions.

## Compatibility considerations
N/A: the documentation row and the pins describe the same contract, so the claim change lands in the same
release unit as `scripts/rag/ingestion/file_routing.py` (Plan Release units).

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`
- `uv run python tools/check_docs_structure.py docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`
- `uv run python tools/check_docs_content_policy.py`
- `uv run python tools/check_docs_consistency.py --domain rag`

## Completion criteria
- The routing section no longer claims logging-only behavior, and the journal, retry, and conflict rules
  documented here match `scripts/rag/ingestion/file_routing.py` and the tests that pin them (AC-3, AC-4).

## Out of Scope
- The ingestion exit-status paragraph in `docs/21_rag/rag_05_02-execution-guide.md` (row 7).
- The `docs/00_index.md` task row (row 9).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the logging-only claim and add the journal, retry, and conflict rules | Completed | 20261209-144014 | 20261209-144014 | plan step 4; the logging-only claim replaced by the structured result, the journal and the retry and conflict rules added, exit status cross-referenced to row 7 |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` (docs quality, structure, content policy, rag consistency) | Completed | 20261209-144014 | 20261209-144014 | plan step 4; docs quality, structure, content policy, and rag consistency all pass |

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
- **Requirement ID**: REQ-003 (routing recovery procedure documented), REQ-006 (task-mapped ingestion documents)
- **Source issue**: `issues/20261125-093152_ragrem007_rag-ingest-exit-routing.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-021943_ragrem007_rag-ingest-exit-routing.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-125833
- **Related target files**: `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`
