## Goal
- The ADR-019 inventory states which candidates are done or rejected and the current mixin_base count.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Implement after agentboot004 and repl004 (same ADR) and after agentcmd005.

## Background
- It lists `commands/models.py` and `token_display.py`, which no longer exist, lists `cmd_tooling.py` for merging although cmdref008 rejected that, and states a stale importer count for `mixin_base` (8 recorded, 7 now).
- The candidate rows for `agent/mdq_rag_classifier.py`, `agent/services/routing_drift.py`, and `mcp_servers/cicd/cicd_service_init.py` also name files that were merged and deleted.

## Problem
The canonical inventory is stale.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Add dated entries in Implementation References; change neither the decision nor the measured tables, and merge nothing.

## Requirements
- `REQ-001`: Every candidate row whose file no longer exists is recorded as merged, and the cmd_tooling merge is recorded as rejected.
- `REQ-002`: The current mixin_base production importer count is recorded.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify: add a dated entry marking commands/models.py, token_display.py, mdq_rag_classifier.py, routing_drift.py, and cicd_service_init.py as merged, cmd_tooling.py as rejected per cmdref008, and mixin_base fan-in as re-scanned (7 expected). | The inventory is stale. | REQ-001, REQ-002; AC-1, AC-2 | git log --diff-filter=D; issues/done cmdref008 Decision; rg 'mixin_base import' scripts (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-003828_cmdref008_merge-cmd-tooling-module.md` | Rejection reason. | REQ-001 |
| `tools/scan_import_graph.py` | Importer counts must come from the graph scan. | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Each candidate path in the ADR table either exists under scripts/ or appears in a dated entry as merged.
- `AC-2` (`REQ-002`): The entry states the count reported by tools/scan_import_graph.py with its HEAD revision.

## Tests
- tests/tools/test_check_docs_consistency_checks.py

## Documentation Impact
This plan is the documentation change.

## Assumptions
- Dated entries are the ADR's established way to update the inventory.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Append after the last re-verification note.

## Implementation steps
1. **Phase 1: Record**
   - [ ] Add the entry. (REQ-001, REQ-002; `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | uv run pytest tests/tools/test_check_docs_consistency_checks.py -q | all pass | not run at plan time |
| changed files | Static | uv run python tools/run_validation_gates.py | no new finding | not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: The count differs at implementation time. → **Mitigation**: Use the scan result, not the expected value.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record | Completed | — | 20261224-015246 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003827_01_docs_10_adr_adr_02_01_019_platform-small-file-merge-policy.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234948_agentcmd003_update-small-merge-inventory.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-001749
- **Evidence revision**: f380b284440ad791ddfbdeba2111b9a5d6fa2048
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 1 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 1 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003827 -->
