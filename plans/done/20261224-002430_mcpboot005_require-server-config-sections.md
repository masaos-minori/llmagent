## Goal
- An MCP server refuses to start without its own config file or a server key.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Behavior changes not named in the requirements; every other file.
- **Dependencies**: Implement after mcpboot006, which edits the same source and test file.

## Background
- Real server modules load the same file at import and fail there; the fallback is commented as serving test fixtures.

## Problem
A production code path exists only for test doubles.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Let `ConfigMissingError` propagate from `run_http` and require `server_key`, matching ADR-002's no-fallback rule.

## Requirements
- `REQ-001`: A missing own config file stops `run_http` with `ConfigMissingError` before the store opens.
- `REQ-002`: An empty `server_key` stops `run_http` with `ConfigIsolationError`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/server.py` | Modify: remove the `ConfigMissingError` catch and both warning branches, and raise for an empty `server_key` after the own-config-file check. | Fallbacks exist only for test doubles. | REQ-001, REQ-002; AC-1, AC-2 | events dedup_bootstrap_missing_config, audit_client_bootstrap_missing_server_key (checked in Step 2) | `tests/mcp_servers/test_config_isolation_fail_closed.py`, `tests/mcp_servers/test_mcp_server_base.py` | Verified |
| `tests/mcp_servers/test_mcp_server_base.py` | Modify: give the fixture servers a `server_key` and a patched or written own config with a `[dedup]` table. | They rely on the fallback. | REQ-001, REQ-002; AC-1, AC-2 | _SimpleServer, _LoopbackV6Server, TestStartupOverride servers (checked in Step 2) | `tests/mcp_servers/test_mcp_server_base.py` | Verified |
| `tests/mcp_servers/test_config_isolation_fail_closed.py` | Modify: turn the missing-file warning test into a fail-closed test, add an empty-key test, and give the probe server a key. | Old behavior is asserted. | REQ-001, REQ-002; AC-1, AC-2 | test_truthy_own_config_file_missing_warns_and_continues (checked in Step 2) | `tests/mcp_servers/test_config_isolation_fail_closed.py` | Verified |
| `tests/mcp_servers/test_posture_gate_start_path.py` | Modify: give the `_NoGate` server a key and a patched config load so it still reaches the gate. | Config load precedes the gate. | REQ-001, REQ-002; AC-1, AC-2 | test_module_without_a_gate_fails_closed (checked in Step 2) | `tests/mcp_servers/test_posture_gate_start_path.py` | Verified |
| `tests/mcp_servers/test_server_key_declaration.py` | Modify: update the module docstring that names the warning branch. | Stale text. | REQ-002; AC-2 | docstring audit_client_bootstrap_missing_server_key (checked in Step 2) | `tests/mcp_servers/test_server_key_declaration.py` | Verified |
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Modify: state that a missing own config file refuses startup. | The text describes warn-and-continue. | REQ-001; AC-1 | 'warns and continues' sentence (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Prohibits fallback for a missing config file | REQ-001 |
| `tests/mcp_servers/conftest.py` | Shared bootstrap emulation | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A test with a missing own config sees `ConfigMissingError` and uvicorn is not reached.
- `AC-2` (`REQ-002`): A test with an empty key sees `ConfigIsolationError` and uvicorn is not reached.

## Tests
- `tests/mcp_servers/test_mcp_server_base.py`
- `tests/mcp_servers/test_config_isolation_fail_closed.py`
- `tests/mcp_servers/test_posture_gate_start_path.py`
- `tests/mcp_servers/test_server_key_declaration.py`
- `tests/mcp_servers/test_config_isolation_import.py`

## Documentation Impact
`mcp_06_01` startup outcome.

## Assumptions
- Every shipped server has its config file and a key (locked by `test_server_key_declaration.py`).
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/server.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/test_mcp_server_base.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/test_config_isolation_fail_closed.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/test_posture_gate_start_path.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/test_server_key_declaration.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Keep the check order: loopback, own-config name, own-config load, server key, posture gate, dedup.

## Implementation steps
1. **Phase 1: Code, tests, and generated data**
   - [ ] Apply the source, test, tool, and generated-reference rows. (REQ-001, REQ-002; `scripts/mcp_servers/server.py`, `tests/mcp_servers/test_mcp_server_base.py`, `tests/mcp_servers/test_config_isolation_fail_closed.py`, `tests/mcp_servers/test_posture_gate_start_path.py`, `tests/mcp_servers/test_server_key_declaration.py`)
2. **Phase 2: Documentation**
   - [ ] Apply the documentation rows. (REQ-001; `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Changed modules | Unit/Integration | `uv run pytest tests/mcp_servers/test_mcp_server_base.py tests/mcp_servers/test_config_isolation_fail_closed.py tests/mcp_servers/test_posture_gate_start_path.py tests/mcp_servers/test_server_key_declaration.py tests/mcp_servers/test_config_isolation_import.py` | All pass | Not run at plan time |
| Repository | Regression | `uv run pytest` | No new failure | Not run at plan time |
| scripts, tests | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | No new finding, all contracts kept | Not run at plan time |
| docs, tools, manifests | Gate | `uv run python tools/run_validation_gates.py` | All selected gates pass | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A development launch without a config file now fails → **Mitigation**: Intended; the message names the file

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and generated data | Completed | — | 20261224-022049 |  |
| 2 | Documentation | Completed | — | 20261224-022049 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004114_01_scripts_mcp_servers_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004114_04_tests_mcp_servers_test_posture_gate_start_path.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004114_05_tests_mcp_servers_test_server_key_declaration.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004114_06_docs_22_mcp_mcp_06_01_configuration-file-inventory.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-235345_mcpboot005_require-server-config-sections.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-002430
- **Evidence revision**: 25ba11b7aa566557f84eba6a9a532a95ba7d2eb2
- **Related target files**: `scripts/mcp_servers/server.py`, `tests/mcp_servers/test_mcp_server_base.py`, `tests/mcp_servers/test_config_isolation_fail_closed.py`, `tests/mcp_servers/test_posture_gate_start_path.py`, `tests/mcp_servers/test_server_key_declaration.py`, `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/server.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_config_isolation_fail_closed.py`, `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/mcp_servers/server.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_config_isolation_fail_closed.py`, `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/test_mcp_server_base.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/test_mcp_server_base.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/test_config_isolation_fail_closed.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_config_isolation_fail_closed.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/test_config_isolation_fail_closed.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_config_isolation_fail_closed.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/test_posture_gate_start_path.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_posture_gate_start_path.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/test_posture_gate_start_path.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_posture_gate_start_path.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/test_server_key_declaration.py` | 1 | AC-2 | `tests/mcp_servers/test_server_key_declaration.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | 2 | AC-1 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004114 -->
