# Move or remove the startup routing-drift stage that cannot report

## Priority
Low

## Summary
The config-only validation stage runs the routing safety-tier check before tool discovery, when the live registry is always empty, so it can never report.

## Background
`docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` records this limitation, while ADR-004 INV-02 states routing drift is always fatal.
Verification (2026-12-23, adversarial re-check): Refuted, no work left. (1) The same finding was already filed and decided: issues/done/20261219-215113_startuprev001_routing-drift-dead-check.md, plans/done/20261219-220841_startuprev001_routing-drift-dead-check.md (completed 2026-12-20) chose to keep the stage as an exception-only gate, document the empty-registry condition (agent_10_01) and pin it with test_empty_live_registry_reports_no_findings_at_config_stage; relocating it was explicitly rejected. That choice was applied under a standing instruction to take the recommended option; its Plan leaves owner override (option A) possible. (2) Routing drift is not left unchecked: after discovery McpToolDiscoveryService._build_drift_findings() calls validate_routing_against_live(), which reports registry tools missing from the live response (except CONFIG_GATED_TOOLS) as FATAL, so ADR-004 INV-02 is served there.

## Problem
`Explicit in code`: `StartupValidationPipeline.check_config` calls `check_routing_safety_tiers`; `build_agent_context` leaves `runtime_tools` as `None` and only `check_services` assigns it; `check_tool_safety_tiers` returns an empty list without a runtime registry. No other production caller exists.

## Reason for Change
A safety check that is documented as fatal never runs with data.

## Implementation Intent
Decide: run the check after discovery publishes the registry, or remove the stage and rely on discovery's mismatch findings. Record the decision in the documents.

## Target Files or Areas
- scripts/agent/startup_validation.py
- scripts/agent/services/routing_drift.py
- docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md
- docs/22_mcp/mcp_03_02_tool-registry.md

## Required Changes
N/A: closed as refuted; see Background.

## Constraints
Moving the check can newly abort startup, for example when an optional server is unreachable and its tools are absent from the live registry. That case must be decided before moving it.

## Acceptance Criteria
- The check either reports on a populated registry or no longer exists.
- Optional-server unavailability behavior is explicitly tested.

## Testing Expectations
Add a startup test with a populated registry and a missing seed tool. `uv run pytest` on the affected test modules, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Required: startup validation stages and severity mapping.

## Out of Scope
Tool discovery logic.

## Dependencies
startref013 (module merge, same batch) depends on this decision.

## Unresolved Questions
N/A: none. Owner override of the earlier option B decision would be a new decision, not this issue.

## AI Implementation Instruction
Stop and ask for that decision before changing code.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-002432
- **Related target files**: scripts/agent/startup_validation.py, scripts/agent/services/routing_drift.py, docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md, docs/22_mcp/mcp_03_02_tool-registry.md
