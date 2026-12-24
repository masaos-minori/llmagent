## Goal
- An operator can recover `rag.sqlite` with `/session rag-recover [backup_path]`.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- `db_07_api_and_operations-recovery-and-reference.md` documents the Python call as the only procedure.

Adversarial verification (2026-12-24):
- Confirmed: `recover_corruption()` is reached only by `DbMaintenanceService` (session) and `RagMaintenanceService.recover()`, which has no caller.
- `/session recover` routes to the session store only. The `recover` job profile already requires confirmation, and `StoreTarget.RAG` routes exist for consistency, rebuild, and prune.
- `RagMaintenanceService.recover()` has no stop handling and no post-check, unlike `recover_session()`.
- `rag-pipeline-mcp` and ingestion open `rag.sqlite`; no exclusive-access mechanism exists, so the operator must stop them first.

## Problem
An operator cannot recover a corrupt rag.sqlite without writing Python.

## Reason for Change
The documentation audit of 2026-12-24 found this gap; it needs an owner decision or a new feature, so it was not fixed with the other findings.

## Implementation Intent
Expose the existing RAG recovery through the session command table, with the same confirmation and cancellation handling as session recovery.

## Requirements
- `REQ-001`: `/session rag-recover [backup_path]` runs `recover_corruption` for the RAG target after confirmation.
- `REQ-002`: The result reports a post-check, and a stopped run reports no postcondition.
- `REQ-003`: The documents state the command and that `rag-pipeline-mcp` and ingestion must be stopped first.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_session.py` | Modify: add the `rag-recover` route and update the dispatcher docstring. | The route table has no RAG recovery entry. | REQ-001; AC-1 | `rg 'rag-prune-vec' scripts/agent/commands` (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/agent/commands/command_defs_list.py` | Modify: add the subcommand to the `/session` definition and help. | Usage and unknown-subcommand errors are built from the definition. | REQ-001; AC-1 | the `/session` `CommandDef` (checked in Step 2) | `tests/agent/commands/test_command_defs.py` | Verified |
| `scripts/agent/services/rag_maintenance_service.py` | Modify: give `recover` a `stop` parameter and a post-check. | It has no caller, no stop handling, and no post-check. | REQ-001, REQ-002; AC-1, AC-2 | `rg 'def recover' scripts/agent/services` (checked in Step 2) | `tests/agent/services/test_rag_maintenance_persistence.py` | Verified |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify: add routing and confirmation cases. | No test covers RAG recovery from the command. | REQ-001; AC-1 | existing session command tests (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `tests/agent/services/test_rag_maintenance_persistence.py` | Modify: add restore, post-check, and stop cases. | The service method is untested for these. | REQ-002; AC-2 | existing RAG maintenance tests (checked in Step 2) | `tests/agent/services/test_rag_maintenance_persistence.py` | Verified |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Modify: replace the Python-only procedure with the command and the exclusive-access step. | The document records the missing command. | REQ-003; AC-3 | the `RAG data` bullet of section 9.7 (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify: add the command to the table. | The slash command reference lists every subcommand. | REQ-003; AC-3 | the `/session` table (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/recovery.py` | The function being exposed | REQ-001 |
| `scripts/agent/services/maintenance_jobs.py` | The confirm-level profile | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The command reaches the RAG target with the given backup path, and without confirmation it does not run.
- `AC-2` (`REQ-002`): A successful run reports `verified` from the re-run check.
- `AC-3` (`REQ-003`): db_07 and agent_07_07 describe the command; db_07 no longer says no command reaches RAG recovery.

## Tests
- Routing, confirmation, restore, post-check, and stop cases.

## Documentation Impact
db_07 and agent_07_07.

## Assumptions
- The recovery function itself is unchanged; ADR-008 allows restore only inside an operator-initiated call.
- The owner's `memo1.md` instruction of 2026-12-24 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_session.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/commands/command_defs_list.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/services/rag_maintenance_service.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/services/test_rag_maintenance_persistence.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Add a `rag-recover` route with `StoreTarget.RAG` and operation `recover` (already a confirm-level profile). `RagMaintenanceService.recover` gains the `stop` event, a `PRAGMA quick_check` post-check, and the verified fields, mirroring `recover_session`. `/session recover` is unchanged.

## Implementation steps
1. **Phase 1: Code, tests, and documents**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002, REQ-003; `scripts/agent/commands/cmd_session.py`, `scripts/agent/commands/command_defs_list.py`, `scripts/agent/services/rag_maintenance_service.py`, `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/services/test_rag_maintenance_persistence.py`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`, `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest --timeout=120 tests/agent/commands/test_agent_cmd_session.py tests/agent/services/test_rag_maintenance_persistence.py` | pass | not run |
| scripts/ | Static | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | pass | clean at HEAD |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: Restoring while another process writes `rag.sqlite` → **Mitigation**: The command keeps the operator requirement; the documents say to stop `rag-pipeline-mcp` and ingestion.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and documents | Completed | — | 20261224-105350 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-105052_01_scripts_agent_commands_cmd_session.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-105052_02_scripts_agent_commands_command_defs_list.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-105052_03_scripts_agent_services_rag_maintenance_service.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-105052_06_docs_41_db_db_07_api_and_operations-recovery-and-reference.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-105052_07_docs_23_agent_agent_07_07_cli-and-commands-slash-commands-session-mcp.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-095522_dbrec001_add-rag-recovery-command.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-104524
- **Evidence revision**: e67ed525a07f441060c1effb98971637596fdb5e
- **Related target files**: `scripts/agent/commands/cmd_session.py`, `scripts/agent/commands/command_defs_list.py`, `scripts/agent/services/rag_maintenance_service.py`, `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/services/test_rag_maintenance_persistence.py`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`, `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/commands/cmd_session.py` | 1 | AC-1 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/commands/command_defs_list.py` | 1 | AC-1 | `tests/agent/commands/test_command_defs.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/services/rag_maintenance_service.py` | 1 | AC-1, AC-2 | `tests/agent/services/test_rag_maintenance_persistence.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/services/rag_maintenance_service.py` | 1 | AC-1, AC-2 | `tests/agent/services/test_rag_maintenance_persistence.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/commands/test_agent_cmd_session.py` | 1 | AC-1 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/services/test_rag_maintenance_persistence.py` | 1 | AC-2 | `tests/agent/services/test_rag_maintenance_persistence.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | 1 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | 1 | AC-3 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-105052 -->
