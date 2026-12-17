## Goal

- Retarget `tests/mcp_servers/cicd/test_cicd_mcp_service.py` imports off the deleted aggregator onto the owning leaf modules and correct its stale module docstring path.

## Scope
**Release unit**: N/A: not part of a release unit

- Replace the `from mcp_servers.cicd.cicd_service import CiCdService, GitHubActionsBackend` line (HEAD `:31`) with two leaf imports: `from mcp_servers.cicd.cicd_service_business import CiCdService` and `from mcp_servers.cicd.cicd_service_github_actions import GitHubActionsBackend`.
- Correct the `:2` docstring "Unit tests for mcp/cicd/service.py" to name the two owning modules actually tested.

## Assumptions

- Anchors re-derived by token: the `cicd_service import CiCdService, GitHubActionsBackend` line and the `Unit tests for mcp/cicd/service.py` docstring line are unique tokens.
- No test body may change; if any body appears to need a change, stop and report (Plan Risks mitigation).

## Design decisions

- Leaf-import precedent: `test_service_github_actions_error_edges.py:47` imports `GitHubActionsBackend` from `cicd_service_github_actions` (matching target shape); the new pair stays alphabetically ordered before the existing `cicd_service_github_actions_job` import at `:32` (ruff-isort).
- Test-docstring policy (owner answer, Plan Assumptions): fix `:2` in this commit because the same commit changes this file's import of the removed module.

## Alternatives considered

- Leave `:2` stale for a later docstring task: rejected at plan level — it would preserve the same misleading pointer the Issue documents.

## Implementation
### Target file
`tests/mcp_servers/cicd/test_cicd_mcp_service.py`

### Procedure
1. Replace the aggregator import line with the two leaf imports in alphabetical order before the `cicd_service_github_actions_job` import.
2. Rewrite the `:2` docstring line to name `mcp_servers.cicd.cicd_service_business` and `mcp_servers.cicd.cicd_service_github_actions` (keeps what the file tests unchanged).
3. Run `uv run pytest tests/mcp_servers/cicd/test_cicd_mcp_service.py -q` — green, unchanged test count.

### Method
- Import/docstring-only edits; every test body byte-unchanged, including the token-handling locks at `:703` and `:717`.

### Details

- This row and row 07 run first (Plan Phase 1: tests before server), so the 133-test pair is validated before the aggregator import in the server is retargeted.
- `tests/mcp_servers/cicd/test_cicd_mcp_service.py` + `test_tool_server_layer_consistency.py` = 133 tests at HEAD (verified).

## Compatibility considerations

- REQ-002/REQ-006: only import paths and a docstring line change; coverage ownership (`test_cicd_server_endpoints.py:16` note) is unchanged.

## Security considerations

- Token-handling tests (`:703`, `:717`) stay green without edits (REQ-006).

## Rollback considerations

- Revert restores the aggregator import and old docstring line; must be landed before the module deletion (row 01) in the same plan commit sequence.

## Validation plan

- `rg -n "cicd_service_github_actions import GitHubActionsBackend" tests` shows the re-point (REQ-002).
- `uv run pytest tests/mcp_servers/cicd/test_cicd_mcp_service.py tests/mcp_servers/cicd/test_tool_server_layer_consistency.py -q` → 133 green (REQ-002, REQ-006).
- `uv run ruff check scripts tests` clean (REQ-007).

## Completion criteria

- Both leaf imports present in isort order, docstring names existing modules, 133-test pair green, no body edited (REQ-002, REQ-004, REQ-006, REQ-007).

## Out of Scope

- Changing what any test covers; edits to `test_service_github_actions_composite.py` or `test_service_github_actions_error_edges.py` (read-only precedents).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-103912 | 20261217-105511 | imports + docstring only |
| 2 | Add or update tests per Validation plan | Completed | — | 20261217-105511 | no new tests |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261217-111152 | batch gates: pair 133, cicd 375, check_docstrings 251 grandfathered, lint-imports 10 kept, ruff/mypy/size clean, full suite 19840 passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation Impact: N/A |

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
- **Requirement ID**: REQ-002, REQ-004, REQ-006, REQ-007
- **Source issue**: `issues/20261214-174017_mcpsrvrev017_drop-cicd-aggregation-shim.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-100327_mcpsrvrev017_drop-cicd-aggregation-shim.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-102517
- **Related target files**: `tests/mcp_servers/cicd/test_cicd_mcp_service.py`
