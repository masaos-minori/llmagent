## Goal
- Startup sends one `/v1/tools` request per enabled HTTP server and reports one drift finding per drifting server, with every current startup severity kept.

## Priority
Medium

## Scope
- **In-Scope**: Return the response body names from the discovery fetch; compare accepted and body names in discovery; move the total-unreachability rule into discovery; delete `scripts/agent/services/tool_validation.py` with its tests, manifest and baseline entries; update the canonical doc.
- **Out-of-Scope**: `validate_routing_against_live()` and the drift definition; ADR-004 severity rules; the dated logger inventory in `docs/40_shared/`.
- **Dependencies**: N/A: none. `tools/check_docstrings_baseline.txt` and `registry/manifests/agent_api.yaml` are also edited by other frozen plans (replref003 and others), in other rows.

## Background
`McpToolDiscoveryService` absorbed the old `_check_tool_definitions` check but still calls it, so startup fetches every server twice and compares drift twice.

## Problem
`_fetch_all_server_entries()` fetches `/v1/tools`; `_check_tool_definitions_finding()` calls `tool_validation._check_tool_definitions()`, which fetches again with its own 5.0 second timeout and validator and runs `validate_routing_against_live()` again. One drift is reported as two FATAL findings. `check_tool_definitions_runtime()` has no caller.

## Reason for Change
Two fetch and validation implementations can disagree, startup makes redundant requests, and operators see duplicate findings.

## Implementation Intent
Discovery becomes the only fetcher. The fetch layer also returns the body names; discovery runs both comparisons on the single response and merges them, and owns the total-unreachability rule.

## Requirements
- `REQ-001`: `_fetch_server_tools()` also returns the names of an accepted response body, or none when the response is rejected or an entry is not an object with a non-blank string name.
- `REQ-002`: Drift is compared once per server over the accepted-entry names (servers with at least one accepted entry) and over the body names (including an empty list), and yields one finding per server.
- `REQ-003`: When at least one server was fetched and none returned body names, discovery adds one FATAL finding with the current total-unreachability message.
- `REQ-004`: The second fetch path and `tool_validation.py` are removed with their tests, manifest and baseline entries, and docs.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/services/mcp_tool_discovery_fetch.py` | Modify `_fetch_server_tools()` and `_warning_fetch_result()` to return the body names. | The names of rejected entries and of an empty list are lost today. | REQ-001 / AC-3, AC-4 | `_fetch_server_tools` (line 87) returns a 3-tuple; `_normalize_entries` keeps accepted entries only (checked in Step 3) | `tests/agent/services/test_mcp_tool_discovery.py` | Verified |
| `scripts/agent/services/mcp_tool_discovery.py` | Modify drift building and the unreachability rule, and remove `_check_tool_definitions_finding()`, its import and the module docstring sentences about it. | It runs the second fetch and the second comparison. | REQ-002, REQ-003, REQ-004 / AC-1 to AC-5 | Import at line 82, call at line 178, method `_check_tool_definitions_finding`, `_build_drift_findings` (checked in Step 3) | `tests/agent/services/test_mcp_tool_discovery.py` | Verified |
| `tests/agent/services/test_mcp_tool_discovery.py` | Modify: remove the `_check_tool_definitions` monkeypatches, delete the two cases whose subject is the removed wrapper, and add the request-count, empty-list, rejected-entry, single-finding and malformed-entry cases. | Every case that patches the removed import fails once it is gone; two of them test the removed wrapper itself. | REQ-001 to REQ-003 / AC-1 to AC-5 | `monkeypatch.setattr("agent.services.mcp_tool_discovery._check_tool_definitions"` appears 18 times; `test_severity_unified_for_tool_definitions_has_issues` and `test_tool_definitions_check_surfaces_as_outcome_not_exception` assert the output of the removed wrapper (rechecked at procedure generation) | itself | Verified |
| `scripts/agent/services/tool_validation.py` | Delete the module. | Nothing but discovery and tests use it. | REQ-004 / AC-6 | `rg` for `tool_validation` over `scripts/` and `tests/`: discovery line 82 and two test modules (checked in Step 2) | `tests/agent/services/test_mcp_tool_discovery.py` | Verified |
| `tests/agent/test_repl_health.py` | Modify: delete `TestCheckToolDefinitions` and the `_check_tool_definitions` import. | They test the deleted function. | REQ-004 / AC-6 | Import at line 23, class at line 139 (checked in Step 3) | itself | Verified |
| `tests/agent/test_repl_health_malformed.py` | Delete the module. | Every test in it imports the deleted helpers. | REQ-004 / AC-6 | Imports `_collect_server_tool_names` and `_validate_tools_response` at line 4 (checked in Step 3) | itself | Verified |
| `tools/test_taxonomy_baseline.txt` | Modify: remove the row of the deleted test module. | The row would name a missing file. | REQ-004 / AC-7 | Line 121 (checked in Step 3) | `tools/run_validation_gates.py` (gate) | Verified |
| `tools/check_docstrings_baseline.txt` | Modify: remove the row of the deleted module. | A stale baseline row fails the checker. | REQ-004 / AC-7 | Line 60; `tools/check_docstrings.py` fails on stale entries (checked in Step 3) | `tools/check_docstrings.py` (gate) | Verified |
| `registry/manifests/agent_api.yaml` | Modify: remove the `check_tool_definitions_runtime` entry. | The manifest lists a deleted symbol. | REQ-004 / AC-7 | Entry `file: scripts/agent/services/tool_validation.py` at line 1670 (checked in Step 3) | `tools/generate_reference_table.py --check` | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify: regenerate the guarded block. | It lists the deleted symbol. | REQ-004 / AC-7 | Row at line 244 (checked in Step 3) | `tools/generate_reference_table.py --check` | Verified |
| `docs/22_mcp/mcp_06_09_startup-validation-behavior-tool_definitions_strict.md` | Modify the canonical description to name the discovery methods, state the two comparisons and drop the runtime variant. | It names the removed functions. | REQ-002, REQ-003, REQ-004 / AC-7 | Lines 14, 17, 21-23 and 25 (checked in Step 3) | `tools/run_validation_gates.py` (gate) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/tool_routing_validation.py` | `validate_routing_against_live()` compares every key, including an empty list. | REQ-002 |
| `docs/10_adr/adr_02_01_004_environment-independent-mcp-startup-and-runtime-policy.md` | Severity rules that must stay. | REQ-003 |

## Acceptance Criteria
- `AC-1` (REQ-001): Startup discovery sends one `/v1/tools` request per enabled HTTP server.
- `AC-2` (REQ-002): One drifting server produces one drift finding.
- `AC-3` (REQ-002): A reachable server returning an empty tool list still produces a FATAL drift finding.
- `AC-4` (REQ-002): An unknown tool name on a rejected entry still produces a FATAL drift finding.
- `AC-5` (REQ-003): All fetched servers unreachable, or answering only with a rejected response or an unnamed entry, still produces the FATAL "cannot validate tool ownership" finding.
- `AC-6` (REQ-004): `rg` finds no `tool_validation` import in `scripts/` or `tests/`.
- `AC-7` (REQ-004): The reference-table check and the validation gates pass without rows for the deleted files.

## Tests
- `REQ-001`: assert `http.get.await_count` equals the number of enabled HTTP servers.
- `REQ-002`: empty list, rejected entry with an unknown name, one server drifting in both comparisons (one finding), all entries rejected with correct names (no new drift finding beyond the accepted comparison's current output).
- `REQ-003`: all unreachable; a single server with a non-object entry (FATAL as today); no enabled server (no finding).
- `REQ-004`: the deleted module's still-meaningful cases (invalid JSON, missing `tools`, disabled server) are already covered by `TestDiscoverAllUnreachableServers` and `TestDiscoverAllServerFilter`.

## Documentation Impact
Required: `docs/22_mcp/mcp_06_09_startup-validation-behavior-tool_definitions_strict.md` (canonical) and the regenerated `docs/23_agent/agent_14_reference-api-subpackages-generated.md`.

## Assumptions
- The issue's accepted edge holds: when every server is rejected only for `schema_version`, discovery now reports the total-unreachability FATAL, where the second path compared names.
- The separate 5.0 second timeout of the second fetch is dropped; the single fetch keeps `get_effective_health_timeout()`.
- Overlaps on `tools/test_taxonomy_baseline.txt`, `tools/check_docstrings_baseline.txt`, `registry/manifests/agent_api.yaml` and the generated agent docs with other plans are row-level and compatible.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/services/mcp_tool_discovery_fetch.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/mcp_tool_discovery.py` | Modify | Medium | 2 | High (98% single author) | not applicable (rsynced) |
| `tests/agent/services/test_mcp_tool_discovery.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/tool_validation.py` | Delete | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_repl_health.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_repl_health_malformed.py` | Delete | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `tools/test_taxonomy_baseline.txt` | Modify | Low | 5 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_docstrings_baseline.txt` | Modify | Low | 22 | High (100% single author) | not applicable (not rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low | 66 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low | 40 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_09_startup-validation-behavior-tool_definitions_strict.md` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |

## Design
- Fetch result: add a fourth element `body_names: list[str] | None`. `None` means the response was rejected, or some entry is not an object with a non-blank string name. This is the validity rule of the removed `_validate_tools_response()`, so a server with such an entry is still left out of the body comparison and still counts as unanswered for the total rule.
- The issue text says "the names found in an accepted response body (every entry that is an object with a non-empty string name)". Reading the list as all-or-nothing per server is the only reading that satisfies "Keep every current startup outcome"; a per-entry filter would turn some current non-FATAL or FATAL cases into the opposite. A rejected entry that has a name (schema-2.0 failure) is in the list, so AC-4 holds.
- Accepted-entry comparison: unchanged, only servers with at least one accepted entry. Comparing an empty accepted list would add a new FATAL for a server whose entries are all rejected.
- Merge: per server, concatenate both message lists without duplicates and emit `Live routing drift [{server}]: {messages}`.
- Total rule: keys of fetched servers with `body_names is None` are listed as `Unreachable servers` in the current message text. `DiscoveryResult.unreachable` is unchanged.
- Consumer scan (`_check_tool_definitions`): discovery, `tests/agent/test_repl_health.py`, `tests/agent/test_repl_health_malformed.py`, `tests/agent/services/test_mcp_tool_discovery.py` are target rows; `tests/agent/services/test_mcp_tool_discovery_posture_gate.py`, `tests/agent/services/test_runtime_tool_routing_integration.py`, `tests/integration/test_production_security_regression.py` are not affected: testmon lists them because they execute the module through discovery, and they patch no name of it.
- `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` names the module in a dated measurement: not affected: it records a past HEAD.
- Module size: `mcp_tool_discovery.py` is 18881 B, under the gate.
- Security: the request still carries `cfg.auth_headers()`; no gate is removed.

## Implementation steps
1. **Phase 1: Core Logic Implementation**
   - [ ] Change the fetch result (REQ-001; `scripts/agent/services/mcp_tool_discovery_fetch.py`)
   - [ ] Implement the merged comparison and the total rule, and remove the second path (REQ-002, REQ-003; `scripts/agent/services/mcp_tool_discovery.py`)
   - [ ] Add the cases and remove the monkeypatches (REQ-001 to REQ-003; `tests/agent/services/test_mcp_tool_discovery.py`)
2. **Phase 2: Removal**
   - [ ] Delete `scripts/agent/services/tool_validation.py` (REQ-004)
   - [ ] Remove the dependent tests (REQ-004; `tests/agent/test_repl_health.py`, `tests/agent/test_repl_health_malformed.py`)
   - [ ] Remove the baseline and manifest rows (REQ-004; `tools/test_taxonomy_baseline.txt`, `tools/check_docstrings_baseline.txt`, `registry/manifests/agent_api.yaml`)
3. **Phase 3: Documentation**
   - [ ] Run the reference table generator (REQ-004; `docs/23_agent/agent_14_reference-api-subpackages-generated.md`)
   - [ ] Update the canonical description (REQ-004; `docs/22_mcp/mcp_06_09_startup-validation-behavior-tool_definitions_strict.md`)
4. **Phase 4: Deployment & Verification**
   - [ ] Run the validation plan (REQ-001 to REQ-004)
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push (user decision)

### Release units
**Unit**: single discovery path | **Phases**: 1, 2 | **Reason**: phase 1 removes the only production caller, and the module and its tests are dead until phase 2 lands.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/services/test_mcp_tool_discovery.py`, `tests/agent/test_repl_health.py` | Unit | `uv run pytest tests/agent/services/test_mcp_tool_discovery.py tests/agent/test_repl_health.py` | All pass | Pass (170 passed with `tests/agent/test_repl_health_malformed.py`) |
| Generated docs | Check | `uv run python tools/generate_reference_table.py --check` | No drift | Not run at plan time; run after regeneration |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A severity changes for a startup case → **Mitigation**: keep the two comparison rules separate as in Design and add the listed cases
- **Risk**: A doc path check flags the dated logger inventory → **Mitigation**: if a gate reports it, add the file as a fallout amendment

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Return body names and compare them in discovery | Completed | — | 20261223-153224 |  |
| 2 | Delete the old module, its tests and list rows | Completed | — | 20261223-153224 |  |
| 3 | Regenerate and update docs | Completed | — | 20261223-153224 |  |
| 4 | Verify and hand off deployment | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-094309_01_scripts_agent_services_mcp_tool_discovery_fetch.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-094309_02_scripts_agent_services_mcp_tool_discovery.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-094309_03_tests_agent_services_test_mcp_tool_discovery.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-094309_04_scripts_agent_services_tool_validation.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-094309_05_tests_agent_test_repl_health.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-094309_06_tests_agent_test_repl_health_malformed.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-094309_07_tools_test_taxonomy_baseline.txt.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-094309_08_tools_check_docstrings_baseline.txt.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-094309_09_registry_manifests_agent_api.yaml.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-094309_10_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-094309_11_docs_22_mcp_mcp_06_09_startup-validation-behavior-tool_definitions_strict.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003811_mcpcallref003_single-discovery-tools-fetch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-015743
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/services/mcp_tool_discovery_fetch.py`, `scripts/agent/services/mcp_tool_discovery.py`, `tests/agent/services/test_mcp_tool_discovery.py`, `scripts/agent/services/tool_validation.py`, `tests/agent/test_repl_health.py`, `tests/agent/test_repl_health_malformed.py`, `tools/test_taxonomy_baseline.txt`, `tools/check_docstrings_baseline.txt`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `docs/22_mcp/mcp_06_09_startup-validation-behavior-tool_definitions_strict.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: return body names | `scripts/agent/services/mcp_tool_discovery_fetch.py` | 1 | AC-3, AC-4 | `tests/agent/services/test_mcp_tool_discovery.py` | Explicit in issue |
| REQ-002 | Implementation Intent: compare both | `scripts/agent/services/mcp_tool_discovery.py` | 1 | AC-1, AC-2, AC-3, AC-4, AC-5 | `tests/agent/services/test_mcp_tool_discovery.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes: total rule | `scripts/agent/services/mcp_tool_discovery.py` | 1 | AC-1, AC-2, AC-3, AC-4, AC-5 | `tests/agent/services/test_mcp_tool_discovery.py` | Explicit in issue |
| REQ-004 | Required Changes: delete module | `scripts/agent/services/mcp_tool_discovery.py` | 1 | AC-1, AC-2, AC-3, AC-4, AC-5 | `tests/agent/services/test_mcp_tool_discovery.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes: return body names | `tests/agent/services/test_mcp_tool_discovery.py` | 1 | AC-1, AC-2, AC-3, AC-4, AC-5 | `tests/agent/services/test_mcp_tool_discovery.py` | Explicit in issue |
| REQ-002 | Implementation Intent: compare both | `tests/agent/services/test_mcp_tool_discovery.py` | 1 | AC-1, AC-2, AC-3, AC-4, AC-5 | `tests/agent/services/test_mcp_tool_discovery.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes: total rule | `tests/agent/services/test_mcp_tool_discovery.py` | 1 | AC-1, AC-2, AC-3, AC-4, AC-5 | `tests/agent/services/test_mcp_tool_discovery.py` | Explicit in issue |
| REQ-004 | Required Changes: delete module | `scripts/agent/services/tool_validation.py` | 2 | AC-6 | `tests/agent/services/test_mcp_tool_discovery.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes: delete module | `tests/agent/test_repl_health.py` | 2 | AC-6 | `tests/agent/test_repl_health.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes: delete module | `tests/agent/test_repl_health_malformed.py` | 2 | AC-6 | `tests/agent/test_repl_health_malformed.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes: delete module | `tools/test_taxonomy_baseline.txt` | 2 | AC-7 | rg and gates | Confirmed by repository evidence |
| REQ-004 | Required Changes: delete module | `tools/check_docstrings_baseline.txt` | 2 | AC-7 | rg and gates | Confirmed by repository evidence |
| REQ-004 | Required Changes: delete module | `registry/manifests/agent_api.yaml` | 2 | AC-7 | rg and gates | Confirmed by repository evidence |
| REQ-004 | Required Changes: delete module | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 3 | AC-7 | rg and gates | Confirmed by repository evidence |
| REQ-002 | Implementation Intent: compare both | `docs/22_mcp/mcp_06_09_startup-validation-behavior-tool_definitions_strict.md` | 3 | AC-7 | Single-finding test | Confirmed by repository evidence |
| REQ-003 | Required Changes: total rule | `docs/22_mcp/mcp_06_09_startup-validation-behavior-tool_definitions_strict.md` | 3 | AC-7 | Unreachability tests | Explicit in issue |
| REQ-004 | Required Changes: delete module | `docs/22_mcp/mcp_06_09_startup-validation-behavior-tool_definitions_strict.md` | 3 | AC-7 | rg and gates | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-094309 -->
