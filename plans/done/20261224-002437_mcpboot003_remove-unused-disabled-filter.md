## Goal
- `/v1/tools` has no `disabled_code` filter.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Behavior changes not named in the requirements; every other file.
- **Dependencies**: Implement after mcpboot006 and mcpboot005, which also edit `scripts/mcp_servers/server.py`.

## Background
- `rg -n disabled_code scripts/agent scripts/shared config deploy` finds no client use.

## Problem
Unused API parameter in every server.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the parameter from the response builder and every handler; keep `include_disabled`.

## Requirements
- `REQ-001`: `build_tools_response` and every `/v1/tools` handler accept `include_disabled` only.
- `REQ-002`: The endpoint documents describe no `disabled_code` parameter.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/server.py` | Modify: remove `disabled_code` and its filter from `build_tools_response`. | No client uses it. | REQ-001; AC-1 | rg disabled_code scripts/agent scripts/shared config deploy: none (checked in Step 2) | `tests/mcp_servers/git/test_tools_endpoint.py` | Verified |
| `scripts/mcp_servers/shell/shell_server.py` | Modify: remove the `disabled_code` query parameter from the `/v1/tools` handler. | The builder no longer takes it. | REQ-001; AC-1 | list_tools handler (checked in Step 2) | `tests/mcp_servers/shell/test_shell_health_posture.py` | Verified |
| `scripts/mcp_servers/mdq/mdq_server.py` | Modify: remove the `disabled_code` query parameter from the `/v1/tools` handler. | The builder no longer takes it. | REQ-001; AC-1 | list_tools handler (checked in Step 2) | `tests/mcp_servers/mdq/test_mdq_routing.py` | Verified |
| `scripts/mcp_servers/web_search/web_search_server.py` | Modify: remove the `disabled_code` query parameter from the `/v1/tools` handler. | The builder no longer takes it. | REQ-001; AC-1 | list_tools handler (checked in Step 2) | `tests/mcp_servers/web_search/test_web_search_server.py` | Verified |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify: remove the `disabled_code` query parameter from the `/v1/tools` handler. | The builder no longer takes it. | REQ-001; AC-1 | list_tools handler (checked in Step 2) | `tests/mcp_servers/cicd/test_cicd_health_posture.py` | Verified |
| `scripts/mcp_servers/git/git_server.py` | Modify: remove the `disabled_code` query parameter from the `/v1/tools` handler. | The builder no longer takes it. | REQ-001; AC-1 | list_tools handler (checked in Step 2) | `tests/mcp_servers/git/test_tools_endpoint.py` | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify: remove the `disabled_code` query parameter from the `/v1/tools` handler. | The builder no longer takes it. | REQ-001; AC-1 | list_tools handler (checked in Step 2) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Verified |
| `scripts/mcp_servers/file/read_server.py` | Modify: remove the `disabled_code` query parameter from the `/v1/tools` handler. | The builder no longer takes it. | REQ-001; AC-1 | list_tools handler (checked in Step 2) | `tests/mcp_servers/git/test_tools_endpoint.py` | Verified |
| `scripts/mcp_servers/file/write_server.py` | Modify: remove the `disabled_code` query parameter from the `/v1/tools` handler. | The builder no longer takes it. | REQ-001; AC-1 | list_tools handler (checked in Step 2) | `tests/mcp_servers/git/test_tools_endpoint.py` | Verified |
| `scripts/mcp_servers/file/delete_server.py` | Modify: remove the `disabled_code` query parameter from the `/v1/tools` handler. | The builder no longer takes it. | REQ-001; AC-1 | list_tools handler (checked in Step 2) | `tests/mcp_servers/git/test_tools_endpoint.py` | Verified |
| `scripts/mcp_servers/github/github_server.py` | Modify: remove the `disabled_code` query parameter from the `/v1/tools` handler. | The builder no longer takes it. | REQ-001; AC-1 | list_tools handler (checked in Step 2) | `tests/mcp_servers/github/test_github_server_endpoints.py` | Verified |
| `tests/mcp_servers/mdq/test_mdq_routing.py` | Modify: delete the `disabled_code` filter test. | Removed feature. | REQ-001; AC-1 | test_disabled_code_matches_all_tools_when_disabled (checked in Step 2) | `tests/mcp_servers/mdq/test_mdq_routing.py` | Verified |
| `tests/mcp_servers/web_search/test_web_search_server.py` | Modify: delete the `disabled_code` filter test. | Removed feature. | REQ-001; AC-1 | test_disabled_code_matches_browser_fetch_when_domains_empty (checked in Step 2) | `tests/mcp_servers/web_search/test_web_search_server.py` | Verified |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Modify: delete the `disabled_code` filter test. | Removed feature. | REQ-001; AC-1 | test_disabled_code_filters_to_matching_tools (checked in Step 2) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Verified |
| `tests/mcp_servers/git/test_tools_endpoint.py` | Modify: delete the file and git `disabled_code` tests and fix the comment. | Removed feature. | REQ-001; AC-1 | test_file_server_disabled_code_filters_to_matching_tools, test_git_disabled_code_filters_to_matching_tools (checked in Step 2) | `tests/mcp_servers/git/test_tools_endpoint.py` | Verified |
| `tests/mcp_servers/github/test_github_server_endpoints.py` | Modify: delete the `disabled_code` filter test. | Removed feature. | REQ-001; AC-1 | test_disabled_code_matches_all_tools_without_token (checked in Step 2) | `tests/mcp_servers/github/test_github_server_endpoints.py` | Verified |
| `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` | Modify: describe `include_disabled` only. | Parameter removed. | REQ-002; AC-2 | GET /v1/tools sentence (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` | Modify: retitle the section to `include_disabled` and remove the `disabled_code` contract text. | Parameter removed. | REQ-002; AC-2 | section include_disabled and disabled_code (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/22_mcp/mcp_06_11_new-tool-registration-procedure.md` | Modify: remove `disabled_code` from the parameter reference. | Parameter removed. | REQ-002; AC-2 | query parameters sentence (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/server.py` | Response builder | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n 'disabled_code' scripts tests` finds nothing and the endpoint tests pass.
- `AC-2` (`REQ-002`): `rg -n 'disabled_code' docs/22_mcp` finds nothing.

## Tests
- `tests/mcp_servers/git/test_tools_endpoint.py`
- `tests/mcp_servers/mdq/test_mdq_routing.py`
- `tests/mcp_servers/web_search/test_web_search_server.py`
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`
- `tests/mcp_servers/github/test_github_server_endpoints.py`

## Documentation Impact
Three `docs/22_mcp/` pages.

## Assumptions
- No external client relies on the filter.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/server.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/shell/shell_server.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/mdq/mdq_server.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/web_search/web_search_server.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/git/git_server.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/file/read_server.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/file/write_server.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/file/delete_server.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/github/github_server.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/mdq/test_mdq_routing.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/web_search/test_web_search_server.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/git/test_tools_endpoint.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/github/test_github_server_endpoints.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/22_mcp/mcp_06_11_new-tool-registration-procedure.md` | Modify | Low | N/A | N/A | not applicable |

## Design
FastAPI ignores an unknown query parameter, so a stale caller receives the unfiltered list.

## Implementation steps
1. **Phase 1: Code, tests, and generated data**
   - [ ] Apply the source, test, tool, and generated-reference rows. (REQ-001; `scripts/mcp_servers/server.py`, `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/web_search/web_search_server.py`, `scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/github/github_server.py`, `tests/mcp_servers/mdq/test_mdq_routing.py`, `tests/mcp_servers/web_search/test_web_search_server.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`, `tests/mcp_servers/git/test_tools_endpoint.py`, `tests/mcp_servers/github/test_github_server_endpoints.py`)
2. **Phase 2: Documentation**
   - [ ] Apply the documentation rows. (REQ-002; `docs/22_mcp/mcp_02_01_endpoints-and-transport.md`, `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md`, `docs/22_mcp/mcp_06_11_new-tool-registration-procedure.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Changed modules | Unit/Integration | `uv run pytest tests/mcp_servers/mdq/test_mdq_routing.py tests/mcp_servers/web_search/test_web_search_server.py tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py tests/mcp_servers/git/test_tools_endpoint.py tests/mcp_servers/github/test_github_server_endpoints.py` | All pass | Not run at plan time |
| Repository | Regression | `uv run pytest` | No new failure | Not run at plan time |
| scripts, tests | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | No new finding, all contracts kept | Not run at plan time |
| docs, tools, manifests | Gate | `uv run python tools/run_validation_gates.py` | All selected gates pass | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: An external script passes the parameter → **Mitigation**: It gets the superset; documented removal

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and generated data | Completed | — | 20261224-021730 |  |
| 2 | Documentation | Completed | — | 20261224-021730 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004131_01_scripts_mcp_servers_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004131_02_scripts_mcp_servers_shell_shell_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004131_03_scripts_mcp_servers_mdq_mdq_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004131_04_scripts_mcp_servers_web_search_web_search_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004131_05_scripts_mcp_servers_cicd_cicd_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004131_06_scripts_mcp_servers_git_git_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004131_07_scripts_mcp_servers_rag_pipeline_rag_pipeline_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004131_08_scripts_mcp_servers_file_read_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004131_09_scripts_mcp_servers_file_write_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004131_10_scripts_mcp_servers_file_delete_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004131_11_scripts_mcp_servers_github_github_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004131_15_tests_mcp_servers_git_test_tools_endpoint.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004131_17_docs_22_mcp_mcp_02_01_endpoints-and-transport.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004131_18_docs_22_mcp_mcp_03_06_tool-runtime-availability-metadata.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004131_19_docs_22_mcp_mcp_06_11_new-tool-registration-procedure.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-235343_mcpboot003_remove-unused-disabled-filter.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-002437
- **Evidence revision**: 25ba11b7aa566557f84eba6a9a532a95ba7d2eb2
- **Related target files**: `scripts/mcp_servers/server.py`, `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/web_search/web_search_server.py`, `scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/github/github_server.py`, `tests/mcp_servers/mdq/test_mdq_routing.py`, `tests/mcp_servers/web_search/test_web_search_server.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`, `tests/mcp_servers/git/test_tools_endpoint.py`, `tests/mcp_servers/github/test_github_server_endpoints.py`, `docs/22_mcp/mcp_02_01_endpoints-and-transport.md`, `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md`, `docs/22_mcp/mcp_06_11_new-tool-registration-procedure.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/server.py` | 1 | AC-1 | `tests/mcp_servers/git/test_tools_endpoint.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/shell/shell_server.py` | 1 | AC-1 | `tests/mcp_servers/shell/test_shell_health_posture.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/mdq_server.py` | 1 | AC-1 | `tests/mcp_servers/mdq/test_mdq_routing.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/web_search/web_search_server.py` | 1 | AC-1 | `tests/mcp_servers/web_search/test_web_search_server.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/cicd/cicd_server.py` | 1 | AC-1 | `tests/mcp_servers/cicd/test_cicd_health_posture.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/git/git_server.py` | 1 | AC-1 | `tests/mcp_servers/git/test_tools_endpoint.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | 1 | AC-1 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/file/read_server.py` | 1 | AC-1 | `tests/mcp_servers/git/test_tools_endpoint.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/file/write_server.py` | 1 | AC-1 | `tests/mcp_servers/git/test_tools_endpoint.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/file/delete_server.py` | 1 | AC-1 | `tests/mcp_servers/git/test_tools_endpoint.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/github/github_server.py` | 1 | AC-1 | `tests/mcp_servers/github/test_github_server_endpoints.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/mdq/test_mdq_routing.py` | 1 | AC-1 | `tests/mcp_servers/mdq/test_mdq_routing.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/web_search/test_web_search_server.py` | 1 | AC-1 | `tests/mcp_servers/web_search/test_web_search_server.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | 1 | AC-1 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/git/test_tools_endpoint.py` | 1 | AC-1 | `tests/mcp_servers/git/test_tools_endpoint.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/github/test_github_server_endpoints.py` | 1 | AC-1 | `tests/mcp_servers/github/test_github_server_endpoints.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/22_mcp/mcp_06_11_new-tool-registration-procedure.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004131 -->
