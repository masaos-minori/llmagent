## Goal
- The block-attribution case imports the category function from the gate module (REQ-004 every patch and call targets the moved symbol).

## Scope
**Release unit**: gate-move
- In-Scope: one import and one call in the attribution assertion.
- Out-of-Scope: every other case in the module.

## Assumptions
- The assertion logic (categories and counts) is unchanged (REQ-003).

## Design decisions
- Import `_message_category` from the gate module instead of calling it through the runner class (REQ-004).

## Alternatives considered
- N/A: fixed by the frozen Plan scope.

## Implementation
### Target file
`tests/agent/test_conversation_state_manager.py`

### Procedure
1. Replace `LLMTurnRunner._message_category(msg, 0, 99)` with a call to `_message_category` imported from `agent.context_budget_gate`, same arguments.
2. Drop the `LLMTurnRunner` import if no remaining case uses it.

### Method
- Symbol retargeting only.

### Details
- The helper is private to the gate module; importing it in a test is the same pattern the current case uses with the runner class.

## Compatibility considerations
- N/A: test retargeting of a moved symbol.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert with the release unit.

## Validation plan
- `uv run pytest tests/agent/test_conversation_state_manager.py`

## Completion criteria
- The attribution case passes against the gate implementation (Plan AC-4).

## Out of Scope
- The sessref006 overlap on this module: it edits other lines (Plan Assumptions).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Retarget the category call to the gate module | Completed | 20261223-123403 | 20261223-123403 | Implemented; gates and tests/agent pass |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-123403 | 20261223-123403 | Implemented; gates and tests/agent pass |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261223-002439_replref005_context-budget-gate-extraction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015413_replref005_context-budget-gate-extraction.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093839
- **Related target files**: `tests/agent/test_conversation_state_manager.py`
