## Goal
Name the response-shape normalizer in the embedding vector contract paragraph (`REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit
- Only the paragraph at line 89 changes (one sentence added).

## Assumptions
- Evidence verified in Step 3a at revision `1277849ec` (`check_evidence_freshness.py`: 0 changed; `check_plan_citations.py --drift`: no drift).
- Overlap with the Plan of id `dbrev006` on `docs/40_shared/shared_01_overview.md` is compatible (recorded in the Plan's Assumptions); this document is unaffected.
- The Plan of id `dbrev006` adds a sentence about `shared/episodic_values.py` in the same region; re-read the paragraph and the lines around it immediately before editing and keep both statements.

## Design decisions
- Add one clause to the existing sentence: the contract also unwraps the embed response (the object shape and the one-object list shape) into the flat vector, returning none for any other shape.
- Keep it at the same level of detail as the rest of the paragraph; no numeric values.

## Alternatives considered
N/A: documentation sentence only

## Implementation
### Target file
`docs/40_shared/shared_01_overview.md`

### Procedure
1. In the paragraph beginning `The embedding vector contract is shared/vector_validation.py`, add the response-wrapper clause before the sentence `It returns a structured violation ...`.
2. Do not touch other paragraphs.

### Method
- Edit in place.

### Details
- Keep `imports only the standard library` true: the normalizer adds no import.

## Compatibility considerations
N/A: documentation only

## Security considerations
N/A: documentation only

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain shared`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The paragraph names the normalizer and the shapes it accepts (AC-8); the checkers pass.

## Out of Scope
- Any code; the episodic vocabulary sentence of the other Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the documentation sentence described in Implementation > Procedure | Completed | 20261221-173728 | 20261221-173728 | Files: docs/40_shared/shared_01_overview.md. Stale check clean (Step 2). |
| 2 | Run the documentation checkers named in Validation plan | Completed | 20261221-173728 | 20261221-173728 | N/A: documentation row |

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
- **Requirement ID**: `REQ-007` (documentation names the shape normalizer)
- **Source issue**: issues/20261221-163752_embedresp001_embed-response-shape-mismatch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-170445_embedresp001_embed-response-shape-mismatch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-171701
- **Related target files**: `docs/40_shared/shared_01_overview.md`
