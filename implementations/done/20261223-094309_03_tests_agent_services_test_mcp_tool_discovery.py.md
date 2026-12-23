## Goal
- Modify: remove the `_check_tool_definitions` monkeypatches, delete the two cases whose subject is the removed wrapper, and add the request-count, empty-list, rejected-entry, single-finding and malformed-entry cases. Reason: Every case that patches the removed import fails once it is gone; two of them test the removed wrapper itself.

## Scope
**Release unit**: single discovery path
- One file: `tests/agent/services/test_mcp_tool_discovery.py`.

## Assumptions
- Repository evidence (from the Plan): `monkeypatch.setattr("agent.services.mcp_tool_discovery._check_tool_definitions"` appears 18 times; `test_severity_unified_for_tool_definitions_has_issues` and `test_tool_definitions_check_surfaces_as_outcome_not_exception` assert the output of the removed wrapper (rechecked at procedure generation).
- The issue's accepted edge holds: when every server is rejected only for `schema_version`, discovery now reports the total-unreachability FATAL, where the second path compared names.
- The separate 5.0 second timeout of the second fetch is dropped; the single fetch keeps `get_effective_health_timeout()`.
- Overlaps on `tools/test_taxonomy_baseline.txt`, `tools/check_docstrings_baseline.txt`, `registry/manifests/agent_api.yaml` and the generated agent docs with other plans are row-level and compatible.

## Design decisions
- Fetch result: add a fourth element `body_names: list[str] | None`. `None` means the response was rejected, or some entry is not an object with a non-blank string name. This is the validity rule of the removed `_validate_tools_response()`, so a server with such an entry is still left out of the body comparison and still counts as unanswered for the total rule.
- The issue text says "the names found in an accepted response body (every entry that is an object with a non-empty string name)". Reading the list as all-or-nothing per server is the only reading that satisfies "Keep every current startup outcome"; a per-entry filter would turn some current non-FATAL or FATAL cases into the opposite. A rejected entry that has a name (schema-2.0 failure) is in the list, so AC-4 holds.
- Accepted-entry comparison: unchanged, only servers with at least one accepted entry. Comparing an empty accepted list would add a new FATAL for a server whose entries are all rejected.
- Merge: per server, concatenate both message lists without duplicates and emit `Live routing drift [{server}]: {messages}`.
- Total rule: keys of fetched servers with `body_names is None` are listed as `Unreachable servers` in the current message text. `DiscoveryResult.unreachable` is unchanged.
- Consumer scan (`_check_tool_definitions`): discovery, `tests/agent/test_repl_health.py`, `tests/agent/test_repl_health_malformed.py`, `tests/agent/services/test_mcp_tool_discovery.py` are target rows; `tests/agent/services/test_mcp_tool_discovery_posture_gate.py`, `tests/agent/services/test_runtime_tool_routing_integration.py`, `tests/integration/test_production_security_regression.py` are not affected: testmon lists them because they execute the module through discovery, and they patch no name of it.
- `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` names the module in a dated measurement: not affected: it records a past HEAD.
- Module size: `mcp_tool_discovery.py` is 18881 B, under the gate.
- Security: the request still carries `cfg.auth_headers()`; no gate is removed.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tests/agent/services/test_mcp_tool_discovery.py`
### Procedure
- Remove all `_check_tool_definitions` monkeypatches (18 sites) and the then-unused `HealthCheckResult` imports.
- Delete the two cases that test the removed wrapper.
- Add the cases of the Plan.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- Delete `test_severity_unified_for_tool_definitions_has_issues` and `test_tool_definitions_check_surfaces_as_outcome_not_exception`.
- Add: `http.get.await_count` equals the number of enabled HTTP servers; empty tool list is a FATAL drift; rejected entry with an unknown name is a FATAL drift; one server drifting in both comparisons yields one finding; all servers unreachable is FATAL; a single server with a non-object entry is FATAL with the total message; no enabled server yields no finding.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/services/test_mcp_tool_discovery.py` passes (module level; run after all documents of this Plan are applied).
- `uv run ruff check tests/` reports nothing.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-1` (REQ-001): Startup discovery sends one `/v1/tools` request per enabled HTTP server.
- `AC-2` (REQ-002): One drifting server produces one drift finding.
- `AC-3` (REQ-002): A reachable server returning an empty tool list still produces a FATAL drift finding.
- `AC-4` (REQ-002): An unknown tool name on a rejected entry still produces a FATAL drift finding.
- `AC-5` (REQ-003): All fetched servers unreachable, or answering only with a rejected response or an unnamed entry, still produces the FATAL "cannot validate tool ownership" finding.

## Out of Scope
- `validate_routing_against_live()` and the drift definition; ADR-004 severity rules; the dated logger inventory in `docs/40_shared/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | 18 _check_tool_definitions monkeypatch blocks, 2 wrapper cases, unused HealthCheckResult/ServiceWarning imports removed |
| 2 | Add or update tests per Validation plan | Completed | — | — | TestSingleDiscoveryPath added: AC-1 one request per server, AC-2 merged drift, AC-3 empty list drift, AC-4 rejected-entry drift, AC-5 total rule (2 cases), no-server silence |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | pytest 153 pass (test_mcp_tool_discovery.py + test_repl_health.py, run after all Plan documents applied); ruff check tests/: passed; run_validation_gates.py (fast): all applicable gates Pass after batch archival |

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
- **Requirement ID**: `REQ-001`, `REQ-003`
- **Source issue**: issues/20261223-003811_mcpcallref003_single-discovery-tools-fetch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015743_mcpcallref003_single-discovery-tools-fetch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-094309
- **Related target files**: `tests/agent/services/test_mcp_tool_discovery.py`
