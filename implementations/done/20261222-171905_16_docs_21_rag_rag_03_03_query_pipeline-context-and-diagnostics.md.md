## Goal
State that `get_diagnostics()` describes the latest completed run of a shared instance and is not request-scoped (REQ-005, REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the `get_diagnostics()` paragraphs of section 4.3. Not in scope: the key list (the method is authoritative).

## Assumptions
- The documented behavior is that of the code procedures of this Plan; this edit follows them so the text matches the code.
- Overlap judgment (Plan Step 8b): no other Frozen Plan targets this file; the MQE-context and vec0 Plans edited other sections of the neighboring RAG documents.

## Design decisions
- State intent and boundaries (per-request result, snapshot semantics, stateless refiner), not code listings (`skills/DESIGN.md` Avoid implementation-reference duplication).

## Alternatives considered
N/A: a single-section documentation edit.

## Implementation
### Target file
`docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`

### Procedure
1. After the first paragraph of section 4.3, add: the values come from the `last_*` snapshot of the latest completed `run()` or `augment_run()` of the shared pipeline instance and are not request-scoped; concurrent requests on one instance each get their own `AugmentRunResult`, so request-specific state must be read from it.
2. Keep the note that `fetch_result` is populated by `run()` and the safe-before-run sentence.

### Method
Do not change the described key set.

### Details
Use the same wording as the DTO document for the snapshot semantics.

## Compatibility considerations
N/A: documentation only.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain rag` exits 0.
- `uv run python tools/run_validation_gates.py` reports no Fail.

## Completion criteria
- The statements named in Procedure match the code and the checker reports no finding.

## Out of Scope
- Any other statement of `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the statements named in Procedure | Completed | 20261222-174300 | 20261222-174300 | ragrev002 implemented; batch validation passed |
| 2 | Run `uv run python tools/check_docs_consistency.py --domain rag` and the validation gates | Completed | 20261222-174300 | 20261222-174300 | ragrev002 implemented; batch validation passed |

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
- **Requirement ID**: `REQ-005`, `REQ-007` (documents match the code)
- **Source issue**: `issues/20261221-041236_ragrev002_pipeline-last-state-shared.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-153302_ragrev002_pipeline-last-state-shared.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-171905
- **Related target files**: `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`
