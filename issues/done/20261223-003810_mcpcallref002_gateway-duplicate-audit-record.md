# Remove the gateway's second tool_exec audit record

## Priority
Medium

## Summary
A gated write produces an extra tool_exec record from RepositoryGateway in addition to the runner's intent and completion records. Decide on one completion record per operation and remove the other emission.

## Background
agent.tool_result_audit documents that the intent record and the completion record of one operation join on the logical call id and args_hash.
Verification (2026-12-23, adversarial re-check): Confirmed, with one added consequence.
- The only caller of gateway.execute() is tool_runner._execute_prepared_call(), and the runner records every returned result, including the runner grant denial, the gateway grant denial and the preflight denial (audit_tool_exec records error_type="denied" results; issues/done/20261003-180330_toolaudit001 requirement stays met without the gateway record).
- No reader filters on source="gateway": rg over scripts/, tests/ and docs/ finds no consumer; audit_store maintenance query only returns the column. The runner record carries source="mcp" from the transport.
- plans/done/20261203-092459_auditsql003 (row 13) only moved the existing gateway emission to the client; it did not require a second record.
- Added consequence (read from code, not reproduced): an AuditUnavailableError raised by _audit_write() after the write leaves gateway.execute() before execute_one_tool_call() can classify it. record_no_auto_retry() is not called with applied_audit_failed, and _recorded_call() finalizes the row as "failed", so an applied write is reported as failed. Removing the gateway append removes this path.
- The intent record exists only for tools in ALL_SIDE_EFFECTING_TOOLS and for non-preview calls, while the gateway gates by the registry side_effect_class (see mcpcallref005).

## Problem
- Explicit in code: RepositoryGateway._audit_write() appends a tool_exec event with no args and no idempotency_key, so it has no args_hash and cannot join the other two records.
- Explicit in code: tool_runner.execute_one_tool_call() then calls record_tool_exec() for the same call.
- Explicit in code: _audit_write() calls append_event() from a coroutine; append_event() blocks on the future result, so the event loop waits for the Writer exchange. The runner offloads the same kind of append with run_store_call().

## Reason for Change
Duplicate, unjoinable audit rows distort counts, and the synchronous append blocks the loop on every write.

## Implementation Intent
Keep the runner as the single audit emitter for tool execution. Do not carry a gateway origin marker onto the completion record: no consumer reads it, and the record's source field already holds the transport value.

## Target Files or Areas
- scripts/agent/repository_gateway.py
- tests/agent/test_repository_gateway.py

## Required Changes
- Remove RepositoryGateway._audit_write() and its call, and the imports that become unused.
- Update the module and class docstrings that describe audit emission as a gateway step.
- Replace TestAudit::test_audit_emitted_on_write with a test that the gateway appends no event.
- Add a test that a grant denial and a preflight denial through tool_runner each produce a completion record with error_code "denied".

## Constraints
Audit fail-closed behavior for side-effecting calls must be preserved (ADR-018 INV-04). An unavailable Writer must still deny before the side effect through the intent record.

## Acceptance Criteria
- One applied gated write of a tool in ALL_SIDE_EFFECTING_TOOLS produces one intent record and one completion record.
- repository_gateway.py imports neither append_event nor build_event.
- A completion append failure after a gated write is classified as applied_audit_failed.

## Testing Expectations
uv run pytest on the affected test modules, uv run ruff check, uv run mypy --no-namespace-packages scripts/ tests/eventbus tools, PYTHONPATH=scripts uv run lint-imports, and uv run python tools/run_validation_gates.py.

## Documentation Impact
No docs/ file lists the gateway as an audit emitter (checked 2026-12-23); docstrings only.

## Out of Scope
Changing the audit event contract in scripts/audit_store.

## Dependencies
Depends on issues/20261223-003809_mcpcallref001_gateway-drops-execution-context.md (fix the gateway execution path first).

## Unresolved Questions
N/A: none (no consumer of source="gateway" rows exists in the repository).

## AI Implementation Instruction
Verify every denial path still emits a record before removing anything; stop and report if one would be lost.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003810
- **Related target files**: scripts/agent/repository_gateway.py, tests/agent/test_repository_gateway.py
