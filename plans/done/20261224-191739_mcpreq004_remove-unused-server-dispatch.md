## Goal
- `MCPServer` carries no dispatch method that the HTTP path never calls.

## Priority
Low

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: `dispatch_tool()`, the dedup gate, and the `call_tool` handlers.
- **Dependencies**: N/A: none

## Background
Each server class overrides `MCPServer.dispatch()`, but the HTTP handlers call module-level helpers directly.

## Problem
The method and its ten overrides have no production caller, and authoring documents still tell authors to override it.

## Reason for Change
The owner asked to delete unneeded and backward-compatibility-only code and to merge small files.

## Implementation Intent
Delete the method and overrides, repoint tests to the helpers, and fix the guidance.

## Requirements
- `REQ-001`: No class under `scripts/mcp_servers/` defines `dispatch()`.
- `REQ-002`: Tests exercise the module-level helpers instead.
- `REQ-003`: Authoring guidance no longer requires `dispatch()`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/server.py` | Delete `MCPServer.dispatch()` | No production caller | REQ-001 | `async def dispatch(` raising `NotImplementedError` (checked in Step 3) | `tests/mcp_servers/test_mcp_server_base.py` | Verified |
| `scripts/mcp_servers/shell/shell_server.py` | Delete the `dispatch()` override | No production caller | REQ-001 | `async def dispatch(` delegates to a module-level helper (checked in Step 3) | `tests/mcp_servers/test_mcp_server_base.py` | Verified |
| `scripts/mcp_servers/mdq/mdq_server.py` | Delete the `dispatch()` override | No production caller | REQ-001 | `async def dispatch(` delegates to a module-level helper (checked in Step 3) | `tests/mcp_servers/test_mcp_server_base.py` | Verified |
| `scripts/mcp_servers/web_search/web_search_server.py` | Delete the `dispatch()` override | No production caller | REQ-001 | `async def dispatch(` delegates to a module-level helper (checked in Step 3) | `tests/mcp_servers/test_mcp_server_base.py` | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Delete the `dispatch()` override | No production caller | REQ-001 | `async def dispatch(` delegates to a module-level helper (checked in Step 3) | `tests/mcp_servers/test_mcp_server_base.py` | Verified |
| `scripts/mcp_servers/cicd/cicd_server.py` | Delete the `dispatch()` override | No production caller | REQ-001 | `async def dispatch(` delegates to a module-level helper (checked in Step 3) | `tests/mcp_servers/test_mcp_server_base.py` | Verified |
| `scripts/mcp_servers/git/git_server.py` | Delete the `dispatch()` override | No production caller | REQ-001 | `async def dispatch(` delegates to a module-level helper (checked in Step 3) | `tests/mcp_servers/test_mcp_server_base.py` | Verified |
| `scripts/mcp_servers/github/github_server.py` | Delete the `dispatch()` override | No production caller | REQ-001 | `async def dispatch(` delegates to a module-level helper (checked in Step 3) | `tests/mcp_servers/test_mcp_server_base.py` | Verified |
| `scripts/mcp_servers/file/read_server.py` | Delete the `dispatch()` override | No production caller | REQ-001 | `async def dispatch(` delegates to a module-level helper (checked in Step 3) | `tests/mcp_servers/test_mcp_server_base.py` | Verified |
| `scripts/mcp_servers/file/write_server.py` | Delete the `dispatch()` override | No production caller | REQ-001 | `async def dispatch(` delegates to a module-level helper (checked in Step 3) | `tests/mcp_servers/test_mcp_server_base.py` | Verified |
| `scripts/mcp_servers/file/delete_server.py` | Delete the `dispatch()` override | No production caller | REQ-001 | `async def dispatch(` delegates to a module-level helper (checked in Step 3) | `tests/mcp_servers/test_mcp_server_base.py` | Verified |
| `tests/mcp_servers/test_mcp_server_base.py` | Modify tests that call `dispatch()` | It pins the removed base contract | REQ-002 | calls `.dispatch(` on a server (checked in Step 3) | `itself` | Verified |
| `tests/mcp_servers/test_mdq_audit.py` | Modify tests that call `dispatch()` | It asserts the base contract | REQ-002 | calls `.dispatch(` on a server (checked in Step 3) | `itself` | Verified |
| `tests/mcp_servers/mdq/test_mdq_routing.py` | Modify tests that call `dispatch()` | It asserts the method exists | REQ-002 | calls `.dispatch(` on a server (checked in Step 3) | `itself` | Verified |
| `tests/mcp_servers/shell/test_shell_server_endpoints.py` | Modify tests that call `dispatch()` | It calls the override | REQ-002 | calls `.dispatch(` on a server (checked in Step 3) | `itself` | Verified |
| `tests/mcp_servers/cicd/test_cicd_server_endpoints.py` | Modify tests that call `dispatch()` | It calls the override | REQ-002 | calls `.dispatch(` on a server (checked in Step 3) | `itself` | Verified |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Modify tests that call `dispatch()` | It calls the override | REQ-002 | calls `.dispatch(` on a server (checked in Step 3) | `itself` | Verified |
| `tests/mcp_servers/github/test_github_server_endpoints.py` | Modify tests that call `dispatch()` | It calls the override | REQ-002 | calls `.dispatch(` on a server (checked in Step 3) | `itself` | Verified |
| `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md` | Modify the new-server summary | It requires overriding `dispatch()` | REQ-003 | `overrides `dispatch()`` (checked in Step 3) | N/A | Verified |
| `docs/22_mcp/mcp_06_11_new-tool-registration-procedure.md` | Modify step 1 of the procedure table | It names `dispatch()` | REQ-003 | `Implement the `dispatch()` handler` (checked in Step 3) | N/A | Verified |
| `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | Modify the checklist item | It names `dispatch()` | REQ-003 | `override `dispatch()`` (checked in Step 3) | N/A | Verified |
| `skills/mcp-server-add/workflow.md` | Modify the check table row | It requires the override | REQ-003 | `and overrides `dispatch()`` (checked in Step 3) | N/A | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/dispatch.py` | Shared dispatch helper | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n 'def dispatch\(' scripts/mcp_servers` finds nothing.
- `AC-2` (`REQ-002`): MCP server and integration tests pass.
- `AC-3` (`REQ-003`): `rg -n 'dispatch\(\)' docs/22_mcp skills/mcp-server-add` finds nothing.

## Tests
- `REQ-001`: HTTP-level and helper-level server tests stay green.
- `REQ-002`: Tests that only pin the removed base contract are deleted.
- `REQ-003`: Validation gates pass for documents.

## Documentation Impact
Update `mcp_03_05`, `mcp_06_11`, `mcp_06_12`, and the `mcp-server-add` skill.

## Assumptions
- No supported external code subclasses `MCPServer`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/server.py` | Delete | Medium | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/shell/shell_server.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/mdq/mdq_server.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/web_search/web_search_server.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/cicd/cicd_server.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/git/git_server.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/github/github_server.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/file/read_server.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/file/write_server.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/file/delete_server.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `tests/mcp_servers/test_mcp_server_base.py` | Modify | Low | N/A | N/A | None |
| `tests/mcp_servers/test_mdq_audit.py` | Modify | Low | N/A | N/A | None |
| `tests/mcp_servers/mdq/test_mdq_routing.py` | Modify | Low | N/A | N/A | None |
| `tests/mcp_servers/shell/test_shell_server_endpoints.py` | Modify | Low | N/A | N/A | None |
| `tests/mcp_servers/cicd/test_cicd_server_endpoints.py` | Modify | Low | N/A | N/A | None |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Modify | Low | N/A | N/A | None |
| `tests/mcp_servers/github/test_github_server_endpoints.py` | Modify | Low | N/A | N/A | None |
| `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md` | Modify | Low | N/A | N/A | None |
| `docs/22_mcp/mcp_06_11_new-tool-registration-procedure.md` | Modify | Low | N/A | N/A | None |
| `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | Modify | Low | N/A | N/A | None |
| `skills/mcp-server-add/workflow.md` | Modify | Low | N/A | N/A | None |

## Design
`rg -n '\.dispatch\(' scripts` matches only the agent command registry. Test stub classes that define `dispatch` become unused extra methods and are removed where they exist only for that contract.

## Implementation steps
1. **Phase 1: Production**
   - [ ] Delete `MCPServer.dispatch()` (`scripts/mcp_servers/server.py`; REQ-001)
   - [ ] Delete the `dispatch()` override (`scripts/mcp_servers/shell/shell_server.py`; REQ-001)
   - [ ] Delete the `dispatch()` override (`scripts/mcp_servers/mdq/mdq_server.py`; REQ-001)
   - [ ] Delete the `dispatch()` override (`scripts/mcp_servers/web_search/web_search_server.py`; REQ-001)
   - [ ] Delete the `dispatch()` override (`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`; REQ-001)
   - [ ] Delete the `dispatch()` override (`scripts/mcp_servers/cicd/cicd_server.py`; REQ-001)
   - [ ] Delete the `dispatch()` override (`scripts/mcp_servers/git/git_server.py`; REQ-001)
   - [ ] Delete the `dispatch()` override (`scripts/mcp_servers/github/github_server.py`; REQ-001)
   - [ ] Delete the `dispatch()` override (`scripts/mcp_servers/file/read_server.py`; REQ-001)
   - [ ] Delete the `dispatch()` override (`scripts/mcp_servers/file/write_server.py`; REQ-001)
   - [ ] Delete the `dispatch()` override (`scripts/mcp_servers/file/delete_server.py`; REQ-001)
2. **Phase 2: Tests**
   - [ ] Modify tests that call `dispatch()` (`tests/mcp_servers/test_mcp_server_base.py`; REQ-002)
   - [ ] Modify tests that call `dispatch()` (`tests/mcp_servers/test_mdq_audit.py`; REQ-002)
   - [ ] Modify tests that call `dispatch()` (`tests/mcp_servers/mdq/test_mdq_routing.py`; REQ-002)
   - [ ] Modify tests that call `dispatch()` (`tests/mcp_servers/shell/test_shell_server_endpoints.py`; REQ-002)
   - [ ] Modify tests that call `dispatch()` (`tests/mcp_servers/cicd/test_cicd_server_endpoints.py`; REQ-002)
   - [ ] Modify tests that call `dispatch()` (`tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`; REQ-002)
   - [ ] Modify tests that call `dispatch()` (`tests/mcp_servers/github/test_github_server_endpoints.py`; REQ-002)
3. **Phase 3: Documents**
   - [ ] Modify the new-server summary (`docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md`; REQ-003)
   - [ ] Modify step 1 of the procedure table (`docs/22_mcp/mcp_06_11_new-tool-registration-procedure.md`; REQ-003)
   - [ ] Modify the checklist item (`docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`; REQ-003)
   - [ ] Modify the check table row (`skills/mcp-server-add/workflow.md`; REQ-003)
4. **Phase 4: Deployment and verification**
   - [ ] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
**Unit**: dispatch-removal | **Phases**: 1, 2 | **Reason**: tests call the removed method

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests/mcp_servers tests/integration -q` | No new failure | Passing at HEAD before the change |
| Static gates | Static | `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No finding | Clean at HEAD 323f8ae1e |
| Coverage of changed lines | Unit | `rules/toolchain.md` section 7 (`diff-cover`) | Meets that section's threshold | Recorded at the full-suite run |

## Risks
- **Risk**: A server's `dispatch()` adds mapping that `call_tool` lacks → **Mitigation**: compare each override with its `call_tool` path before deleting it; the mdq override only copies fields.
- **Risk**: Overlap with `mcpsrv001`, `mcpsrv002`, `mcpsrv004` → **Mitigation**: the edits delete whole methods; those plans re-read the files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Production | Pending | — | — | |
| 2 | Tests | Pending | — | — | |
| 3 | Documents | Pending | — | — | |
| 4 | Deployment and verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-192222_01_scripts_mcp_servers_server.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192222_02_scripts_mcp_servers_shell_shell_server.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192222_03_scripts_mcp_servers_mdq_mdq_server.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192222_04_scripts_mcp_servers_web_search_web_search_server.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192222_05_scripts_mcp_servers_rag_pipeline_rag_pipeline_server.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192222_06_scripts_mcp_servers_cicd_cicd_server.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192222_07_scripts_mcp_servers_git_git_server.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192222_08_scripts_mcp_servers_github_github_server.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192222_09_scripts_mcp_servers_file_read_server.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192222_10_scripts_mcp_servers_file_write_server.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192222_11_scripts_mcp_servers_file_delete_server.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192222_12_tests_mcp_servers_test_mcp_server_base.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192222_13_tests_mcp_servers_test_mdq_audit.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192222_14_tests_mcp_servers_mdq_test_mdq_routing.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192222_15_tests_mcp_servers_shell_test_shell_server_endpoints.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192222_16_tests_mcp_servers_cicd_test_cicd_server_endpoints.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192222_17_tests_mcp_servers_rag_pipeline_test_rag_pipeline_server_endpoints.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192222_18_tests_mcp_servers_github_test_github_server_endpoints.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192222_19_docs_22_mcp_mcp_03_05_lifecycle-and-new-server.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261224-192222_20_docs_22_mcp_mcp_06_11_new-tool-registration-procedure.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261224-192222_21_docs_22_mcp_mcp_06_12_new-mcp-server-addition-checklist.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261224-192222_22_skills_mcp-server-add_workflow.md.md | 3 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-191431_mcpreq004_remove-unused-server-dispatch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-191739
- **Evidence revision**: 323f8ae1e8c93ec1cc4835c646ddbca96e0d64cf
- **Related target files**: `scripts/mcp_servers/server.py`, `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/web_search/web_search_server.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py`, `tests/mcp_servers/test_mcp_server_base.py`, `tests/mcp_servers/test_mdq_audit.py`, `tests/mcp_servers/mdq/test_mdq_routing.py`, `tests/mcp_servers/shell/test_shell_server_endpoints.py`, `tests/mcp_servers/cicd/test_cicd_server_endpoints.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`, `tests/mcp_servers/github/test_github_server_endpoints.py`, `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md`, `docs/22_mcp/mcp_06_11_new-tool-registration-procedure.md`, `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`, `skills/mcp-server-add/workflow.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/server.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/shell/shell_server.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/mdq_server.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/web_search/web_search_server.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/cicd/cicd_server.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/git/git_server.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/github/github_server.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/file/read_server.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/file/write_server.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/file/delete_server.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/test_mcp_server_base.py` | 2 | AC-2 | `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/test_mdq_audit.py` | 2 | AC-2 | `tests/mcp_servers/test_mdq_audit.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/mdq/test_mdq_routing.py` | 2 | AC-2 | `tests/mcp_servers/mdq/test_mdq_routing.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/shell/test_shell_server_endpoints.py` | 2 | AC-2 | `tests/mcp_servers/shell/test_shell_server_endpoints.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/cicd/test_cicd_server_endpoints.py` | 2 | AC-2 | `tests/mcp_servers/cicd/test_cicd_server_endpoints.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | 2 | AC-2 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/github/test_github_server_endpoints.py` | 2 | AC-2 | `tests/mcp_servers/github/test_github_server_endpoints.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md` | 3 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/22_mcp/mcp_06_11_new-tool-registration-procedure.md` | 3 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | 3 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-003 | Required Changes | `skills/mcp-server-add/workflow.md` | 3 | AC-3 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-192222 -->
