## Goal
- Annotate every MCP `/v1/tools` body through `server.with_availability()`.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Availability rules, `build_tools_response()`, `call_tool` handlers.
- **Dependencies**: N/A: none; follows shellavail001 on the shell server module.

## Background
See the source Issue.

## Problem
It builds the annotation dictionary by hand.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
Comprehension `with_availability(t, *_x_tool_availability(..., t["name"]))`, the form `git_server.py` uses; github keeps its single evaluation and passes the same pair to each tool. The helper returns the same three-part merge as each literal. The availability functions are still called once per tool.

## Requirements
- `REQ-001`: The six `list_tools` handlers build annotations with `with_availability()`.
- `REQ-002`: The `/v1/tools` body is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/shell/shell_server.py` | Modify `list_tools` to call `with_availability()`. | It builds the annotation dictionary by hand. | `REQ-001`, `REQ-002` | `"disabled_reason"` literal in `list_tools` (checked in Step 2) | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Verified |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify `list_tools` to call `with_availability()`. | It builds the annotation dictionary by hand. | `REQ-001`, `REQ-002` | `"disabled_reason"` literal in `list_tools` (checked in Step 2) | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Verified |
| `scripts/mcp_servers/web_search/web_search_server.py` | Modify `list_tools` to call `with_availability()`. | It builds the annotation dictionary by hand. | `REQ-001`, `REQ-002` | `"disabled_reason"` literal in `list_tools` (checked in Step 2) | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify `list_tools` to call `with_availability()`. | It builds the annotation dictionary by hand. | `REQ-001`, `REQ-002` | `"disabled_reason"` literal in `list_tools` (checked in Step 2) | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Verified |
| `scripts/mcp_servers/mdq/mdq_server.py` | Modify `list_tools` to call `with_availability()`. | It builds the annotation dictionary by hand. | `REQ-001`, `REQ-002` | `"disabled_reason"` literal in `list_tools` (checked in Step 2) | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Verified |
| `scripts/mcp_servers/github/github_server.py` | Modify `list_tools` to call `with_availability()`. | It builds the annotation dictionary by hand. | `REQ-001`, `REQ-002` | `"disabled_reason"` literal in `list_tools` (checked in Step 2) | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/server.py` | Defines `with_availability()`; not modified. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n '"disabled_reason":' scripts/mcp_servers` matches only `server.py`.
- `AC-2` (`REQ-002`): `tests/mcp_servers/` passes with no test edits.

## Tests
`uv run pytest tests/mcp_servers/ -q` (`REQ-002`).

## Documentation Impact
N/A: no document states the changed internals.

## Assumptions
- Behavior and performance are preserved.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/shell/shell_server.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/web_search/web_search_server.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/mdq_server.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/github/github_server.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Comprehension `with_availability(t, *_x_tool_availability(..., t["name"]))`, the form `git_server.py` uses; github keeps its single evaluation and passes the same pair to each tool. The helper returns the same three-part merge as each literal. The availability functions are still called once per tool.

## Implementation steps
1. **Phase 1: shell_server.py**
   - [ ] Update `scripts/mcp_servers/shell/shell_server.py` as its target row states (`REQ-001`, `REQ-002`)
2. **Phase 2: cicd_server.py**
   - [ ] Update `scripts/mcp_servers/cicd/cicd_server.py` as its target row states (`REQ-001`, `REQ-002`)
3. **Phase 3: web_search_server.py**
   - [ ] Update `scripts/mcp_servers/web_search/web_search_server.py` as its target row states (`REQ-001`, `REQ-002`)
4. **Phase 4: rag_pipeline_server.py**
   - [ ] Update `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` as its target row states (`REQ-001`, `REQ-002`)
5. **Phase 5: mdq_server.py**
   - [ ] Update `scripts/mcp_servers/mdq/mdq_server.py` as its target row states (`REQ-001`, `REQ-002`)
6. **Phase 6: github_server.py**
   - [ ] Update `scripts/mcp_servers/github/github_server.py` as its target row states (`REQ-001`, `REQ-002`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/mcp_servers/shell/shell_server.py` | Unit | `uv run pytest tests/mcp_servers/ -q` | pass | Not run on host: full suite runs once at batch end; hand off to implementation |

## Risks
- **Risk**: A handler passes the wrong availability function arguments. → **Mitigation**: Endpoint annotation tests and mypy.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `shell_server.py` | Completed | — | 20261225-190144 |  |
| 2 | Update `cicd_server.py` | Completed | — | 20261225-190144 |  |
| 3 | Update `web_search_server.py` | Completed | — | 20261225-190144 |  |
| 4 | Update `rag_pipeline_server.py` | Completed | — | 20261225-190144 |  |
| 5 | Update `mdq_server.py` | Completed | — | 20261225-190144 |  |
| 6 | Update `github_server.py` | Completed | — | 20261225-190144 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-185533_01_scripts_mcp_servers_shell_shell_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-185533_02_scripts_mcp_servers_cicd_cicd_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-185533_03_scripts_mcp_servers_web_search_web_search_server.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-185533_04_scripts_mcp_servers_rag_pipeline_rag_pipeline_server.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261225-185533_05_scripts_mcp_servers_mdq_mdq_server.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261225-185533_06_scripts_mcp_servers_github_github_server.py.md | 6 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-165155_toolavail001_reuse-availability-annotation-helper.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-185440
- **Evidence revision**: 1f465d80d6fc6a86411235b5aa69c32424194d75
- **Related target files**: `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/web_search/web_search_server.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/github/github_server.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/mcp_servers/shell/shell_server.py` | 1 | AC-1 | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/mcp_servers/shell/shell_server.py` | 1 | AC-2 | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/mcp_servers/cicd/cicd_server.py` | 2 | AC-1 | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/mcp_servers/cicd/cicd_server.py` | 2 | AC-2 | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/mcp_servers/web_search/web_search_server.py` | 3 | AC-1 | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/mcp_servers/web_search/web_search_server.py` | 3 | AC-2 | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | 4 | AC-1 | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | 4 | AC-2 | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/mcp_servers/mdq/mdq_server.py` | 5 | AC-1 | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/mcp_servers/mdq/mdq_server.py` | 5 | AC-2 | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/mcp_servers/github/github_server.py` | 6 | AC-1 | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/mcp_servers/github/github_server.py` | 6 | AC-2 | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-185533 -->
