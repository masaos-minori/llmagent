## Goal
- Rewrite the `MemoryStore` read-accessor bullet so it describes `iter_events` only (REQ-005; line 50).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `MemoryStore` read-accessor bullet of `docs/23_agent/agent_11_03_memory-module-reference.md`.
- Plan: `plans/20261221-095008_memrev006_memory-dead-read-surface.md`, row 5.

## Assumptions
- Sequencing: implement after the store procedure of this Plan so the page describes code that exists.
- Compatible overlap: the memrev002, memrev003, and memrev005 Plans edit other lines of this page (the dedup bullet, the retrieval-for-injection bullet, and the `embed_dim` bullet). Re-read the bullet before editing, since earlier edits can shift line numbers.

## Design decisions
- Keep the filter and ordering facts that stay true for `iter_events`; drop the session exclusion and the removed accessor names.

## Alternatives considered
N/A: documentation-only wording change.

## Implementation
### Target file
`docs/23_agent/agent_11_03_memory-module-reference.md`

### Procedure
1. Replace the bullet beginning "`MemoryStore` read accessors (get_event, search_events, `iter_events` in `scripts/agent/memory/store.py`)" with: the `MemoryStore` read accessor `iter_events` in `scripts/agent/memory/store.py` walks every canonical event of the scope in ordered batches (`event_time` descending, then `event_id` descending) under exact `repository` and `branch` filters (a filter value that is not `None` must match the row exactly) and carries no cap; ranking belongs to retrieval.

### Method
- Re-read the bullet before editing (`rg -n "MemoryStore. read accessors" docs/23_agent/agent_11_03_memory-module-reference.md`).

### Details
- Do not edit other bullets or generated blocks.

## Compatibility considerations
N/A: documentation-only.

## Security considerations
N/A: documentation-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (the documentation checkers selected by `rules/tool-gates.md` "When to run which tool").

## Completion criteria
- `rg -n "get_event|search_events" docs/23_agent/agent_11_03_memory-module-reference.md` returns nothing and the documentation gates pass.

## Out of Scope
- Other documentation pages, the code, the registry manifest, and the generated reference page.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the read-accessor bullet | Completed | 20261222-073330 | 20261222-073430 | Files: docs/23_agent/agent_11_03_memory-module-reference.md; 3a: bullet claim verified at line 50; step 2 stale finding fixed by the template plain-word convention (get_event/search_events cited without backticks: symbols the sibling _01 procedure deleted); sequencing prerequisite (_01 executed) satisfied |
| 2 | Run the documentation validation gates (`rules/tool-gates.md`) | Completed | 20261222-073430 | 20261222-074000 | run_validation_gates: no Fail end-of-batch filtered full suite with --cov Pass; diff-cover Pass (base master) 20261222 |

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
- **Related target files**: `docs/23_agent/agent_11_03_memory-module-reference.md`
