## Goal
- State in the module reference that the retrieval-for-injection exclusion applies before the result limit (REQ-004, REQ-005; line 73).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the retrieval-for-injection bullet in `docs/23_agent/agent_11_03_memory-module-reference.md`.
- Plan: `plans/20261221-094313_memrev003_injection-exclusion-after-cap.md`, row 6.

## Assumptions
- Sequencing: implement after the injection procedure of this Plan, so the page describes behavior that exists.
- Compatible overlap: the memrev002, memrev005, and memrev006 Plans edit other lines of this page (lines 62, 51, 50); this document edits only the bullet at line 73. Re-read the line before editing, since earlier edits can shift line numbers.

## Design decisions
- Add one clause to the existing bullet; do not restructure the list.

## Alternatives considered
N/A: documentation-only wording change.

## Implementation
### Target file
`docs/23_agent/agent_11_03_memory-module-reference.md`

### Procedure
1. In the bullet at line 73 ("Retrieval for injection excludes memories whose provenance `session_id` equals the current session ..."), add that injection requests the exclusion and the retriever applies it in SQL before the result limit, so excluded rows never consume the cap.

### Method
- Re-read the line before editing (`rg -n "Retrieval for injection excludes" docs/23_agent/agent_11_03_memory-module-reference.md`) and edit only that bullet.

### Details
- Do not edit the other bullets or generated blocks of the page.

## Compatibility considerations
N/A: documentation-only.

## Security considerations
N/A: documentation-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (the documentation checkers selected by `rules/tool-gates.md` "When to run which tool").

## Completion criteria
- The bullet states that the exclusion precedes the result limit, and the documentation gates pass.

## Out of Scope
- Other documentation pages, the code, and the retrieval ranking description.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the retrieval-for-injection bullet | Completed | 20261221-110009 | 20261221-110034 | docs sentence updated |
| 2 | Run the documentation validation gates (`rules/tool-gates.md`) | Completed | 20261221-154137 | 20261221-154137 | full suite and diff-cover passed (memrev003 batch) Reopened: batch full suite failed; not yet closed; full suite and diff-cover passed (memrev003 batch, after fixing 2 out-of-scope test doubles) |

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
- **Requirement ID**: `REQ-004` (exclusion precedes the cap), `REQ-005` (one statement of ownership)
- **Source issue**: issues/20261221-022834_memrev003_injection-exclusion-after-cap.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-094313_memrev003_injection-exclusion-after-cap.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-101543
- **Related target files**: `docs/23_agent/agent_11_03_memory-module-reference.md`
