## Goal
- The orchestrator test module patches the counter in the gate module (REQ-004 every patch targets the symbol the code under test reads).

## Scope
**Release unit**: gate-move
- In-Scope: patch target strings for the token counter.
- Out-of-Scope: every other case and assertion.

## Assumptions
- The wfref001 overlap on this module is compatible: it adds other cases (Plan Assumptions).

## Design decisions
- Retarget strings only (REQ-004).

## Alternatives considered
- N/A: fixed by the frozen Plan scope.

## Implementation
### Target file
`tests/agent/test_orchestrator.py`

### Procedure
1. Replace every patch of `agent.llm_turn_runner.get_exact_token_count` with a patch of `agent.context_budget_gate.get_exact_token_count`.

### Method
- String retargeting; patched behavior unchanged.

### Details
- A patch left on the old module would silently call the real tokenizer endpoint (Plan Risks); the patch-target checker and the AC-4 search prevent this.

## Compatibility considerations
- N/A: test retargeting of a moved symbol.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert with the release unit.

## Validation plan
- `uv run pytest tests/agent/test_orchestrator.py`
- `uv run python tools/check_mock_patch_targets.py`

## Completion criteria
- The orchestrator cases pass with the gate patched and `rg -n "llm_turn_runner.get_exact_token_count" tests` prints nothing (Plan AC-4).

## Out of Scope
- Cases for other Plans (wfref001, sessref003) on this module.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Retarget the patch strings to the gate module | Completed | 20261223-123403 | 20261223-123403 | Implemented; gates and tests/agent pass |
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
- **Related target files**: `tests/agent/test_orchestrator.py`
