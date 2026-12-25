## Goal
- Remove the lazy package aliases from seven MCP packages and the unused `get_max_results_limit()`.

## Priority
Low

## Scope
- **In-Scope**: Seven package `__init__.py` files, one unused function, docstring module names, and test imports.
- **Out-of-Scope**: `mdq/__main__.py`, `file/__init__.py`, module renames, `app_module` strings.
- **Dependencies**: Test files overlap the frozen, unimplemented `mcpsrv001` plan; whichever lands second re-checks import names.

## Background
Found by the `memo-issue.md` refactoring review pass over `scripts/mcp_servers/`.

## Problem
Each package gives some modules a second name that only tests use; `get_max_results_limit()` has no caller.

## Reason for Change
Backward-compatibility remnants and unused code.

## Implementation Intent
Leave each `__init__.py` with its docstring and point tests at real module names.

## Requirements
- `REQ-001`: No MCP package defines a module alias; importing a package still runs no server code.
- `REQ-002`: `get_max_results_limit` is removed.
- `REQ-003`: Tests use real module names and every isolation and single-execution assertion is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/git/__init__.py` | Modify: delete `__all__`, `_ALIASES`, and `__getattr__`; keep the docstring. | Test-only second module names. | `REQ-001` | AC-1 (checked in Step 2) | `_ALIASES` table | Verified |
| `scripts/mcp_servers/github/__init__.py` | Modify: delete `__all__`, `_ALIASES`, and `__getattr__`; keep the docstring. | Test-only second module names. | `REQ-001` | AC-1 (checked in Step 2) | `_ALIASES` table | Verified |
| `scripts/mcp_servers/cicd/__init__.py` | Modify: delete `__all__`, `_ALIASES`, and `__getattr__`; keep the docstring. | Test-only second module names. | `REQ-001` | AC-1 (checked in Step 2) | `_ALIASES` table | Verified |
| `scripts/mcp_servers/shell/__init__.py` | Modify: delete `__all__`, `_ALIASES`, and `__getattr__`; keep the docstring. | Test-only second module names. | `REQ-001` | AC-1 (checked in Step 2) | `_ALIASES` table | Verified |
| `scripts/mcp_servers/mdq/__init__.py` | Modify: delete `__all__`, `_ALIASES`, and `__getattr__`; keep the docstring. | Test-only second module names. | `REQ-001` | AC-1 (checked in Step 2) | `_ALIASES` table | Verified |
| `scripts/mcp_servers/web_search/__init__.py` | Modify: delete `__all__`, `_ALIASES`, and `__getattr__`; keep the docstring. | Test-only second module names. | `REQ-001` | AC-1 (checked in Step 2) | `_ALIASES` table | Verified |
| `scripts/mcp_servers/rag_pipeline/__init__.py` | Modify: delete `__all__`, `_ALIASES`, and `__getattr__`; keep the docstring. | Test-only second module names. | `REQ-001` | AC-1 (checked in Step 2) | `_ALIASES` table | Verified |
| `scripts/mcp_servers/web_search/web_search_models.py` | Modify: delete `get_max_results_limit`. | No caller. | `REQ-002` | AC-2 (checked in Step 2) | `def get_max_results_limit` | Verified |
| `scripts/mcp_servers/cicd/exception_handlers.py` | Modify the `Dependency direction` docstring line to real module names. | Names a module that is only an alias or does not exist. | `REQ-001` | AC-1 (checked in Step 2) | `Dependency direction` line | Verified |
| `scripts/mcp_servers/github/exception_handlers.py` | Modify the `Dependency direction` docstring line to real module names. | Names a module that is only an alias or does not exist. | `REQ-001` | AC-1 (checked in Step 2) | `Dependency direction` line | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | Modify the `Dependency direction` docstring line to real module names. | Names a module that is only an alias or does not exist. | `REQ-001` | AC-1 (checked in Step 2) | `Dependency direction` line | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | Modify the `Dependency direction` docstring line to real module names. | Names a module that is only an alias or does not exist. | `REQ-001` | AC-1 (checked in Step 2) | `Dependency direction` line | Verified |
| `tests/integration/test_shell_audit_correlation.py` | Modify imports and patch targets to the real module names. | Uses a removed alias. | `REQ-003` | AC-3 (checked in Step 2) | alias import or dotted string | Verified |
| `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | Modify imports and patch targets to the real module names. | Uses a removed alias. | `REQ-003` | AC-3 (checked in Step 2) | alias import or dotted string | Verified |
| `tests/mcp_servers/file/test_call_tool_validation.py` | Modify imports and patch targets to the real module names. | Uses a removed alias. | `REQ-003` | AC-3 (checked in Step 2) | alias import or dotted string | Verified |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify imports and patch targets to the real module names. | Uses a removed alias. | `REQ-003` | AC-3 (checked in Step 2) | alias import or dotted string | Verified |
| `tests/mcp_servers/git/test_tools_endpoint.py` | Modify imports and patch targets to the real module names. | Uses a removed alias. | `REQ-003` | AC-3 (checked in Step 2) | alias import or dotted string | Verified |
| `tests/mcp_servers/mdq/test_mdq_error_taxonomy.py` | Modify imports and patch targets to the real module names. | Uses a removed alias. | `REQ-003` | AC-3 (checked in Step 2) | alias import or dotted string | Verified |
| `tests/mcp_servers/shell/test_shell_audit_emission.py` | Modify imports and patch targets to the real module names. | Uses a removed alias. | `REQ-003` | AC-3 (checked in Step 2) | alias import or dotted string | Verified |
| `tests/mcp_servers/shell/test_shell_mcp_service.py` | Modify imports and patch targets to the real module names. | Uses a removed alias. | `REQ-003` | AC-3 (checked in Step 2) | alias import or dotted string | Verified |
| `tests/mcp_servers/shell/test_shell_server_endpoints.py` | Modify imports and patch targets to the real module names. | Uses a removed alias. | `REQ-003` | AC-3 (checked in Step 2) | alias import or dotted string | Verified |
| `tests/mcp_servers/test_no_legacy_audit_files.py` | Modify imports and patch targets to the real module names. | Uses a removed alias. | `REQ-003` | AC-3 (checked in Step 2) | alias import or dotted string | Verified |
| `tests/mcp_servers/web_search/test_web_search_audit.py` | Modify imports and patch targets to the real module names. | Uses a removed alias. | `REQ-003` | AC-3 (checked in Step 2) | alias import or dotted string | Verified |
| `tests/mcp_servers/web_search/test_web_search_models.py` | Modify imports and patch targets to the real module names. | Uses a removed alias. | `REQ-003` | AC-3 (checked in Step 2) | alias import or dotted string | Verified |
| `tests/mcp_servers/web_search/test_web_search_service.py` | Modify imports and patch targets to the real module names. | Uses a removed alias. | `REQ-003` | AC-3 (checked in Step 2) | alias import or dotted string | Verified |
| `tests/mcp_servers/test_config_isolation_import.py` | Modify: remove the two alias tests. | They only test the removed mechanism. | `REQ-003` | AC-3 (checked in Step 2) | `test_lazy_aliases_resolve_to_the_submodules` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_mock_patch_targets.py` | Patch-target check | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n _ALIASES scripts tests` finds nothing and the isolation tests pass.
- `AC-2` (`REQ-002`): `rg -n get_max_results_limit scripts tests` finds nothing.
- `AC-3` (`REQ-003`): `uv run pytest tests/mcp_servers tests/integration/test_shell_audit_correlation.py` and `tools/check_mock_patch_targets.py` pass.

## Tests
The existing suite with renamed imports. (`REQ-001`, `REQ-002`, `REQ-003`)

## Documentation Impact
N/A: no live `docs/*.md` names an alias path.

## Assumptions
- No production, deploy, or config file imports an alias (`rg` over `scripts`, `deploy`, `config`).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/git/__init__.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/github/__init__.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/cicd/__init__.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/shell/__init__.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/__init__.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/web_search/__init__.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/__init__.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/web_search/web_search_models.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/cicd/exception_handlers.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/github/exception_handlers.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/integration/test_shell_audit_correlation.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/file/test_call_tool_validation.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/git/test_tools_endpoint.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/mdq/test_mdq_error_taxonomy.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/shell/test_shell_audit_emission.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/shell/test_shell_mcp_service.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/shell/test_shell_server_endpoints.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/test_no_legacy_audit_files.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/web_search/test_web_search_audit.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/web_search/test_web_search_models.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/web_search/test_web_search_service.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/test_config_isolation_import.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path B: many files. A rename of import spellings only.

## Implementation steps
1. **Phase 1: Remove the aliases and repoint tests**
   - [ ] Implement the changes of the target rows (`REQ-001`, `REQ-002`, `REQ-003`; `scripts/mcp_servers/git/__init__.py`, `scripts/mcp_servers/github/__init__.py`, `scripts/mcp_servers/cicd/__init__.py`, `scripts/mcp_servers/shell/__init__.py`, `scripts/mcp_servers/mdq/__init__.py`, `scripts/mcp_servers/web_search/__init__.py`, `scripts/mcp_servers/rag_pipeline/__init__.py`, `scripts/mcp_servers/web_search/web_search_models.py`, `scripts/mcp_servers/cicd/exception_handlers.py`, `scripts/mcp_servers/github/exception_handlers.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`, `tests/integration/test_shell_audit_correlation.py`, `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`, `tests/mcp_servers/file/test_call_tool_validation.py`, `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/mcp_servers/git/test_tools_endpoint.py`, `tests/mcp_servers/mdq/test_mdq_error_taxonomy.py`, `tests/mcp_servers/shell/test_shell_audit_emission.py`, `tests/mcp_servers/shell/test_shell_mcp_service.py`, `tests/mcp_servers/shell/test_shell_server_endpoints.py`, `tests/mcp_servers/test_no_legacy_audit_files.py`, `tests/mcp_servers/web_search/test_web_search_audit.py`, `tests/mcp_servers/web_search/test_web_search_models.py`, `tests/mcp_servers/web_search/test_web_search_service.py`, `tests/mcp_servers/test_config_isolation_import.py`)
   - [ ] Run `uv run pytest tests/mcp_servers` (`REQ-001`, `REQ-002`, `REQ-003`)
   - [ ] Hand off deployment to `skills/deploy/SKILL.md`; the user decides after commit and push (`REQ-001`, `REQ-002`, `REQ-003`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/mcp_servers/git/__init__.py` | Unit | `uv run pytest tests/mcp_servers` | All pass | Pass (`tests/mcp_servers`); `diff-cover` baseline: vacuous (branch is `master`, no diff at plan time) |

## Risks
- **Risk**: A missed alias string makes a patch target fail. → **Mitigation**: full `tests/mcp_servers` run plus `tools/check_mock_patch_targets.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the aliases and repoint tests | Completed | — | 20261225-183153 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-183120_01_scripts_mcp_servers_git___init__.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_02_scripts_mcp_servers_github___init__.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_03_scripts_mcp_servers_cicd___init__.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_04_scripts_mcp_servers_shell___init__.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_05_scripts_mcp_servers_mdq___init__.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_06_scripts_mcp_servers_web_search___init__.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_07_scripts_mcp_servers_rag_pipeline___init__.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_08_scripts_mcp_servers_web_search_web_search_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_09_scripts_mcp_servers_cicd_exception_handlers.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_10_scripts_mcp_servers_github_exception_handlers.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_11_scripts_mcp_servers_rag_pipeline_rag_pipeline_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_12_scripts_mcp_servers_rag_pipeline_rag_pipeline_service.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_13_tests_integration_test_shell_audit_correlation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_14_tests_mcp_servers_cicd_test_tool_server_layer_consistency.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_15_tests_mcp_servers_file_test_call_tool_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_16_tests_mcp_servers_git_test_git_security_compliance.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_17_tests_mcp_servers_git_test_tools_endpoint.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_18_tests_mcp_servers_mdq_test_mdq_error_taxonomy.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_19_tests_mcp_servers_shell_test_shell_audit_emission.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_20_tests_mcp_servers_shell_test_shell_mcp_service.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_21_tests_mcp_servers_shell_test_shell_server_endpoints.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_22_tests_mcp_servers_test_no_legacy_audit_files.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_23_tests_mcp_servers_web_search_test_web_search_audit.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_24_tests_mcp_servers_web_search_test_web_search_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_25_tests_mcp_servers_web_search_test_web_search_service.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-183120_26_tests_mcp_servers_test_config_isolation_import.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-165153_mcpalias001_remove-mcp-package-aliases.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-183113
- **Evidence revision**: 95e1d9b1cdc46205f1e344d7be3ee2d9a647652c
- **Related target files**: `scripts/mcp_servers/git/__init__.py`, `scripts/mcp_servers/github/__init__.py`, `scripts/mcp_servers/cicd/__init__.py`, `scripts/mcp_servers/shell/__init__.py`, `scripts/mcp_servers/mdq/__init__.py`, `scripts/mcp_servers/web_search/__init__.py`, `scripts/mcp_servers/rag_pipeline/__init__.py`, `scripts/mcp_servers/web_search/web_search_models.py`, `scripts/mcp_servers/cicd/exception_handlers.py`, `scripts/mcp_servers/github/exception_handlers.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`, `tests/integration/test_shell_audit_correlation.py`, `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`, `tests/mcp_servers/file/test_call_tool_validation.py`, `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/mcp_servers/git/test_tools_endpoint.py`, `tests/mcp_servers/mdq/test_mdq_error_taxonomy.py`, `tests/mcp_servers/shell/test_shell_audit_emission.py`, `tests/mcp_servers/shell/test_shell_mcp_service.py`, `tests/mcp_servers/shell/test_shell_server_endpoints.py`, `tests/mcp_servers/test_no_legacy_audit_files.py`, `tests/mcp_servers/web_search/test_web_search_audit.py`, `tests/mcp_servers/web_search/test_web_search_models.py`, `tests/mcp_servers/web_search/test_web_search_service.py`, `tests/mcp_servers/test_config_isolation_import.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/git/__init__.py` | 1 | AC-1 | `_ALIASES` table | Explicit in issue |
| REQ-001 | Required Changes | `scripts/mcp_servers/github/__init__.py` | 1 | AC-1 | `_ALIASES` table | Explicit in issue |
| REQ-001 | Required Changes | `scripts/mcp_servers/cicd/__init__.py` | 1 | AC-1 | `_ALIASES` table | Explicit in issue |
| REQ-001 | Required Changes | `scripts/mcp_servers/shell/__init__.py` | 1 | AC-1 | `_ALIASES` table | Explicit in issue |
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/__init__.py` | 1 | AC-1 | `_ALIASES` table | Explicit in issue |
| REQ-001 | Required Changes | `scripts/mcp_servers/web_search/__init__.py` | 1 | AC-1 | `_ALIASES` table | Explicit in issue |
| REQ-001 | Required Changes | `scripts/mcp_servers/rag_pipeline/__init__.py` | 1 | AC-1 | `_ALIASES` table | Explicit in issue |
| REQ-002 | Required Changes | `scripts/mcp_servers/web_search/web_search_models.py` | 1 | AC-2 | `def get_max_results_limit` | Explicit in issue |
| REQ-001 | Required Changes | `scripts/mcp_servers/cicd/exception_handlers.py` | 1 | AC-1 | `Dependency direction` line | Explicit in issue |
| REQ-001 | Required Changes | `scripts/mcp_servers/github/exception_handlers.py` | 1 | AC-1 | `Dependency direction` line | Explicit in issue |
| REQ-001 | Required Changes | `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | 1 | AC-1 | `Dependency direction` line | Explicit in issue |
| REQ-001 | Required Changes | `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | 1 | AC-1 | `Dependency direction` line | Explicit in issue |
| REQ-003 | Required Changes | `tests/integration/test_shell_audit_correlation.py` | 1 | AC-3 | alias import or dotted string | Explicit in issue |
| REQ-003 | Required Changes | `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | 1 | AC-3 | alias import or dotted string | Explicit in issue |
| REQ-003 | Required Changes | `tests/mcp_servers/file/test_call_tool_validation.py` | 1 | AC-3 | alias import or dotted string | Explicit in issue |
| REQ-003 | Required Changes | `tests/mcp_servers/git/test_git_security_compliance.py` | 1 | AC-3 | alias import or dotted string | Explicit in issue |
| REQ-003 | Required Changes | `tests/mcp_servers/git/test_tools_endpoint.py` | 1 | AC-3 | alias import or dotted string | Explicit in issue |
| REQ-003 | Required Changes | `tests/mcp_servers/mdq/test_mdq_error_taxonomy.py` | 1 | AC-3 | alias import or dotted string | Explicit in issue |
| REQ-003 | Required Changes | `tests/mcp_servers/shell/test_shell_audit_emission.py` | 1 | AC-3 | alias import or dotted string | Explicit in issue |
| REQ-003 | Required Changes | `tests/mcp_servers/shell/test_shell_mcp_service.py` | 1 | AC-3 | alias import or dotted string | Explicit in issue |
| REQ-003 | Required Changes | `tests/mcp_servers/shell/test_shell_server_endpoints.py` | 1 | AC-3 | alias import or dotted string | Explicit in issue |
| REQ-003 | Required Changes | `tests/mcp_servers/test_no_legacy_audit_files.py` | 1 | AC-3 | alias import or dotted string | Explicit in issue |
| REQ-003 | Required Changes | `tests/mcp_servers/web_search/test_web_search_audit.py` | 1 | AC-3 | alias import or dotted string | Explicit in issue |
| REQ-003 | Required Changes | `tests/mcp_servers/web_search/test_web_search_models.py` | 1 | AC-3 | alias import or dotted string | Explicit in issue |
| REQ-003 | Required Changes | `tests/mcp_servers/web_search/test_web_search_service.py` | 1 | AC-3 | alias import or dotted string | Explicit in issue |
| REQ-003 | Required Changes | `tests/mcp_servers/test_config_isolation_import.py` | 1 | AC-3 | `test_lazy_aliases_resolve_to_the_submodules` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-183120 -->
