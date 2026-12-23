## Goal
ADR-019 records that the merge of `agent/memory/retrieval_helpers.py` into the retriever is rejected, so the candidate is not refiled (REQ-001, REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`.
- Out of scope: Any code, test, manifest or generated file, and the candidate rule itself.

## Assumptions
- The ADR accepts a short decision entry under Implementation References, where earlier re-verification notes already live (Plan Assumptions).
- Owner decision B (reject) is adopted under the owner's standing instruction recorded in the Plan Design; it is not an individually given refusal.

## Design decisions
- Record the rejection next to the candidate table and point to it from the table row.

## Alternatives considered
N/A: the Plan Design recorded option A (approve) and why it was rejected.

## Implementation
### Target file
`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

### Procedure
Add a dated per-candidate decision entry under `## Implementation References` and mark the `agent/memory/retrieval_helpers.py` row of the approved-candidates table as rejected with a pointer to the entry.

### Method
Edit the document.

### Details
- Entry (English), placed after the existing `agent.memory.retrieval_helpers` re-verification note: dated 2026-12-23; the merge into `agent/memory/retriever.py` is rejected and the module stays.
- Reasons: the module was created on purpose as the sibling holding the retrieval helpers, with inlining into the retriever explicitly set aside, and no new fact argues for reversing it; `build_fts_query` and `rrf_merge` are pure functions with their own direct tests, separate from the retriever classes that hold database state; the retriever is already about 12.8 KB and other open Plans edit it, while the gain is one file of 1941 B.
- Adoption basis: the owner's written standing instruction to proceed with the recommended option; this is not an individually given approval or refusal.
- Table row: keep module, size, importer count, and target; append to its Note cell `rejected 2026-12-23, see the decision entry below`. Keep the fan-in data.

## Compatibility considerations
Documentation only; no source, test, manifest or generated file changes.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`: no error.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`: a dated rejection entry with reasons and the not-individually-given wording exists.
- `AC-2`: only the ADR changes and the gates pass.

## Out of Scope
- Any code, test, manifest or generated file, and the candidate rule itself.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-145504 | 20261223-145504 | Recorded; gates pass |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-145504 | 20261223-145504 | Recorded; gates pass |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261223-003123_memref009_merge-retrieval-helpers-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-025535_memref009_merge-retrieval-helpers-module.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-145430
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`
