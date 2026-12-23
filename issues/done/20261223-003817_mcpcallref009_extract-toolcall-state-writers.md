# Move the tool_call_state writers out of tool_runner

## Priority
Low

## Summary
tool_runner is close to the module size limit and mixes scheduling, state-row writes and result presentation. Extract the intent and state-row writers.

## Background
Earlier splits already moved round recording, call identity and result audit out of this module.
Verification (2026-12-23, adversarial re-check): Confirmed, with missed references.
- tool_runner.py is 29060 bytes against the 32768-byte limit; the gate passes today.
- docs/22_mcp/mcp_03_01_dispatch-and-routing.md names scripts/agent/tool_runner.py::_record_pending_state() and _commit_intent() in the canonical "Intent gate before dispatch" bullet; the move makes that citation stale.
- tests/agent/test_tool_preparation.py and tests/agent/test_turn_path_write_offload.py import these functions from agent.tool_runner, and one test patches agent.tool_runner.record_tool_intent.
- ADR-019 (merge of leaf modules of 2 KB or less) does not apply: the extracted module is larger.

## Problem
- Explicit in code: tool_runner.py is about 29 KB against the 32768-byte gate of tools/check_module_size.py.
- Explicit in code: _commit_intent(), _record_pending_state() and _finalize_state() form one self-contained concern.
- Explicit in code: _record_transport_failure() only forwards to record_transport_failure().

## Reason for Change
Little headroom is left before the size gate fails.

## Implementation Intent
Create one module for the intent and state-row lifecycle and remove the pass-through wrapper.

## Target Files or Areas
- scripts/agent/tool_runner.py
- a new scripts/agent module for tool-call state rows
- tests/agent/test_tool_runner.py
- tests/agent/test_tool_preparation.py
- tests/agent/test_turn_path_write_offload.py
- docs/22_mcp/mcp_03_01_dispatch-and-routing.md

## Required Changes
- Move the three writers and the intent failure constants.
- Call record_transport_failure() directly.
- Update patch targets (tools/check_mock_patch_targets.py).

## Constraints
Write order, fail-closed behavior and offload to the single store worker must not change.

## Acceptance Criteria
- tool_runner.py shrinks and lint-imports passes.
- All existing tests pass with updated import paths only.

## Testing Expectations
uv run pytest on the affected test modules, uv run ruff check, uv run mypy --no-namespace-packages scripts/ tests/eventbus tools, PYTHONPATH=scripts uv run lint-imports, and uv run python tools/run_validation_gates.py.

## Documentation Impact
Required: update the function citations in mcp_03_01 and regenerate the reference tables. Check docs/23_agent/agent_06_01 for statements naming the module.

## Out of Scope
Behavior changes and the approval wrapper.

## Dependencies
Depends on issues/20261223-003813_mcpcallref005_one-side-effect-predicate.md and issues/20261223-003815_mcpcallref007_named-tool-result-type.md . Also coordinate with issues/20261223-003102_sessref003_remove-unused-save-many.md (edits tool_runner).

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Move code only.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003817
- **Related target files**: scripts/agent/tool_runner.py, a new scripts/agent module for tool-call state rows, tests/agent/test_tool_runner.py, tests/agent/test_tool_preparation.py, tests/agent/test_turn_path_write_offload.py, docs/22_mcp/mcp_03_01_dispatch-and-routing.md
