# Run tool-ownership drift checking on the entries discovery already fetched

## Priority
Medium

## Summary
Startup fetches every server's /v1/tools twice and compares ownership drift twice with the same function. Reuse the discovery entries and remove the second fetch path.

## Background
McpToolDiscoveryService absorbed the old _check_tool_definitions check but still calls it. The discovery module docstring states that no second fetch of the same data happens.
Verification (2026-12-23, adversarial re-check): Corrected. The duplicate fetch is confirmed; two premises were wrong or incomplete.
- The total-unreachability question is already decided. plans/done/20260703-123208 chose fail-fast, mcp_06_09 is the canonical specification of it, and tests/agent/services/test_mcp_tool_discovery.py::test_unreachable_non_required_server_tool_definition_check_is_fatal pins it for a non-required server. No new owner decision is needed to keep it.
- Deriving drift input from the accepted entries alone loses detection. _build_drift_findings() creates a server key only from an accepted entry, so a reachable server that returns "tools": [] (or whose entries are all rejected) is not compared at all; the second path compares it (confirmed by calling validate_routing_against_live() with {"file_read": []}: drift is reported, with {} it is not). An unknown or wrong-owner name on a rejected entry is also seen only by the second path, which checks names alone.
- Conversely, the accepted-entry comparison reports a rejected entry's tool as missing, even for a non-required server; that is current behavior and stays.
- Callers checked: _check_tool_definitions() is imported only by mcp_tool_discovery.py and two test modules; check_tool_definitions_runtime() appears only in the module, the docs and registry/manifests/agent_api.yaml.

## Problem
- Explicit in code: McpToolDiscoveryService._fetch_all_server_entries() fetches /v1/tools, and _build_drift_findings() runs validate_routing_against_live() on the result.
- Explicit in code: _check_tool_definitions_finding() calls services.tool_validation._check_tool_definitions(), which fetches /v1/tools again in _collect_server_tool_names() with its own 5.0 second timeout and validator, then runs validate_routing_against_live() again.
- Explicit in code (rg over scripts/ and tests/): check_tool_definitions_runtime() has no caller.
- Strongly implied by code: one drift is reported as two FATAL findings.

## Reason for Change
Two fetch and validation implementations can disagree, startup makes redundant requests, and operators see duplicate findings.

## Implementation Intent
Make discovery the only fetcher and keep every current startup outcome. _fetch_server_tools() also returns the names found in an accepted response body (every entry that is an object with a non-empty string name). Discovery compares both the accepted-entry names and these body names per server, including an empty list, and merges the messages into one finding per server. The total-unreachability rule moves into discovery unchanged: at least one server was fetched and none answered gives one FATAL finding with the current message. Then delete tool_validation.

## Target Files or Areas
- scripts/agent/services/mcp_tool_discovery.py
- scripts/agent/services/mcp_tool_discovery_fetch.py
- scripts/agent/services/tool_validation.py
- tests/agent/services/test_mcp_tool_discovery.py
- tests/agent/test_repl_health.py
- tests/agent/test_repl_health_malformed.py
- docs/22_mcp/mcp_06_09_startup-validation-behavior-tool_definitions_strict.md
- docs/23_agent/agent_14_reference-api-subpackages-generated.md (regenerate)
- tools/check_docstrings_baseline.txt
- registry/manifests/agent_api.yaml

## Required Changes
- Remove _check_tool_definitions_finding() and the second fetch.
- Return the response body names from the fetch layer and use them in drift comparison as described above.
- Express the total-unreachability rule in discovery.
- Delete tool_validation.py including check_tool_definitions_runtime(), and remove its entries from the baseline and manifest files.
- Remove the monkeypatches of agent.services.mcp_tool_discovery._check_tool_definitions; move the still-meaningful tests of the deleted module to discovery.

## Constraints
Drift stays FATAL with no toggle. Severity of every existing scenario is unchanged. A server rejected at response level (unreachable, non-200, non-JSON, unsupported schema_version) is not compared.

## Acceptance Criteria
- Startup discovery sends one /v1/tools request per enabled HTTP server.
- One drifting server produces one drift finding.
- A reachable server returning an empty tool list still produces a FATAL drift finding.
- An unknown tool name on a rejected entry still produces a FATAL drift finding.
- All fetched servers unreachable still produces the FATAL "cannot validate tool ownership" finding.
- rg finds no tool_validation import.

## Testing Expectations
uv run pytest on the affected test modules, uv run ruff check, uv run mypy --no-namespace-packages scripts/ tests/eventbus tools, PYTHONPATH=scripts uv run lint-imports, and uv run python tools/run_validation_gates.py.

## Documentation Impact
Required: mcp_06_09 names the removed functions.

## Out of Scope
Changing validate_routing_against_live() or the drift definition.

## Dependencies
N/A: none

## Unresolved Questions
Resolved (recommended option, proceed): keep the total-unreachability FATAL rule. It is the recorded decision (plans/done/20260703-123208, mcp_06_09). It is in tension with ADR-004 INV-09 when every configured server is non-required; changing it would be a behavior decision for a separate issue, not part of this refactor.
Accepted edge: when every server is rejected only for schema_version, discovery counts all of them as unanswered and reports the total-unreachability FATAL, where today the second path compares names.

## AI Implementation Instruction
Do not change severity behavior. Keep the diff to the listed files.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003811
- **Related target files**: scripts/agent/services/mcp_tool_discovery.py, scripts/agent/services/mcp_tool_discovery_fetch.py, scripts/agent/services/tool_validation.py, tests/agent/services/test_mcp_tool_discovery.py, tests/agent/test_repl_health.py, tests/agent/test_repl_health_malformed.py, docs/22_mcp/mcp_06_09_startup-validation-behavior-tool_definitions_strict.md
