## Goal
- Rewrite the `MemoryStore` contract sentence so it names `iter_events()` instead of the deleted accessors (REQ-005; line 34).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one sentence of the `MemoryStore` paragraph in `docs/41_db/db_05_api_and_operations-protocol-and-backend.md`.
- Plan: `plans/20261221-095008_memrev006_memory-dead-read-surface.md`, row 6.

## Assumptions
- Sequencing: implement after the store procedure of this Plan so the page describes code that exists.
- No other Plan targets this page.

## Design decisions
- Change only the sentence "Its contract at HEAD is read-only: ..."; keep the write-path and retention sentences.

## Alternatives considered
N/A: documentation-only wording change.

## Implementation
### Target file
`docs/41_db/db_05_api_and_operations-protocol-and-backend.md`

### Procedure
1. Replace "`get_event()` returns one canonical event by `event_id`, and `search_events()` selects canonical events for the repository and branch filters" with "`iter_events()` walks every canonical event of a repository and branch scope in ordered batches".

### Method
- Re-read the line before editing (`rg -n "search_events" docs/41_db/db_05_api_and_operations-protocol-and-backend.md`).

### Details
- Do not edit other sentences of the paragraph.

## Compatibility considerations
N/A: documentation-only.

## Security considerations
N/A: documentation-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (the documentation checkers selected by `rules/tool-gates.md` "When to run which tool").

## Completion criteria
- `rg -n "get_event|search_events" docs/41_db/db_05_api_and_operations-protocol-and-backend.md` returns nothing and the documentation gates pass.

## Out of Scope
- Other documentation pages, the code, the registry manifest, and the generated reference page.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the `MemoryStore` contract sentence | Completed | 20261222-073700 | 20261222-073800 | Files: docs/41_db/db_05_api_and_operations-protocol-and-backend.md; 3a: sentence claim verified at line 34; sequencing prerequisite (_01 executed) satisfied; 3c: open out-of-memo procedure 204443_10 targets db_05 sections 3-4 only (disjoint, section 5 here) |
| 2 | Run the documentation validation gates (`rules/tool-gates.md`) | Completed | 20261222-073918 | 20261222-073918 | end-of-batch filtered full suite with --cov Pass; diff-cover Pass (base master) 20261222 |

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
- **Requirement ID**: `REQ-005` (the docs describe `iter_events` as the only read accessor)
- **Source issue**: issues/20261221-022837_memrev006_memory-dead-read-surface.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-095008_memrev006_memory-dead-read-surface.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-102825
- **Related target files**: `docs/41_db/db_05_api_and_operations-protocol-and-backend.md`
