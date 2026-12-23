## Goal
- The runner test module exercises the budget through the gate entry point and patches the gate's counter import (REQ-003 unchanged budget semantics; REQ-004 every patch targets the symbol the code under test reads).

## Scope
**Release unit**: gate-move
- In-Scope: direct calls and the patch target strings in the budget cases.
- Out-of-Scope: the assertions themselves (unchanged) and the gate module (document `20261223-093839_01_scripts_agent_context_budget_gate.py.md`).

## Assumptions
- The budget cases stay in this test module because they also exercise the two stream sites (Plan Assumptions); no case moves.

## Design decisions
- Retarget, do not rewrite: assertions, counts, and fail-closed expectations stay byte-for-byte (REQ-003).

## Alternatives considered
- N/A: fixed by the frozen Plan scope.

## Implementation
### Target file
`tests/agent/test_llm_turn_runner.py`

### Procedure
1. Replace each direct call of `runner._check_final_payload_budget` with a call of `check_final_payload_budget` imported from `agent.context_budget_gate`, passing the same arguments (`runner._ctx.conv.history` and the tool-def list).
2. Replace every patch of `agent.llm_turn_runner.get_exact_token_count` with a patch of `agent.context_budget_gate.get_exact_token_count`.

### Method
- Symbol retargeting only; test bodies otherwise unchanged.

### Details
- Cases that drive the check through the two stream sites need no patch-target change beyond step 2; they exercise the runner path where the runner now calls the gate.
- Confirm with `rg -n "llm_turn_runner.get_exact_token_count" tests` printing nothing (Plan AC-4) and `tools/check_mock_patch_targets.py`.

## Compatibility considerations
- N/A: test retargeting of moved symbols.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert with the release unit (tests patch symbols of the old location).

## Validation plan
- `uv run pytest tests/agent/test_llm_turn_runner.py tests/agent/test_llm_turn_executor.py`
- `uv run python tools/check_mock_patch_targets.py`

## Completion criteria
- The budget fail-closed cases pass with unchanged assertions (Plan AC-3); the patch-target checker reports no findings and the AC-4 search prints nothing (AC-4).

## Out of Scope
- Adding new budget cases.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Retarget the calls and patch targets to the gate module | Completed | 20261223-123403 | 20261223-123403 | Implemented; gates and tests/agent pass |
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
- **Requirement ID**: REQ-003, REQ-004
- **Source issue**: issues/20261223-002439_replref005_context-budget-gate-extraction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015413_replref005_context-budget-gate-extraction.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093839
- **Related target files**: `tests/agent/test_llm_turn_runner.py`
