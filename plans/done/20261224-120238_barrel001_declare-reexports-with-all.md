## Goal
- Strict mypy reports no `attr-defined` error under `scripts/`.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- `uv run mypy --no-namespace-packages --strict scripts/` reports 128 errors; 27 are `attr-defined`.
- The errors point at nine modules: `agent/tool_policy.py`, `audit_store/maintenance_protocol.py`, `mcp_servers/dispatch.py`, `mcp_servers/github/github_models_issues.py`, `mcp_servers/github/github_models_pull_requests.py`, `mcp_servers/mdq/indexer.py`, `mcp_servers/shell/shell_error_codes.py`, `rag/ingestion/crawler_utils.py`, `shared/mcp_health_contract.py`.
- `agent/context_budget_gate.py` has the single `comparison-overlap` error, tracked separately.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed 27 errors, but in nine modules; `shared/llm_types.py`, named by the Issue, is not among them.
- Not confirmed: the Issue's claim that these errors hide real ones; no real missing attribute was found.

## Problem
The errors hide any real missing-attribute error under strict checking.

## Reason for Change
The fix is mechanical and removes about a fifth of the strict errors.

## Implementation Intent
Declare the public surface of each re-exporting module.

## Requirements
- `REQ-001`: The 27 `attr-defined` errors are gone and the default mypy run stays clean.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_policy.py` | Modify: declare `__all__` including `RiskLevel`. | Strict mypy treats the import as private. | REQ-001; AC-1 | `RiskLevel` attr-defined error (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/audit_store/maintenance_protocol.py` | Modify: declare `__all__` including `ProtocolError`. | Strict mypy treats the import as private. | REQ-001; AC-1 | `ProtocolError` attr-defined error (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/mcp_servers/dispatch.py` | Modify: declare `__all__` including `DispatchResult`. | Strict mypy treats the import as private. | REQ-001; AC-1 | `DispatchResult` attr-defined error (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/mcp_servers/github/github_models_issues.py` | Modify: declare `__all__` including `IssueInfo`. | Strict mypy treats the import as private. | REQ-001; AC-1 | `IssueInfo` attr-defined error (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/mcp_servers/github/github_models_pull_requests.py` | Modify: declare `__all__` including `IssueInfo and PullRequestInfo`. | Strict mypy treats the import as private. | REQ-001; AC-1 | `IssueInfo and PullRequestInfo` attr-defined error (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/mcp_servers/mdq/indexer.py` | Modify: declare `__all__` including `RefreshSummary`. | Strict mypy treats the import as private. | REQ-001; AC-1 | `RefreshSummary` attr-defined error (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/mcp_servers/shell/shell_error_codes.py` | Modify: declare `__all__` including `UNEXPECTED_ERROR`. | Strict mypy treats the import as private. | REQ-001; AC-1 | `UNEXPECTED_ERROR` attr-defined error (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/rag/ingestion/crawler_utils.py` | Modify: declare `__all__` including `validate_url`. | Strict mypy treats the import as private. | REQ-001; AC-1 | `validate_url` attr-defined error (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/shared/mcp_health_contract.py` | Modify: declare `__all__` including `HEALTH_REASON_SERVER_UNAVAILABLE`. | Strict mypy treats the import as private. | REQ-001; AC-1 | `HEALTH_REASON_SERVER_UNAVAILABLE` attr-defined error (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_tool_descriptions_sync.py` | N/A | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Strict mypy shows no `attr-defined`; default mypy, ruff, lint-imports, and the full suite pass.

## Tests
- Static checks and the full suite.

## Documentation Impact
None: no behavior change.

## Assumptions
- The cited code is unchanged when implementation starts.
- The owner's `memo1.md` instruction of 2026-12-24 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_policy.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/audit_store/maintenance_protocol.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/dispatch.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/github/github_models_issues.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/github/github_models_pull_requests.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/mdq/indexer.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/shell/shell_error_codes.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/rag/ingestion/crawler_utils.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/shared/mcp_health_contract.py` | Modify | Low | N/A | N/A | rsynced |

## Design
Add `__all__` to the nine modules, listing every public name the module already provides to other modules plus the re-exported names. `__all__` changes only star imports; no module under `scripts/` star-imports these.

## Implementation steps
1. **Phase 1: Apply the changes and verify**
   - [ ] Apply the code, test, and document changes together (REQ-001; `scripts/agent/tool_policy.py`, `scripts/audit_store/maintenance_protocol.py`, `scripts/mcp_servers/dispatch.py`, `scripts/mcp_servers/github/github_models_issues.py`, `scripts/mcp_servers/github/github_models_pull_requests.py`, `scripts/mcp_servers/mdq/indexer.py`, `scripts/mcp_servers/shell/shell_error_codes.py`, `scripts/rag/ingestion/crawler_utils.py`, `scripts/shared/mcp_health_contract.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest --timeout=120 tests/mcp_servers/shell tests/agent/test_tool_policy.py` | pass | not run |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A name is missing from a new `__all__` → **Mitigation**: The strict run lists any missing name.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the changes and verify | Completed | — | 20261224-130220 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-121544_01_scripts_agent_tool_policy.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121544_02_scripts_audit_store_maintenance_protocol.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121544_03_scripts_mcp_servers_dispatch.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121544_04_scripts_mcp_servers_github_github_models_issues.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121544_05_scripts_mcp_servers_github_github_models_pull_requests.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121544_06_scripts_mcp_servers_mdq_indexer.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121544_07_scripts_mcp_servers_shell_shell_error_codes.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121544_08_scripts_rag_ingestion_crawler_utils.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121544_09_scripts_shared_mcp_health_contract.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-115027_barrel001_declare-reexports-with-all.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-120238
- **Evidence revision**: e406d112519eaa305550344d5c048bd549967ead
- **Related target files**: `scripts/agent/tool_policy.py`, `scripts/audit_store/maintenance_protocol.py`, `scripts/mcp_servers/dispatch.py`, `scripts/mcp_servers/github/github_models_issues.py`, `scripts/mcp_servers/github/github_models_pull_requests.py`, `scripts/mcp_servers/mdq/indexer.py`, `scripts/mcp_servers/shell/shell_error_codes.py`, `scripts/rag/ingestion/crawler_utils.py`, `scripts/shared/mcp_health_contract.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/tool_policy.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/maintenance_protocol.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/dispatch.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/github/github_models_issues.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/github/github_models_pull_requests.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/indexer.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/shell/shell_error_codes.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/ingestion/crawler_utils.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/mcp_health_contract.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-121544 -->
