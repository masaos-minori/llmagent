# Delete unused tool DTOs and exception classes

## Priority
Low

## Summary
Several types in the tool subsystem have no production use. Delete them.

## Background
ADR-019 lists agent/tool_models.py as a dead-code flag (no production importer), so it is a deletion review case and not a merge case.
Verification (2026-12-23, adversarial re-check): Confirmed, with scope corrections.
- rg over scripts/, tests/, docs/, tools/, registry/, config and deploy files finds no string or dynamic reference to the removed names beyond generated reference files and one comment in tests/integration/test_rag_llm_integration.py.
- tests/agent/test_tool_models.py also tests AuditEvent fields; only its GuardDecision part belongs to the removed types.
- plans/done/20260611-101022 planned ToolCallRequest, ToolMeta, GuardDecision and ToolArgumentsDecodeError; the scheduler now takes ToolSpec and preparation rejects bad JSON with a result, so those four were superseded. LifecycleConfigurationError was planned for a stdio lifecycle module that raises it nowhere today.
- ApprovalDecisionType.PLAN_BLOCKED is not simply dead: issues/done/20261201-182228_auditsql003 asked for plan-mode blocks to be audited, and no code does it. Keep the member.

## Problem
- Explicit in code (rg over scripts/ and tests/): ToolCallRequest, ToolMeta, ToolArgumentsDecodeError and LifecycleConfigurationError have no reference outside their definition and a test comment.
- Explicit in code: GuardDecision and GuardDecisionType are used only by tool_models itself and tests/agent/test_tool_models.py.

## Reason for Change
Dead types suggest contracts that do not exist.

## Implementation Intent
Delete the listed types and the tests that only cover them.

## Target Files or Areas
- scripts/agent/tool_models.py
- scripts/agent/tool_exceptions.py
- scripts/agent/tool_enums.py
- tests/agent/test_tool_models.py
- tests/integration/test_rag_llm_integration.py (comment only)
- registry/manifests/agent_api.yaml

## Required Changes
- Remove ToolCallRequest, ToolMeta, GuardDecision, GuardDecisionType, ToolArgumentsDecodeError and LifecycleConfigurationError.
- Remove TestGuardDecisionBlocks and the matching module docstring paragraph; keep the other tests.
- Reword the integration-test comment that names ToolArgumentsDecodeError.
- Regenerate manifests and reference tables.
- tool_models.py stays and holds ToolExecutionResult (mcpcallref007).

## Constraints
Keep ToolExecutionResult and every ApprovalDecisionType member.

## Acceptance Criteria
- rg finds none of the removed names in scripts/ and tests/.

## Testing Expectations
uv run pytest on the affected test modules, uv run ruff check, uv run mypy --no-namespace-packages scripts/ tests/eventbus tools, PYTHONPATH=scripts uv run lint-imports, and uv run python tools/run_validation_gates.py.

## Documentation Impact
Regenerate docs/23_agent/agent_13_reference-api-generated.md with the generator.

## Out of Scope
ApprovalDecisionType members used by the audit outcome map.

## Dependencies
Depends on issues/20261223-003815_mcpcallref007_named-tool-result-type.md .

## Unresolved Questions
Resolved (recommended option, proceed): ApprovalDecisionType is not changed here. The missing plan-mode block audit record is a separate behavior question for its own issue.

## AI Implementation Instruction
Re-run the caller search before each deletion.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003816
- **Related target files**: scripts/agent/tool_models.py, scripts/agent/tool_exceptions.py, scripts/agent/tool_enums.py, tests/agent/test_tool_models.py, registry/manifests/agent_api.yaml
