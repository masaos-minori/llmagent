## Goal
- Replace the sentence that names `get_event()` and `search_events()` as the store contract so it names `iter_events()` as the only read accessor (REQ-005; line 64).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one sentence of the memory-layer paragraph in `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`.
- Plan: `plans/20261221-095008_memrev006_memory-dead-read-surface.md`, row 4.

## Assumptions
- Sequencing: implement after the store procedure of this Plan (`implementations/20261221-102825_01_scripts_agent_memory_store.py.md`) so the page describes code that exists.
- No other Plan targets this page.

## Design decisions
- Change only the clause "`get_event()` and `search_events()` are its contract"; keep the read-only statement and the rest of the paragraph.

## Alternatives considered
N/A: documentation-only wording change.

## Implementation
### Target file
`docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`

### Procedure
1. In the sentence beginning "The memory layer (`MemoryStore` in `agent/memory/store.py`) is read-only at HEAD", replace "`get_event()` and `search_events()` are its contract, and it performs no write" with "`iter_events()` is its only read accessor, and it performs no write".

### Method
- Re-read the line before editing (`rg -n "search_events" docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`).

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
- `rg -n "get_event|search_events" docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` returns nothing and the documentation gates pass.

## Out of Scope
- Other documentation pages, the code, the registry manifest, and the generated reference page.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the store contract sentence | Completed | 20261222-073000 | 20261222-073100 | Files: docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md; 3a: sentence claim verified; sequencing prerequisite (_01 executed) satisfied |
| 2 | Run the documentation validation gates (`rules/tool-gates.md`) | Completed | 20261222-073100 | 20261222-074000 | run_validation_gates: no Fail end-of-batch filtered full suite with --cov Pass; diff-cover Pass (base master) 20261222 |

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
- **Related target files**: `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`
