## Goal
- The one-shot Execution Status row repair tool is removed and the inventory matches.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: rewriting archived procedure documents; every other tool.
- **Dependencies**: N/A: none.

## Background
The overlap group decisions of Plan wfimp013 are recorded in `tools/TOOL_DESCRIPTIONS.md` ("Overlap group decisions").

## Problem
It repairs damage from a bug that is already fixed and nothing names it.

## Reason for Change
The tool set is large and each extra member raises the cost of a format change.

## Implementation Intent
Delete the tool and remove or reword its inventory entries.

## Requirements
- `REQ-001`: `tools/fix_execution_status_rows.py` is deleted.
- `REQ-002`: The inventory has no Index row for it, records the retirement and its reason, and names it without backticks.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/fix_execution_status_rows.py` | Delete the file. | The damage it repairs no longer occurs. | REQ-001; AC-1 | no caller, test, or instruction file names it; a run over a copy of `implementations/done/` restores 0 descriptions (checked in Step 2) | N/A: no test exists | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: remove the Index row and reword the overlap decision row. | A backticked name of a missing tool fails the sync check. | REQ-002; AC-2 | `tools/TOOL_DESCRIPTIONS.md` Index and overlap rows; `tools/check_tool_descriptions_sync.py` (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `plans/done/20261223-183029_wfeff008_unused-tool-audit.md` | Records the earlier keep that this Plan changes. | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The file is absent and `rg -n 'fix_execution_status_rows' tools tests` shows only history text.
- `AC-2` (`REQ-002`): `uv run python tools/check_tool_descriptions_sync.py` passes.

## Tests
- `REQ-001`, `REQ-002`: the sync check and the `tests/tools` suite; no new test, because only a file is removed.

## Documentation Impact
N/A: no `docs/` file changes; the tool inventory is a target row.

## Assumptions
- The owner's work instruction of 2026-12-23 says to proceed with the recommended option on owner-confirmation items; the recommendation applied here is deletion. It is restorable with `git revert`.
- The wfeff008 keep was for the age of the file (under 30 days) only; the tool lifecycle rule retires a one-shot script once the tree state it rewrote is verified, which outranks the age.
- Compatible with plan toolmrg001: both edit different rows of the inventory.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the owner-approval question is resolved in Assumptions. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/fix_execution_status_rows.py` | Delete | Low | N/A | N/A | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | N/A | N/A | not applicable (not rsynced) |

## Design
Verification of the tree state: on a copy of `implementations/done/`, the tool changes 270 documents, all by mapping the legacy status `Done` to `Completed`, and restores no description. `check_workitem_structure.py --archived-status` reports nothing for those documents, so no check needs the mapping. Consumer scan: no candidate.

## Implementation steps
1. **Phase 1: Delete the tool**
   - [ ] Delete the file (REQ-001; `tools/fix_execution_status_rows.py`)
2. **Phase 2: Update the inventory**
   - [ ] Remove the Index row and reword the decision row (REQ-002; `tools/TOOL_DESCRIPTIONS.md`)

### Release units
**Unit**: retire | **Phases**: 1, 2 | **Reason**: the inventory sync check fails while a documented tool is deleted and its row remains

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| all targets | Static | `uv run python tools/check_tool_descriptions_sync.py` | pass | No issues found |
| `tests/tools` | Unit | `uv run pytest tests/tools -n logical -q` | no new failure | 3871 passed |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: 270 archived procedures keep the legacy `Done` status and no tool converts them afterwards. → **Mitigation**: no checker rejects them; the script is restorable from history if a later rule does.
- **Risk**: The deletion reverses a recorded keep. → **Mitigation**: the inventory records the new reason next to the decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the tool | Completed | — | 20261223-232505 |  |
| 2 | Update the inventory | Completed | — | 20261223-232505 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-222851_01_tools_fix_execution_status_rows.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-222851_02_tools_TOOL_DESCRIPTIONS.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-213948_toolret002_retire-status-row-repair.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-215956
- **Evidence revision**: 147f698874b8f6e9c86d1bb03e5b2413da7f2ff8
- **Related target files**: `tools/fix_execution_status_rows.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `tools/fix_execution_status_rows.py` | 1 | AC-1 | sync check | Explicit in issue |
| REQ-002 | Required Changes | `tools/TOOL_DESCRIPTIONS.md` | 2 | AC-2 | sync check | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-222851 -->
