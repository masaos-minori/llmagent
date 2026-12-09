## Goal
Document the ingestion run-level exit status next to the existing chunk-stage exit-status paragraph.

## Scope
**Release unit**: routing recovery with its documentation

- Documentation row for REQ-002 (exit codes) and REQ-006 (task-mapped ingestion documents), AC-2, AC-4.

## Assumptions
- `docs/21_rag/rag_05_02-execution-guide.md:46` pins the current behavior: the ingester "does not
  auto-abort, so inspect the exit code and the logged `ERROR`", with no ingestion exit-status section.
- The 0/1 convention already stated for the chunk stage
  (`docs/21_rag/rag_05_04-error-handling-reference.md:44-51`) is reused by the ingestion section; that
  file is not modified (Plan Documentation Impact).
- The task-row mapping for this document is added by row 9 (`docs/00_index.md`), not here.

## Design decisions
- State the exit-status rule as conditions in the ingestion step, and cross-reference the error-handling
  reference rather than restating the vocabulary (docs content policy).

## Alternatives considered
N/A: documentation-only change.

## Implementation
### Target file
`docs/21_rag/rag_05_02-execution-guide.md`
### Procedure
- At `:46`, keep the stage-independence statement and add the ingestion exit status: `0` only when every
  group succeeded, the verification state is verified, and no move failed; `1` otherwise, including a
  rejected group, unavailable or failed verification, a confirmed inconsistency, or a routing failure.
- Add the routing-recovery pointer: a move failure appears in the run result and in `journal.jsonl` (new),
  and a retried run completes the routing without duplicate DB rows.
### Method
- Keep the paragraph form used by the surrounding step; no code fence and no schema restatement.
### Details
- The confirmed-inconsistency case shares `1`, so the section says the distinction stays observable in the
  run summary and the log (Plan Risks mitigation).

## Compatibility considerations
N/A: the claim at `:46` is replaced in the same release unit as the code change; `docs/00_index.md` gains
its task row through row 9.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`
- `uv run python tools/check_docs_structure.py docs/21_rag/rag_05_02-execution-guide.md`
- `uv run python tools/check_docs_content_policy.py`
- `uv run python tools/check_docs_consistency.py --domain rag`

## Completion criteria
- The ingestion exit-status conditions documented in this file match `main()`'s rule and the pinned chunk-stage
  convention is not contradicted (AC-2, AC-4).

## Out of Scope
- The chunk-stage exit-status paragraph itself (`docs/21_rag/rag_05_04-error-handling-reference.md:44-51`).
- The `docs/00_index.md` task row (row 9).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the ingestion exit-status and routing-recovery claims at `:46` | Completed | 20261209-144014 | 20261209-144014 | plan step 4; stage-independence sentence kept, the ingestion exit-status conditions and the routing-recovery pointer added |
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
- **Requirement ID**: REQ-002 (document the ingestion exit codes), REQ-006 (task-mapped ingestion documents)
- **Source issue**: `issues/20261125-093152_ragrem007_rag-ingest-exit-routing.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-021943_ragrem007_rag-ingest-exit-routing.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-125833
- **Related target files**: `docs/21_rag/rag_05_02-execution-guide.md`
