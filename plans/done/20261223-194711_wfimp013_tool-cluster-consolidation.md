## Goal
- Each overlapping tool group has a recorded keep, merge, or delete decision.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Merging, deleting, behavior changes, unrelated unreferenced scripts.
- **Dependencies**: N/A: none.

## Background
Earlier triages already recorded keep decisions for several members; `tools/TOOL_DESCRIPTIONS.md` holds the inventory record.

## Problem
Overlap makes tool search noisy and format changes costly, and ten members have no test naming them.

## Reason for Change
Deciding once is cheaper than carrying each format change through a group.

## Implementation Intent
Record a decision table that starts from the earlier records; file follow-up issues for accepted merges or deletions.

## Requirements
- `REQ-001`: Every group (status writers, procedure closing, import scans, list trimmers) has a decision per member with evidence.
- `REQ-002`: A decision that differs from a recorded keep names that record and the new evidence.
- `REQ-003`: Every kept member without a test has a recorded reason or a follow-up issue for one.
- `REQ-004`: Accepted merges and deletions are filed as issues, not performed.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/TOOL_DESCRIPTIONS.md` | Modify by adding the group decision table to the inventory record. | No record compares the groups. | REQ-001, REQ-002, REQ-003, REQ-004; AC-1, AC-2, AC-3, AC-4 | `tools/TOOL_DESCRIPTIONS.md` inventory record; plans toolinv001, toolretire001, wfopt007, wfeff008 (by id) (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-192407_wfimp013_tool-cluster-consolidation.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The table covers every member named in the Issue that still exists.
- `AC-2` (`REQ-002`): No recorded keep is reversed without its reason.
- `AC-3` (`REQ-003`): The ten untested members each have an entry.
- `AC-4` (`REQ-004`): One issue per accepted merge or deletion exists under `issues/`.

## Tests
- `REQ-001` to `REQ-004`: review, and `uv run python tools/check_tool_descriptions_sync.py`.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Byte counts and timings are from this host on 2026-12-23 and serve as comparison values.
- Shared with Plan proctime001 (`tools/TOOL_DESCRIPTIONS.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp001 (`tools/TOOL_DESCRIPTIONS.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp011 (`tools/TOOL_DESCRIPTIONS.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp012 (`tools/TOOL_DESCRIPTIONS.md`): compatible: the two edit different rows, sections, or sentences.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 145 | High (100% single author) | not applicable (not rsynced) |

## Design
Default to keep: `rules/pipeline.md` keeps a tool whose use cannot be ruled out, and deletion needs the owner's approval. Before proposing a deletion, search `plans/done/` and `implementations/done/`. Untested one-shot repair tools get a recorded reason instead of new tests.

## Implementation steps
1. **Phase 1: Read the members and callers and record the table**
   - [ ] Read the members and callers and record the table (REQ-001, REQ-002, REQ-003; `tools/TOOL_DESCRIPTIONS.md`)
2. **Phase 2: File the follow-up issues**
   - [ ] File the follow-up issues (REQ-004; `tools/TOOL_DESCRIPTIONS.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tools/TOOL_DESCRIPTIONS.md` | Unit | `uv run python tools/check_tool_descriptions_sync.py` | pass | 163 scripts in `tools/` |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: A tool is judged unused although archived procedures rely on it. → **Mitigation**: search both archives and keep on doubt.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Read the members and callers and record the table | Completed | — | 20261223-214002 |  |
| 2 | File the follow-up issues | Completed | — | 20261223-214002 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-213948_01_tools_TOOL_DESCRIPTIONS.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-192407_wfimp013_tool-cluster-consolidation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-194711
- **Evidence revision**: aa0a1742a0dedcfdeb4d606b32050354eae92932
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `tools/TOOL_DESCRIPTIONS.md` | 1, 2 | AC-1, AC-2, AC-3, AC-4 | table review | Explicit in issue |
| REQ-002 | Constraints | `tools/TOOL_DESCRIPTIONS.md` | 1, 2 | AC-1, AC-2, AC-3, AC-4 | table review | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria | `tools/TOOL_DESCRIPTIONS.md` | 1, 2 | AC-1, AC-2, AC-3, AC-4 | table review | Explicit in issue |
| REQ-004 | Required Changes | `tools/TOOL_DESCRIPTIONS.md` | 1, 2 | AC-1, AC-2, AC-3, AC-4 | issue files | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-213948 -->
