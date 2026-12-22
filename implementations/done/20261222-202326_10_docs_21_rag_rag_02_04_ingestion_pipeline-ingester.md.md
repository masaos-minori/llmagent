# Implementation procedure: docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md

## Goal
- Update the reason-vocabulary wording so it lists the full typed reason set including `embedding_partial_failure` and describes the `detail` field carrying exception text (REQ-003, AC-3, Documentation Impact).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence freshness judgment: shared with the sibling documents of this Plan — the vocabulary sentence at `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:153-156` verified unchanged at revision bca66ea45e6a ("Reason values are the `scripts/rag/enums.py` `IngestionFailureReason` values (`parse_failed`, `validation_failed`, `group_validation_failed`, `storage_failed`).").
- Cross-plan overlap judgment: `check_plan_target_overlaps.py` reports this file is also targeted by the ingestrev003 Plan (`plans/20261222-180847_ingestrev003_stale-skip-test-gap.md`, processed after this Plan in the batch); compatibility is verified in ingestrev003's procedure generation against this document's edits — this document changes only the reason-vocabulary sentence and adds one `detail` sentence.

## Design decisions
- In-place vocabulary fix: name the complete `IngestionFailureReason` value set rather than the current partial four — the sentence claims to enumerate the reason values, and after row 1 the vocabulary has seven members.
- One added sentence for `detail`: states that exception text is recorded in a dedicated `detail` field (always present in the `.error.json` sidecar, present in a journal line when the failure carries message text), matching the sibling row 5 implementation.

## Alternatives considered
- Keep the partial list and append the new member: rejected — the four-value list already omits `embedding_failed` and `unexpected_failure` that today's pipeline writes; enumerating the full set once is the docs-consistency-friendly shape.

## Implementation
### Target file
`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`

### Procedure
- At the vocabulary sentence (`:155`), replace the parenthetical value list with the full typed set: `parse_failed`, `validation_failed`, `embedding_failed`, `storage_failed`, `unexpected_failure`, `group_validation_failed`, `embedding_partial_failure`.
- Add one sentence after it: exception messages are not reasons — they are recorded in a dedicated `detail` field (present in every `.error.json` sidecar, and in journal lines when the failure carries message text).
- Keep the surrounding transient-lock wording (`:152-154`) and the following URL-acceptance paragraph intact.

### Method
- Two-sentence scope inside the existing paragraph; no new section, no re-explanation of routing semantics.

### Details
- Do not name internal functions or type aliases in this doc (the config/summary docs stay silent on internal shapes; the docs-consistency gate is wording-tolerant).

## Compatibility considerations
- Validate only after the sibling code documents land in the same implementation pass (the docs-consistency gate compares the enumerated values against `scripts/rag/enums.py`).

## Security considerations
- N/A: documentation wording only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (fast mode selects the docs-consistency checker for the changed `docs/` file).

## Completion criteria
- The doc names all seven typed reason values including `embedding_partial_failure` and describes the `detail` field (AC-3 documentation half); the docs-consistency gate reports Pass.

## Out of Scope
- Routing-flow prose beyond the vocabulary sentence; other sections of `rag_02_04` (the ingestrev003 procedure records its own section edits).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the reason vocabulary and add the detail sentence | Completed | 20261223-074900 | 20261223-074900 | Vocabulary sentence now names all seven IngestionFailureReason values; added the detail-field sentence after it; surrounding wording intact |
| 2 | Run the documentation checkers via `uv run python tools/run_validation_gates.py` | Completed | 20261223-074900 | 20261223-074900 | run_validation_gates fast mode Pass (docs-consistency included) after all sibling code documents landed |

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
- **Requirement ID**: `REQ-003` (typed vocabulary documented)
- **Source issue**: `issues/done/20261221-043851_ingestrev002_free-text-failure-reasons.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-175438_ingestrev002_free-text-failure-reasons.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-202326
- **Related target files**: `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`
