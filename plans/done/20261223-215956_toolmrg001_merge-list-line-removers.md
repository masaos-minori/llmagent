## Goal
- `tools/remove_list_lines.py` is the only tool that removes work-list lines, by exact name or by archived-procedure prefix.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other tool; rows of the `memo*.md` files.
- **Dependencies**: N/A: none.

## Background
The overlap group decisions of Plan wfimp013 are recorded in `tools/TOOL_DESCRIPTIONS.md` ("Overlap group decisions").

## Problem
Two tools remove list lines with two parsers.

## Reason for Change
The tool set is large and each extra member raises the cost of a format change.

## Implementation Intent
Add the prefix mode to the kept tool, move its tests, then delete the other tool and align the inventory.

## Requirements
- `REQ-001`: `remove_list_lines.py LIST_FILE --prefix P` removes every line containing `P`, and removes nothing unless each such line names a procedure present under `implementations/done/` and absent from its pending path; names and `--prefix` are mutually exclusive and one is required.
- `REQ-002`: `--dry-run` prints the change and writes nothing, in both modes.
- `REQ-003`: Name mode keeps its matching, messages, and exit codes.
- `REQ-004`: `tools/remove_memo_lines.py` and its test file are deleted.
- `REQ-005`: The tool inventory describes the merged tool and names no deleted file in backticks.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/remove_list_lines.py` | Modify: add the `--prefix` mode with the archived-only guard and `--dry-run`. | It only removes exact names. | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | `tools/remove_list_lines.py` `main`; `tools/remove_memo_lines.py` `_archived`, `main` (checked in Step 3) | `tests/tools/test_remove_list_lines.py` | Verified |
| `tests/tools/test_remove_list_lines.py` | Modify: add the prefix, guard, and dry-run cases. | The memo cases move here. | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | `tests/tools/test_remove_list_lines.py`; `tests/tools/test_remove_memo_lines.py` four cases (checked in Step 3) | itself | Verified |
| `tools/remove_memo_lines.py` | Delete the file. | Its behavior moves to the kept tool. | REQ-004; AC-4 | consumer scan finds only its test and itself (checked in Step 3) | `tests/tools/test_remove_memo_lines.py` | Verified |
| `tests/tools/test_remove_memo_lines.py` | Delete the file. | Its subject is deleted. | REQ-004; AC-4 | `tests/tools/test_remove_memo_lines.py` runs the deleted script (checked in Step 3) | itself | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: rewrite the rows of both tools and the overlap decision rows. | A backticked name of a missing tool fails the sync check. | REQ-005; AC-5 | `tools/check_tool_descriptions_sync.py` stale-name comparison; rows naming both tools (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_tool_descriptions_sync.py` | Shows how stale names are detected. | REQ-005 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): In prefix mode, an archived match is removed; one pending match leaves the file unchanged and exits 1; no match exits 1.
- `AC-2` (`REQ-002`): With `--dry-run` the file is unchanged in both modes.
- `AC-3` (`REQ-003`): The existing name-mode tests pass unchanged.
- `AC-4` (`REQ-004`): `rg -n 'remove_memo_lines' tools tests` returns only history text in the inventory.
- `AC-5` (`REQ-005`): `uv run python tools/check_tool_descriptions_sync.py` passes.

## Tests
- `REQ-001`, `REQ-002`: the four memo cases rewritten against the merged tool, plus the both-or-neither usage errors.
- `REQ-003`: the existing name-mode cases.

## Documentation Impact
N/A: no `docs/` file changes; the tool inventory is a target row.

## Assumptions
- The owner's work instruction of 2026-12-23 says to proceed with the recommended option on owner-confirmation items; the recommendation applied here is the Issue's own (merge and delete). The deletion is restorable with `git revert`.
- The guard applies to prefix mode only: name mode takes arbitrary work-list entries.
- Compatible with plan toolret002: both edit different rows of the inventory.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the owner-approval question is resolved in Assumptions. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/remove_list_lines.py` | Modify | Low | 2 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_remove_list_lines.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tools/remove_memo_lines.py` | Delete | Low | 2 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_remove_memo_lines.py` | Delete | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 150 | High (100% single author) | not applicable (not rsynced) |

## Design
Options: `names` (zero or more) or `--prefix`; `parser.error` when both or neither is given. The guard keeps the current logic, including substring matching of the prefix, so a prose line containing the prefix blocks the run. `DONE_DIR` stays relative to the working directory. Persisted schema check: not applicable. Consumer scan: no caller besides the two test files. Module size: both files are far under 32768 B.

## Implementation steps
1. **Phase 1: Add the prefix mode and its tests**
   - [ ] Add the mode and the cases (REQ-001, REQ-002, REQ-003; `tools/remove_list_lines.py`, `tests/tools/test_remove_list_lines.py`)
2. **Phase 2: Delete the merged tool and its tests**
   - [ ] Delete both files after the new tests pass (REQ-004; `tools/remove_memo_lines.py`, `tests/tools/test_remove_memo_lines.py`)
3. **Phase 3: Update the inventory**
   - [ ] Rewrite the rows (REQ-005; `tools/TOOL_DESCRIPTIONS.md`)

### Release units
**Unit**: merge | **Phases**: 2, 3 | **Reason**: the inventory sync check fails while a documented tool is deleted and its row remains

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tools/remove_list_lines.py` | Unit | `uv run pytest tests/tools/test_remove_list_lines.py -q` | pass | 10 passed together with the memo tests |
| all targets | Static | `uv run python tools/check_tool_descriptions_sync.py` | pass | No issues found |
| `tests/tools` | Unit | `uv run pytest tests/tools -n logical -q` | no new failure | 3871 passed |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: A memo instruction or habit still names the old tool. → **Mitigation**: no instruction file names it (consumer scan); the inventory states the replacement command.
- **Risk**: The guard is weakened during the move. → **Mitigation**: the four existing cases are ported before the old file is deleted.
- **Risk**: The inventory keeps a backticked deleted name. → **Mitigation**: write history mentions without backticks and run the sync check.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the prefix mode and its tests | Completed | — | 20261223-232517 |  |
| 2 | Delete the merged tool and its tests | Completed | — | 20261223-232517 |  |
| 3 | Update the inventory | Completed | — | 20261223-232517 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-222905_01_tools_remove_list_lines.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-222905_03_tools_remove_memo_lines.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-222905_05_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-213948_toolmrg001_merge-list-line-removers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-215956
- **Evidence revision**: 147f698874b8f6e9c86d1bb03e5b2413da7f2ff8
- **Related target files**: `tools/remove_list_lines.py`, `tests/tools/test_remove_list_lines.py`, `tools/remove_memo_lines.py`, `tests/tools/test_remove_memo_lines.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `tools/remove_list_lines.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_remove_list_lines.py` | Confirmed by repository evidence |
| REQ-002 | Implementation Intent | `tools/remove_list_lines.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_remove_list_lines.py` | Confirmed by repository evidence |
| REQ-003 | Implementation Intent | `tools/remove_list_lines.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_remove_list_lines.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/tools/test_remove_list_lines.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_remove_list_lines.py` | Confirmed by repository evidence |
| REQ-002 | Implementation Intent | `tests/tools/test_remove_list_lines.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_remove_list_lines.py` | Confirmed by repository evidence |
| REQ-003 | Implementation Intent | `tests/tools/test_remove_list_lines.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_remove_list_lines.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes | `tools/remove_memo_lines.py` | 2 | AC-4 | `tests/tools/test_remove_memo_lines.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes | `tests/tools/test_remove_memo_lines.py` | 2 | AC-4 | `tests/tools/test_remove_memo_lines.py` | Confirmed by repository evidence |
| REQ-005 | Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-5 | sync check | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-222905 -->
