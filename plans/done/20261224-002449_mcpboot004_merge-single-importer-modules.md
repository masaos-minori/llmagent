## Goal
- The four single-importer modules of 2 KB or less live in their importers.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Behavior changes not named in the requirements; every other file.
- **Dependencies**: Implement last, after mcpboot003, which edits the same server modules.

## Background
- `github_tools.py`, `shell_tools.py`, and `index_delete.py` are approved candidates in ADR-019; `cicd_credential.py` meets the rule but is not listed.
- `github_models_base.py` and `mdq/auth.py` have several importers and stay.

## Problem
Extra files with a single consumer.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Move each module's content into its one production importer, delete the module, and retarget the tools, tests, and documents that name it.

## Requirements
- `REQ-001`: `github_tools.py`, `shell_tools.py`, `index_delete.py`, and `cicd_credential.py` are merged into their importers and deleted with unchanged behavior.
- `REQ-002`: The contract-drift check, the static `inputSchema` scan, and every test still cover the moved definitions.
- `REQ-003`: ADR-019, `mcp_07`, and `mcp_04_04` describe the new layout.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/github/github_server.py` | Modify: define `TOOL_LIST` from the four `tools_*` modules here. | Single importer. | REQ-001; AC-1 | import of github_tools.TOOL_LIST (checked in Step 2) | `tests/mcp_servers/github/test_github_tool_registry.py` | Verified |
| `scripts/mcp_servers/github/github_tools.py` | Delete: the aggregator module. | Merged. | REQ-001; AC-1 | 584 bytes, one importer (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/mcp_servers/shell/shell_server.py` | Modify: define `TOOL_LIST` here. | Single importer. | REQ-001, REQ-002; AC-1, AC-2 | import of shell_tools.TOOL_LIST (checked in Step 2) | `tests/mcp_servers/shell/test_shell_tool_schema.py` | Verified |
| `scripts/mcp_servers/shell/shell_tools.py` | Delete: the tool list module. | Merged. | REQ-001; AC-1 | 1492 bytes, one importer (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/mcp_servers/mdq/indexer.py` | Modify: define `delete_file_from_index` here and fix the dependency line of the docstring. | Single importer. | REQ-001; AC-1 | import of index_delete (checked in Step 2) | `tests/mcp_servers/mdq/test_index_delete.py` | Verified |
| `scripts/mcp_servers/mdq/index_delete.py` | Delete: the delete helper module. | Merged. | REQ-001; AC-1 | 1169 bytes, one importer (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/mcp_servers/mdq/index_write.py` | Modify: point the docstring at `indexer.py` instead of `index_delete.py`. | Stale reference. | REQ-001; AC-1 | docstring 'Mirrors index_delete.py' (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify: define `resolve_effective_credential` here. | Single importer. | REQ-001; AC-1 | import of cicd_credential (checked in Step 2) | `tests/mcp_servers/cicd/test_cicd_credential.py` | Verified |
| `scripts/mcp_servers/cicd/cicd_credential.py` | Delete: the credential policy module. | Merged. | REQ-001; AC-1 | 1060 bytes, one importer (checked in Step 2) | N/A: no test covers it | Verified |
| `tools/_contract_manifests.py` | Modify: set the shell tool list source to `shell_server.py`. | The mapped file is deleted. | REQ-002; AC-2 | TOOL_REGISTRY_SOURCES shell entry (checked in Step 2) | `tests/tools/test_check_contract_drift.py` | Verified |
| `tools/check_docstrings_baseline.txt` | Modify: remove the rows for `index_delete.py` and `shell_tools.py`. | Deleted files. | REQ-002; AC-2 | two baseline rows (checked in Step 2) | N/A: no test covers it | Verified |
| `tests/shared/test_tool_constants.py` | Modify: import the github and shell tool lists from the server modules. | Moved. | REQ-002; AC-2 | _TOOL_LIST_MODULES (checked in Step 2) | `tests/shared/test_tool_constants.py` | Verified |
| `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | Modify: import the shell and github tool lists from the server modules. | Moved. | REQ-002; AC-2 | _shell_schema, _github_schema (checked in Step 2) | `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | Verified |
| `tests/mcp_servers/test_write_dangerous_audit.py` | Modify: import the github tool list from the server module. | Moved. | REQ-002; AC-2 | github_tools import (checked in Step 2) | `tests/mcp_servers/test_write_dangerous_audit.py` | Verified |
| `tests/mcp_servers/test_mcp_tool_schema_exports.py` | Modify: list the server modules for shell and github and fix the comment. | Moved. | REQ-002; AC-2 | _TOOL_MODULES (checked in Step 2) | `tests/mcp_servers/test_mcp_tool_schema_exports.py` | Verified |
| `tests/mcp_servers/conftest.py` | Modify: list the server modules for shell and github in `_TOOL_LIST_MODULES`. | Moved. | REQ-002; AC-2 | _TOOL_LIST_MODULES (checked in Step 2) | `tests/mcp_servers/test_mcp_dispatch.py` | Verified |
| `tests/mcp_servers/github/test_github_tool_registry.py` | Modify: import `TOOL_LIST` from `github_server`. | Moved. | REQ-002; AC-2 | github_tools imports (checked in Step 2) | `tests/mcp_servers/github/test_github_tool_registry.py` | Verified |
| `tests/mcp_servers/test_tool_schema_contract.py` | Modify: list `shell_server` instead of `shell_tools`. | Moved. | REQ-002; AC-2 | _TOOL_LIST_MODULES (checked in Step 2) | `tests/mcp_servers/test_tool_schema_contract.py` | Verified |
| `tests/mcp_servers/shell/test_shell_tool_schema.py` | Modify: read `TOOL_LIST` from `shell_server`. | Moved. | REQ-002; AC-2 | shell_tools import (checked in Step 2) | `tests/mcp_servers/shell/test_shell_tool_schema.py` | Verified |
| `tests/mcp_servers/shell/test_readiness_agreement.py` | Modify: read `TOOL_LIST` from `shell_server`. | Moved. | REQ-002; AC-2 | shell_tools.TOOL_LIST (checked in Step 2) | `tests/mcp_servers/shell/test_readiness_agreement.py` | Verified |
| `tests/agent/_producer_registry.py` | Modify: list the shell server module as the shell producer. | Moved. | REQ-002; AC-2 | PRODUCER_TOOL_LISTS shell entry (checked in Step 2) | `tests/agent/test_tool_policy.py` | Verified |
| `tests/mcp_servers/test_input_schema_source.py` | Modify: add `shell_server.py` to the scanned modules and adjust the coverage test. | The scan globs only tools modules. | REQ-002; AC-2 | tools_modules(); len(names) >= 14 (checked in Step 2) | `tests/mcp_servers/test_input_schema_source.py` | Verified |
| `tests/mcp_servers/mdq/test_index_delete.py` | Modify: import `delete_file_from_index` from `indexer` and fix the docstring. | Moved. | REQ-001; AC-1 | index_delete import (checked in Step 2) | `tests/mcp_servers/mdq/test_index_delete.py` | Verified |
| `tests/mcp_servers/mdq/test_mdq_index_state_consistency.py` | Modify: import `delete_file_from_index` from `indexer`. | Moved. | REQ-001; AC-1 | index_delete import (checked in Step 2) | `tests/mcp_servers/mdq/test_mdq_index_state_consistency.py` | Verified |
| `tests/mcp_servers/cicd/test_cicd_credential.py` | Modify: import `resolve_effective_credential` from `cicd_server`. | Moved. | REQ-001; AC-1 | cicd_credential import (checked in Step 2) | `tests/mcp_servers/cicd/test_cicd_credential.py` | Verified |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify: add a dated decision entry approving and recording the four merges, including the unlisted `cicd_credential.py`. | ADR-019 needs per-candidate approval. | REQ-003; AC-3 | Approved candidates table (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | Modify: allow `TOOL_LIST` in the server module, correct the github path, and state the scan scope. | The rule requires `*_tools.py`. | REQ-003; AC-3 | Standard Export Name section (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/22_mcp/mcp_04_04_mdq.md` | Modify: replace the `index_delete.py` path with `indexer.py` in the transaction statement. | Deleted file. | REQ-003; AC-3 | Transaction ownership bullet (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_contract_drift.py` | Reads TOOL_LIST names by regular expression from the mapped file | REQ-002 |
| `tools/generate_reference_table.py` | Scans the whole server directory | REQ-002 |
| `tools/check_module_size.py` | Size limit for the merged files | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The four files do not exist, `uv run lint-imports` keeps all contracts, and the module size check passes.
- `AC-2` (`REQ-002`): The `inputSchema` scan includes `shell_server.py` and the contract-drift check passes.
- `AC-3` (`REQ-003`): No current document names a deleted module as an existing file.

## Tests
- `tests/mcp_servers/github/test_github_tool_registry.py`
- `tests/mcp_servers/shell/test_shell_tool_schema.py`
- `tests/mcp_servers/test_input_schema_source.py`
- `tests/mcp_servers/mdq/test_index_delete.py`
- `tests/mcp_servers/cicd/test_cicd_credential.py`
- `tests/agent/test_tool_policy.py`

## Documentation Impact
ADR-019, `mcp_07`, `mcp_04_04`.

## Assumptions
- The owner's small-file merge instruction is the per-candidate approval ADR-019 requires.
- `mdq/auth.py` and `github_models_base.py` have several importers and stay.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/github/github_server.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/github/github_tools.py` | Delete | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/shell/shell_server.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/shell/shell_tools.py` | Delete | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/mdq/indexer.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/mdq/index_delete.py` | Delete | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/mdq/index_write.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/cicd/cicd_credential.py` | Delete | Low | N/A | N/A | rsynced |
| `tools/_contract_manifests.py` | Modify | Low | N/A | N/A | not applicable |
| `tools/check_docstrings_baseline.txt` | Modify | Low | N/A | N/A | not applicable |
| `tests/shared/test_tool_constants.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/test_write_dangerous_audit.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/test_mcp_tool_schema_exports.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/conftest.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/github/test_github_tool_registry.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/test_tool_schema_contract.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/shell/test_shell_tool_schema.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/shell/test_readiness_agreement.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/_producer_registry.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/test_input_schema_source.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/mdq/test_index_delete.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/mdq/test_mdq_index_state_consistency.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/cicd/test_cicd_credential.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/22_mcp/mcp_04_04_mdq.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Verbatim moves. The `TYPE_CHECKING` import of `MdqService` already exists in `indexer.py`, so no cycle is added. Merged sizes stay under the 32768-byte limit.

## Implementation steps
1. **Phase 1: Code, tests, and generated data**
   - [ ] Apply the source, test, tool, and generated-reference rows. (REQ-001, REQ-002; `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/github/github_tools.py`, `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/shell/shell_tools.py`, `scripts/mcp_servers/mdq/indexer.py`, `scripts/mcp_servers/mdq/index_delete.py`, `scripts/mcp_servers/mdq/index_write.py`, `scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/cicd/cicd_credential.py`, `tools/_contract_manifests.py`, `tools/check_docstrings_baseline.txt`, `tests/shared/test_tool_constants.py`, `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`, `tests/mcp_servers/test_write_dangerous_audit.py`, `tests/mcp_servers/test_mcp_tool_schema_exports.py`, `tests/mcp_servers/conftest.py`, `tests/mcp_servers/github/test_github_tool_registry.py`, `tests/mcp_servers/test_tool_schema_contract.py`, `tests/mcp_servers/shell/test_shell_tool_schema.py`, `tests/mcp_servers/shell/test_readiness_agreement.py`, `tests/agent/_producer_registry.py`, `tests/mcp_servers/test_input_schema_source.py`, `tests/mcp_servers/mdq/test_index_delete.py`, `tests/mcp_servers/mdq/test_mdq_index_state_consistency.py`, `tests/mcp_servers/cicd/test_cicd_credential.py`)
2. **Phase 2: Documentation**
   - [ ] Apply the documentation rows. (REQ-003; `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`, `docs/22_mcp/mcp_07_tool_schema_export_policy.md`, `docs/22_mcp/mcp_04_04_mdq.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Changed modules | Unit/Integration | `uv run pytest tests/shared/test_tool_constants.py tests/mcp_servers/cicd/test_tool_server_layer_consistency.py tests/mcp_servers/test_write_dangerous_audit.py tests/mcp_servers/test_mcp_tool_schema_exports.py tests/mcp_servers/github/test_github_tool_registry.py tests/mcp_servers/test_tool_schema_contract.py tests/mcp_servers/shell/test_shell_tool_schema.py tests/mcp_servers/shell/test_readiness_agreement.py tests/mcp_servers/test_input_schema_source.py tests/mcp_servers/mdq/test_index_delete.py tests/mcp_servers/mdq/test_mdq_index_state_consistency.py tests/mcp_servers/cicd/test_cicd_credential.py tests/agent/test_tool_policy.py` | All pass | Not run at plan time |
| Repository | Regression | `uv run pytest` | No new failure | Not run at plan time |
| scripts, tests | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | No new finding, all contracts kept | Not run at plan time |
| docs, tools, manifests | Gate | `uv run python tools/run_validation_gates.py` | All selected gates pass | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: Tests that read a tool list now import a server module with import-time config loading → **Mitigation**: Run the full suite; server modules are already imported by the posture tests
- **Risk**: The new regular-expression source matches other dicts in `shell_server.py` → **Mitigation**: No `{"name":` literal exists there today; the drift check would report one

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and generated data | Completed | — | 20261224-021849 |  |
| 2 | Documentation | Completed | — | 20261224-021849 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004159_01_scripts_mcp_servers_github_github_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004159_02_scripts_mcp_servers_github_github_tools.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004159_03_scripts_mcp_servers_shell_shell_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004159_04_scripts_mcp_servers_shell_shell_tools.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004159_05_scripts_mcp_servers_mdq_indexer.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004159_06_scripts_mcp_servers_mdq_index_delete.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004159_07_scripts_mcp_servers_mdq_index_write.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004159_08_scripts_mcp_servers_cicd_cicd_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004159_09_scripts_mcp_servers_cicd_cicd_credential.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004159_10_tools__contract_manifests.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004159_11_tools_check_docstrings_baseline.txt.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004159_12_tests_shared_test_tool_constants.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004159_13_tests_mcp_servers_cicd_test_tool_server_layer_consistency.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004159_14_tests_mcp_servers_test_write_dangerous_audit.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004159_15_tests_mcp_servers_test_mcp_tool_schema_exports.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004159_16_tests_mcp_servers_conftest.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004159_18_tests_mcp_servers_test_tool_schema_contract.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004159_20_tests_mcp_servers_shell_test_readiness_agreement.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004159_21_tests_agent__producer_registry.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004159_22_tests_mcp_servers_test_input_schema_source.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004159_24_tests_mcp_servers_mdq_test_mdq_index_state_consistency.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004159_26_docs_10_adr_adr_02_01_019_platform-small-file-merge-policy.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004159_27_docs_22_mcp_mcp_07_tool_schema_export_policy.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004159_28_docs_22_mcp_mcp_04_04_mdq.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-235344_mcpboot004_merge-single-importer-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-002449
- **Evidence revision**: 25ba11b7aa566557f84eba6a9a532a95ba7d2eb2
- **Related target files**: `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/github/github_tools.py`, `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/shell/shell_tools.py`, `scripts/mcp_servers/mdq/indexer.py`, `scripts/mcp_servers/mdq/index_delete.py`, `scripts/mcp_servers/mdq/index_write.py`, `scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/cicd/cicd_credential.py`, `tools/_contract_manifests.py`, `tools/check_docstrings_baseline.txt`, `tests/shared/test_tool_constants.py`, `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`, `tests/mcp_servers/test_write_dangerous_audit.py`, `tests/mcp_servers/test_mcp_tool_schema_exports.py`, `tests/mcp_servers/conftest.py`, `tests/mcp_servers/github/test_github_tool_registry.py`, `tests/mcp_servers/test_tool_schema_contract.py`, `tests/mcp_servers/shell/test_shell_tool_schema.py`, `tests/mcp_servers/shell/test_readiness_agreement.py`, `tests/agent/_producer_registry.py`, `tests/mcp_servers/test_input_schema_source.py`, `tests/mcp_servers/mdq/test_index_delete.py`, `tests/mcp_servers/mdq/test_mdq_index_state_consistency.py`, `tests/mcp_servers/cicd/test_cicd_credential.py`, `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`, `docs/22_mcp/mcp_07_tool_schema_export_policy.md`, `docs/22_mcp/mcp_04_04_mdq.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/github/github_server.py` | 1 | AC-1 | `tests/mcp_servers/github/test_github_tool_registry.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/github/github_tools.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/shell/shell_server.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/shell/test_shell_tool_schema.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/mcp_servers/shell/shell_server.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/shell/test_shell_tool_schema.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/shell/shell_tools.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/indexer.py` | 1 | AC-1 | `tests/mcp_servers/mdq/test_index_delete.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/index_delete.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/index_write.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/cicd/cicd_server.py` | 1 | AC-1 | `tests/mcp_servers/cicd/test_cicd_credential.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/cicd/cicd_credential.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tools/_contract_manifests.py` | 1 | AC-2 | `tests/tools/test_check_contract_drift.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tools/check_docstrings_baseline.txt` | 1 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/shared/test_tool_constants.py` | 1 | AC-2 | `tests/shared/test_tool_constants.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | 1 | AC-2 | `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/test_write_dangerous_audit.py` | 1 | AC-2 | `tests/mcp_servers/test_write_dangerous_audit.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/test_mcp_tool_schema_exports.py` | 1 | AC-2 | `tests/mcp_servers/test_mcp_tool_schema_exports.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/conftest.py` | 1 | AC-2 | `tests/mcp_servers/test_mcp_dispatch.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/github/test_github_tool_registry.py` | 1 | AC-2 | `tests/mcp_servers/github/test_github_tool_registry.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/test_tool_schema_contract.py` | 1 | AC-2 | `tests/mcp_servers/test_tool_schema_contract.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/shell/test_shell_tool_schema.py` | 1 | AC-2 | `tests/mcp_servers/shell/test_shell_tool_schema.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/shell/test_readiness_agreement.py` | 1 | AC-2 | `tests/mcp_servers/shell/test_readiness_agreement.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/_producer_registry.py` | 1 | AC-2 | `tests/agent/test_tool_policy.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/test_input_schema_source.py` | 1 | AC-2 | `tests/mcp_servers/test_input_schema_source.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/mdq/test_index_delete.py` | 1 | AC-1 | `tests/mcp_servers/mdq/test_index_delete.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/mdq/test_mdq_index_state_consistency.py` | 1 | AC-1 | `tests/mcp_servers/mdq/test_mdq_index_state_consistency.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/cicd/test_cicd_credential.py` | 1 | AC-1 | `tests/mcp_servers/cicd/test_cicd_credential.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 2 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | 2 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/22_mcp/mcp_04_04_mdq.md` | 2 | AC-3 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004159 -->
