# Rag-pipeline health test depends on ambient config

## Priority
Medium

## Summary
Make `tests/mcp_servers/cicd/test_mcp_server_health_status.py::TestRagPipelineServerHealth::test_degraded_when_embed_url_not_configured`
assert against a configuration the test controls, so its result no longer depends on the
machine's configuration file.

## Background
Found on 2026-12-08 during the `code-implementation` batch for
`plans/done/20261207-112511_auditops002_audit-capacity-health.md`. The end-of-batch full suite
reported 18419 passed and 2 failed; neither failure matched a member's changed-file list, so the
owner recorded this one as a standing defect outside that batch's scope (see the Blocker Log of
`implementations/done/20261208-092056_17_tests_audit_store_test_client.py.md`). It reproduces at
HEAD on this host.

## Problem
The case patches `shared.config_loader.ConfigLoader.load` to return an empty dict and expects
`embed_url` in the health body's `dependencies`. The rag-pipeline config object is built once at
import (`RagPipelineConfig.load()`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py:67`),
so a patch applied after import cannot change what `_check_health_deps()` reads (Explicit in code).
On this host the ambient configuration carries a reachable `embed_url`, so no `embed_url` entry is
produced and the assertion fails with only `llm_url`. The case therefore passes only when the
ambient configuration happens to have no `embed_url`. Its sibling
`test_ok_when_embed_url_configured` patches the same loader and passes for the same reason
(Strongly implied by code, Needs confirmation).

## Reason for Change
The suite is red at HEAD on this host, and the pass or fail depends on the developer's or CI's
configuration file, so the case cannot serve as regression coverage for the health contract.

## Implementation Intent
First reproduce the failure standalone and record which configuration value makes it pass, then
make the assertion deterministic through one mechanism for the whole `TestRagPipelineServerHealth`
class: either give the health route a configuration the test supplies, or assert against the
configuration the route actually reads with both directions covered. Prefer the test-side fix
unless evidence shows the route should read configuration per request.

## Target Files or Areas
- `tests/mcp_servers/cicd/test_mcp_server_health_status.py`
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` (read; changed only if the fix is on the production side)
- `tests/conftest.py` (only if a config fixture is the chosen mechanism, Needs confirmation)

## Required Changes
- Reproduce the failure standalone before editing and record the ambient value that changes the outcome.
- Replace the post-import `ConfigLoader.load` patch with a configuration the test controls, applied consistently to both cases in the class.
- Keep the two expectations: no `embed_url` gives `degraded` with `embed_url` in `dependencies`; a configured and reachable `embed_url` gives `ok`.
- Run `tools/check_mock_patch_targets.py` for any new patch target.

## Constraints
- No production behavior change unless the evidence shows the route should read configuration per request; the import-time read is the current documented startup behavior.
- The health body keeps the closed vocabulary and carries no path, host, or token.
- The test must not depend on a real embedding service; keep the reachability probe patched as the sibling case does.
- `scripts/` and `tests/` are both in the mypy `files` scope, so a production-side change must type-check.

## Acceptance Criteria
- AC-1: The case passes both with a configuration that has `embed_url` and one that does not, controlled inside the test.
- AC-2: No assertion in `TestRagPipelineServerHealth` reads the ambient configuration file.
- AC-3: `uv run pytest tests/mcp_servers/cicd/test_mcp_server_health_status.py -q` passes and the full suite passes on this host.

## Testing Expectations
- Targeted run of `tests/mcp_servers/cicd/test_mcp_server_health_status.py`, plus a case that sets the configuration value in both directions.
- `uv run python tools/check_mock_patch_targets.py` and `uv run python tools/run_validation_gates.py`.
- Full suite once to confirm the host passes; `diff-cover` at 90% applies only if a `scripts/` line changes.

## Documentation Impact
None for a test-only fix. If the production read changes, `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
and `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` need a matching
statement through the `docs/00_index.md` task-scope mapping.

## Out of Scope
- The audit capacity health mapping (that batch is closed).
- The `tests/eventbus/test_eventbus_app_isolation.py` flakiness recorded in the batch's Failure Log.
- The embedding reachability probe semantics and the other servers' health endpoints.

## Dependencies
N/A: none. The finding's record is the Blocker Log of
`implementations/done/20261208-092056_17_tests_audit_store_test_client.py.md`.

## Unresolved Questions
- Whether CI runs with an empty configuration for the rag-pipeline module, which is why the case passes there (Needs confirmation).
- Whether an injectable configuration seam is acceptable for the health route, or the test must read the import-time configuration.
- Whether `test_ok_when_embed_url_configured` passes on this host for the same reason (Needs confirmation).

## AI Implementation Instruction
Keep the change inside the test unless the evidence forces a production change. Do not touch
unrelated cases in the file. State the evidence label for the mechanism in the fix's comment or
commit message. Stop and report if the authoritative side (test assumption versus production read)
cannot be decided from the code.

## Traceability
- **Workflow phase**: `code-implementation` (failure found during the end-of-batch full-suite run), drafted by `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261207-112511_auditops002_audit-capacity-health.md`
- **Source implementation procedure**: `implementations/done/20261208-092056_17_tests_audit_store_test_client.py.md`
- **Generated at**: 20261208-172433
- **Related target files**: `tests/mcp_servers/cicd/test_mcp_server_health_status.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `tests/conftest.py`
