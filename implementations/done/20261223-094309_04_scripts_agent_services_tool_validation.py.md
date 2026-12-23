## Goal
- Delete the module. Reason: Nothing but discovery and tests use it.

## Scope
**Release unit**: single discovery path
- One file: `scripts/agent/services/tool_validation.py`.

## Assumptions
- Repository evidence (from the Plan): `rg` for `tool_validation` over `scripts/` and `tests/`: discovery line 82 and two test modules (checked in Step 2).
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
`scripts/agent/services/tool_validation.py`
### Procedure
- Delete the module after `mcp_tool_discovery.py` no longer imports it.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- `git rm scripts/agent/services/tool_validation.py`.
- Confirm with `rg -n "agent\.services\.tool_validation" scripts tests` that only the test modules changed by this Plan referred to it.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/services/test_mcp_tool_discovery.py` passes (module level; run after all documents of this Plan are applied).
- `uv run ruff check scripts/ tests/` and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` report nothing.
- `PYTHONPATH=scripts uv run lint-imports` reports 0 broken contracts.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-6` (REQ-004): `rg` finds no `tool_validation` import in `scripts/` or `tests/`.

## Out of Scope
- `validate_routing_against_live()` and the drift definition; ADR-004 severity rules; the dated logger inventory in `docs/40_shared/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | File deleted with git rm scripts/agent/services/tool_validation.py |
| 2 | Add or update tests per Validation plan | Completed | — | — | No test file; consumers handled in documents 02/03/05/06 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | pytest 153 pass (test_mcp_tool_discovery.py + test_repl_health.py, run after all Plan documents applied); ruff check scripts/ tests/: All checks passed; mypy: Success 706 files; lint-imports: 10 kept 0 broken; run_validation_gates.py (fast): all applicable gates Pass after batch archival |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261223-003811_mcpcallref003_single-discovery-tools-fetch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015743_mcpcallref003_single-discovery-tools-fetch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-094309
- **Related target files**: `scripts/agent/services/tool_validation.py`
