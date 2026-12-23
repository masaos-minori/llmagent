# Decide side-effect status of a tool call with one predicate

## Priority
Low

## Summary
The agent decides whether a call is side-effecting in three different ways. Use one.

## Background
classify_operation_type() states that the registered tool's declared side_effect_class is the decision input and the static tool sets are reference data only.
Verification (2026-12-23, adversarial re-check): Corrected. The three rules are confirmed; the stated reason they agree is wrong, and the proposed unification alone could weaken a gate.
- check_write_classification() compares only the declared is_write with the static sets. classify_operation_type() reads side_effect_class, a separate declared field that no validation ties to is_write (plans/done/20261202-001250_routedocs001 records that neither derives from the other). A tool with is_write=true, listed in the static sets, but declared side_effect_class="read_only" passes startup, is classified READ (no grant, no gateway check), and only _side_effecting() still treats it as side-effecting.
- So replacing _side_effecting() by the declared classification is weaker for that declaration unless the two fields are first tied together.
- All 98 tool declarations shipped under scripts/mcp_servers agree today on static-set membership, side_effect_class != "read_only" and is_write (checked by importing the declaration modules).
- An UNKNOWN tool cannot reach execution: tool_preparation rejects a name the RuntimeToolRegistry does not hold.
- ADR-003 and plans/done/20261121-105007_agentcfg003 (REQ-007) make the declared value the authority and the static sets drift data only, so a union with the static sets is not an option.

## Problem
- Explicit in code: tool_call_identity._side_effecting() tests membership in ALL_SIDE_EFFECTING_TOOLS and gates the intent record and the fail-closed state-row writes in tool_runner.
- Explicit in code: tool_runner._execute_prepared_call() uses classify_operation_type() != READ (UNKNOWN counts as side-effecting) for the grant requirement.
- Explicit in code: tool_audit.audit_tool_exec() uses membership in _MANDATORY_AUDIT_OP_TYPES (UNKNOWN does not count).
- Strongly implied by code: they agree today only because a declaration that disagrees with the static sets is a FATAL startup finding.

## Reason for Change
Three rules for one safety property make a later change easy to apply to only one gate.

## Implementation Intent
First make the declaration self-consistent: check_write_classification() also reports a tool whose side_effect_class != "read_only" differs from is_write (FATAL at discovery, like the existing finding). Then define one agent-side predicate, classify_operation_type() != READ, and use it at the three sites. UNKNOWN counts as side-effecting at every gate.

## Target Files or Areas
- scripts/agent/tool_call_identity.py
- scripts/agent/tool_runner.py
- scripts/agent/tool_audit.py
- scripts/agent/tool_policy.py

## Required Changes
- Add the side_effect_class / is_write consistency finding and its test.
- Replace _side_effecting() and the two inline rules with the shared predicate.
- Keep the denied-result exemption in audit_tool_exec().

## Constraints
No gate may become weaker for any declaration that passes startup. The transport's static set in the shared layer stays. ADR-003 cites tool_call_identity; keep the module path.

## Acceptance Criteria
- One definition of side-effecting in scripts/agent.
- A declaration with is_write and side_effect_class in disagreement produces a FATAL startup finding.
- Existing fail-closed tests pass; test fixtures may only be changed to give a registry to code that now needs one.

## Testing Expectations
uv run pytest on the affected test modules, uv run ruff check, uv run mypy --no-namespace-packages scripts/ tests/eventbus tools, PYTHONPATH=scripts uv run lint-imports, and uv run python tools/run_validation_gates.py.

## Documentation Impact
Update the ADR-003 Implementation Notes sentence on startup drift reporting and the matching description in docs/22_mcp/mcp_03_02_tool-registry.md so they name the added comparison.

## Out of Scope
The transport and MCP server side-effect sets.

## Dependencies
Do this before issues/20261223-003817_mcpcallref009_extract-toolcall-state-writers.md (both edit the state-row writers). issues/20261223-003814_mcpcallref006_approval-path-duplicate-classification.md edits tool_policy.py, tool_audit.py and tool_call_identity.py too; run the two sequentially, this one first.

## Unresolved Questions
Resolved (recommended option, proceed): UNKNOWN is treated as side-effecting at every gate. It is unreachable after preparation, so this only makes the fail-closed branch uniform.

## AI Implementation Instruction
Behavior must be equal or stricter for every registered tool; stop and report otherwise.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003813
- **Related target files**: scripts/agent/tool_call_identity.py, scripts/agent/tool_runner.py, scripts/agent/tool_audit.py, scripts/agent/tool_policy.py
