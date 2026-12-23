## Goal
- The state-model page describes the compensation status truthfully (REQ-003 keep the field and describe it truthfully).

## Scope
**Release unit**: N/A: not part of a release unit
- In-Scope: one sentence of the "Compensation status" bullet.
- Out-of-Scope: the rest of the page and the code-side comment (document `20261223-093724_03_scripts_agent_turn_result.py.md`).

## Assumptions
- The page states "The status is carried on the persistence error and on the turn result"; only that sentence changes.

## Design decisions
- Keep the bullet and the surrounding ADR-014 context; change only the carrier claim (REQ-003).

## Alternatives considered
- N/A: fixed by the frozen Plan scope.

## Implementation
### Target file
`docs/23_agent/agent_04_01_state-and-persistence-state-model.md`

### Procedure
1. Rewrite the "Compensation status" sentence: the status is carried on the persistence error; no production path sets or reads the `TurnResult` field.

### Method
- Sentence-level edit in English.

### Details
- Land with document 03 so code and documentation agree at the same commit.

## Compatibility considerations
- N/A: documentation text; the documentation gates check structure.

## Security considerations
- N/A: documentation text.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py`
- `uv run python tools/generate_reference_table.py --check`

## Completion criteria
- The page no longer says the status is carried on the turn result or that the orchestrator reads it (Plan AC-2) and the documentation gates pass.

## Out of Scope
- Other pages; the state-model sections not naming compensation.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the Compensation status bullet sentence | Completed | 20261223-114803 | 20261223-114803 | Land with document 03 |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261223-114803 | 20261223-114803 |  |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261223-002436_replref002_unused-turn-result-members.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-013013_replref002_unused-turn-result-members.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093724
- **Related target files**: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
