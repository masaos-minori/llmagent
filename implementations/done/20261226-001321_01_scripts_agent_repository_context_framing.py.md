## Goal
Modify `_neutralize` and `frame`.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/agent/repository_context/framing.py`.

## Assumptions
- None beyond the Plan.

## Design decisions
- A marker becomes `(repository-context)`, which cannot recombine into a marker; the step runs after control characters are dropped.

## Alternatives considered
N/A: decided in the Plan's Design section.

## Implementation
### Target file
`scripts/agent/repository_context/framing.py`
### Procedure
Add `_BOUNDARY_RE`, make `_ROLE_TAG_RE` case-insensitive, neutralize path and authority.
### Method
Direct edit.
### Details
REQ-001: A framed block contains exactly one start and one end marker for any content, heading and path, including case and whitespace variants.
REQ-002: Role tags are matched case-insensitively and text without a marker or tag is unchanged.

### Companion test files
- `tests/agent/repository_context/test_framing.py`
  - Procedure: Add marker and case tests; replace the pin of the surviving literal.
  - Validation: `uv run pytest tests/agent/repository_context/test_framing.py -q`

## Compatibility considerations
N/A: no signature, schema or setting changes.

## Security considerations
Only tightens a control; no new input or trust boundary.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/repository_context tests/agent/test_repository_reference.py -q`

## Completion criteria
- The requirements hold and the validation passes.

## Out of Scope
- Message role, selection, budget, phrase filtering, ChatML tags beyond the role names.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261226-001330 | 20261226-001330 | Implemented and validated |
| 2 | Run the validation | Completed | 20261226-001330 | 20261226-001330 | Implemented and validated |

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
- **Source issue**: issues/20261225-235850_rcmark001_neutralize-the-repository-context.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-001315_rcmark001_neutralize-the-repository-context.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-001321
- **Related target files**: `scripts/agent/repository_context/framing.py`, `tests/agent/repository_context/test_framing.py`
