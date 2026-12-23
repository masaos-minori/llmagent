# Simplify McpStatusService probing and health interpretation

## Priority
Low

## Summary
McpStatusService passes a ten-element tuple between two methods, discards one element, and the command layer interprets the same health body a second time.

## Background
N/A: covered by Summary
Verification (2026-12-23, adversarial re-check): Confirmed, with design constraints found.
- McpProbeResult.self_reported_status, dependency_summary and details_summary are read outside the formatter (cmd_mcp filters rows with issues on them; tests/mcp_servers/shell/test_readiness_agreement.py asserts self_reported_status), so the service still needs the interpretation and the command call is the one to drop.
- The command interprets every body, including an empty one, and prints "Interpretation error: ..." when interpretation raises; the service skips empty bodies, leaves self_reported_status "" for them and swallows errors. Carrying only the service's current values would change the output.
- McpProbeResult.parse_failure_reason is the probe's parse error, not HealthInterpretation.parse_failure_reason (contract violation); both must survive.
- Tests build McpProbeResult directly, so a new field needs a default.

## Problem
- Explicit in code: McpStatusService._get_http_status_with_interpretation() returns a ten-element tuple written out in three return statements.
- Explicit in code: the caller binds the fifth element to _body_reason and never reads it.
- Explicit in code: the service calls interpret_health_body(), and cmd_mcp._format_health_interpretation() calls it again on result.body.
- Explicit in code: the method re-imports McpHealthProbeResult that the module already imports.

## Reason for Change
Positional returns of this size are fragile and the duplicated interpretation can diverge.

## Implementation Intent
Return a small named result from the HTTP probe method. Add McpProbeResult.interpretation (HealthInterpretation or None, default None), filled by the service for every probe result including an empty body; None only when interpretation raised or the row was built without it. The formatter uses it and calls interpret_health_body() only when it is None, which keeps the error line. The existing McpProbeResult fields keep today's values.

## Target Files or Areas
- scripts/agent/services/mcp_status.py
- scripts/agent/services/models.py
- scripts/agent/commands/cmd_mcp.py
- tests/agent/services/test_agent_mcp_status.py
- tests/agent/commands/test_cmd_mcp.py

## Required Changes
- Replace the tuple with a named type and remove the unused reason value.
- Carry the interpretation on McpProbeResult and drop the second call.
- Remove the local import.

## Constraints
/mcp status output must be unchanged, including secret and path redaction.

## Acceptance Criteria
- No tuple return above three elements remains in the module.
- interpret_health_body() runs once per server per status call when interpretation succeeds.
- /mcp status output is identical for an OK body, a contract-violating body, an empty body and an unreachable server.

## Testing Expectations
uv run pytest on the affected test modules, uv run ruff check, uv run mypy --no-namespace-packages scripts/ tests/eventbus tools, PYTHONPATH=scripts uv run lint-imports, and uv run python tools/run_validation_gates.py.

## Documentation Impact
N/A: output unchanged.

## Out of Scope
Probe concurrency and timeout behavior.

## Dependencies
Coordinate with issues/20261223-003812_mcpcallref004_serialization-stats-single-source.md (both edit cmd_mcp).

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep the output identical.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003818
- **Related target files**: scripts/agent/services/mcp_status.py, scripts/agent/services/models.py, scripts/agent/commands/cmd_mcp.py, tests/agent/services/test_agent_mcp_status.py, tests/agent/commands/test_cmd_mcp.py
