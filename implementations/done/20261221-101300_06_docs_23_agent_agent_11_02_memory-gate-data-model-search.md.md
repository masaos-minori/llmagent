## Goal
- State in the data-model page that exact dedup compares the normalized content hash and the event type (REQ-005; line 57).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one statement in `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`.
- Plan: `plans/20261221-094011_memrev002_dedup-ignores-event-type.md`, row 6.

## Assumptions
- Sequencing: implement after the ingestion procedure of this Plan (`implementations/20261221-101300_02_scripts_agent_memory_ingestion.py.md`), so the documented behavior exists when the page says it.
- No other Plan targets this page.

## Design decisions
- Change only the sentence that states the dedup condition; keep the surrounding wording and links.
- Use the same phrase in all three pages: an exact match needs the same normalized content and the same event type.

## Alternatives considered
N/A: documentation-only wording change.

## Implementation
### Target file
`docs/23_agent/agent_11_02_memory-gate-data-model-search.md`

### Procedure
1. In the write-path paragraph at line 57, change "exact dedup compares the normalized content hash of the new event" so the compared key is the normalized content hash and the event type of the new event.

### Method
- Read the line again before editing (`rg -n "exact dedup compares" docs/23_agent/agent_11_02_memory-gate-data-model-search.md`) and replace only that sentence.

### Details
- Do not edit generated blocks, the registry, or other pages; the generated reference lists symbols by name and does not change.

## Compatibility considerations
N/A: documentation-only.

## Security considerations
N/A: documentation-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (the documentation checkers selected by `rules/tool-gates.md` "When to run which tool").

## Completion criteria
- The page states that exact dedup requires the same normalized content and the same event type, and the documentation gates pass.

## Out of Scope
- Other documentation pages, the code, and the near-duplicate (`duplicate_of`) description.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the dedup statement | Completed | 20261221-105149 | 20261221-105842 | docs/code edit applied |
| 2 | Run the documentation validation gates (`rules/tool-gates.md`) | Completed | 20261221-105849 | 20261221-105849 | full suite and diff-cover passed (memrev002 batch) |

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
- **Requirement ID**: `REQ-005` (the memory docs state the type-aware dedup)
- **Source issue**: issues/20261221-022833_memrev002_dedup-ignores-event-type.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-094011_memrev002_dedup-ignores-event-type.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-101300
- **Related target files**: `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`
