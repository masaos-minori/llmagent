## Goal
- `view_workitem.py order` prints, for each row of a Plan's target table, the document that covers it (a companion row points to its parent row), and checks a work list against the Plan's row order, so batch completeness and work order are tool-checkable.

## Priority
Medium

## Scope
- **In-Scope**: Two options of `order` in `tools/view_workitem.py` (`--rows`, `--work-list`), their tests, and the catalog row.
- **Out-of-Scope**: Generating or updating work-list files; enforcing order at execution time; any change to the sibling resolution of `tools/detect_stale_references.py`; `tools/check_workitem_traceability.py` and `tools/check_plan_target_rows.py` (unchanged); a new finding category.
- **Dependencies**: N/A: none

## Background
In batch `20261222-200149` the work list named procedure files only, and row 06 (`tests/rag/test_rag_utils.py`) has no document of its own because it is a companion of procedure 01; confirming that no work was missing needed a manual cross-check against the Plan table. Verification on 2026-12-23: `tools/check_plan_target_rows.py` prints `companion: seq 6 ... <- row 1` but no covering document per row; `check_workitem_traceability.py --plan-coverage` printed `No findings` for that Plan and no mapping; `view_workitem.py order` already lists a Plan's procedures in `(phase, seq)` order but globs only `implementations/*.md`, so an archived batch prints `No procedures found`.

## Problem
From a filename-only work list a companion-covered row looks like missing work, and an execution order that deviates from the Plan's row order is noticed late, as a sibling-resolution failure.

## Reason for Change
The manual cross-check was paid in this batch and repeats for every multi-procedure batch.

## Implementation Intent
Host the report in `order`, the viewer that already owns "procedures of one Plan in order" (decided on 2026-12-23). `--rows` prints the row mapping from `implementations/` and `implementations/done/`; `--work-list PATH...` prints an informational `order` line for a list that is not in row order. Both stay read-only and leave the exit code unchanged.

## Requirements
- `REQ-001`: `order PLAN --rows` prints, per target row, its seq, its path, and the covering document, or `companion of row N`, or `uncovered`; it reads both `implementations/` and `implementations/done/`.
- `REQ-002`: `order PLAN --work-list PATH...` prints one `order` line per pair of listed procedures that is not in the Plan's row order and none for a list in row order; the exit code stays 0.
- `REQ-003`: `--format json` carries the same data, and the default `order` output is unchanged.
- `REQ-004`: The `view_workitem.py` catalog rows describe the two options.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/view_workitem.py` | Modify `cmd_order` and `build_parser` to add `--rows` and `--work-list` and the row mapping and order check | No tool prints the row-to-document mapping or checks a work list against the row order | `REQ-001`, `REQ-002`, `REQ-003` | `cmd_order` globs `implementations/*.md` and calls `order_procedures`; `_print_order` prints phases; the file is 24171 B of 32768 B (checked in Step 3) | `tests/tools/test_view_workitem.py` | Verified |
| `tests/tools/test_view_workitem.py` | Modify by adding `--rows` and `--work-list` cases | Each acceptance case needs a test | `REQ-001`, `REQ-002`, `REQ-003` | `order_repo` fixture and `_order_procedure` build a Plan with procedures; 59 tests pass (checked in Step 3) | itself | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify the two `view_workitem.py` rows | The catalog describes tool behavior | `REQ-004` | line of the `view_workitem.py` rows names `order` (checked in Step 3) | N/A: documentation of tools | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_workitem_plan_order.py` | `order_procedures`, `normalize_plan_path`, and `resolve_plan_file` are reused. | `REQ-001` |
| `tools/_workitem_markdown.py` | `target_rows` gives the rows with their 1-based seq. | `REQ-001` |
| `tools/check_plan_target_rows.py` | Holds the companion rule that the mapping must agree with. | `REQ-001` |
| `plans/done/20261222-190958_crawlrev005_file-url-predicate-residue.md` | The archived batch used as the acceptance case. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `order plans/done/20261222-190958_crawlrev005_file-url-predicate-residue.md --rows` shows row 6 as `companion of row 1` and every other row mapped to its procedure document.
- `AC-2` (`REQ-002`): A work list in non-seq order produces an `order` line; a seq-order list produces none; the exit code is 0 in both.
- `AC-3` (`REQ-003`): `--format json` holds the rows and the order lines; `order PLAN` without options prints as before.
- `AC-4` (`REQ-004`): The catalog rows describe both options.

## Tests
- `REQ-001`: a fixture Plan with a companion row: companion shown, uncovered row shown, a procedure under `done/` found, in `tests/tools/test_view_workitem.py`.
- `REQ-002`: an in-order list and an out-of-order list.
- `REQ-003`: the JSON form and the unchanged default output (existing `order` tests stay).
- `REQ-004`: `uv run python tools/check_tool_descriptions_sync.py` and `run_validation_gates.py` pass.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` row update only (`REQ-004`); no `docs/*.md` change.

## Assumptions
- A procedure's first path in `Related target files` is the row it covers; later paths are its companions (`templates/implementation-procedure.md`).
- The row order of the Plan's target table is the work order; a procedure's `seq` in its file name equals its row position.
- The order line is informational, as the issue recommends; it does not change the exit status.
- Overlap judgment (Step 8b): `tools/TOOL_DESCRIPTIONS.md` is also a target of the plan of wf001 (traceability citation); compatible, because that plan edits the rows of `check_workitem_traceability.py` and `_workitem_fields.py` and this plan edits the `view_workitem.py` rows.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: none | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/view_workitem.py` | Modify | Low | 6 | High | not applicable |
| `tests/tools/test_view_workitem.py` | Modify | Low | 5 | High | not applicable |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 142 | High | not applicable |

## Design
- Reuse `order_procedures` for the Plan-to-procedure match (it normalizes `plans/done/` to `plans/`); only the directory scan widens for `--rows`.
- Without the new options `cmd_order` keeps its scan of `implementations/*.md`, so the existing output and tests stay valid.
- The mapping uses each document's `Related target files` (first path covers its row, others are companions), not file-name text, so it agrees with `check_plan_target_rows.py`.
- Path A: direct verification of the three targets; `rg -n "cmd_order" tools tests` lists the tool and its tests only.

## Implementation steps
1. **Phase 1: Mapping and order report**
   - [ ] Add `--rows` and `--work-list` to `tools/view_workitem.py` (REQ-001, REQ-002, REQ-003).
   - [ ] Add the cases to `tests/tools/test_view_workitem.py` (REQ-001, REQ-002, REQ-003).
   - [ ] Update the catalog rows in `tools/TOOL_DESCRIPTIONS.md` (REQ-004).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| tools/view_workitem.py | Unit | `uv run pytest tests/tools/test_view_workitem.py` | all pass | 59 passed (2026-12-23) |
| archived batch | Integration | `uv run python tools/view_workitem.py order plans/done/20261222-190958_crawlrev005_file-url-predicate-residue.md --rows` | row 6 is `companion of row 1` | `No procedures found` without `--rows` (2026-12-23) |
| instructions | Gate | `uv run python tools/run_validation_gates.py` | no Fail | N/A: no baseline needed |

## Risks
- **Risk**: The mapping disagrees with the companion rule of `check_plan_target_rows.py` → **Mitigation**: the test fixture holds a companion row and the archived batch is the integration case.
- **Risk**: `view_workitem.py` grows past the module size ceiling → **Mitigation**: the addition is small (24171 B now, 32768 B ceiling); the tools size check runs in the gates.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Mapping and order report | Completed | — | 20261223-101909 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-101716_1_tools_view_workitem.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-101716_3_tools_TOOL_DESCRIPTIONS.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-093124_wf004_plan-row-mapping-order.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-100301
- **Evidence revision**: 4b6b9f6f6ad32e06c86e8b582e1c0e5c25490128
- **Related target files**: `tools/view_workitem.py`, `tests/tools/test_view_workitem.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: row-to-document mapping | `tools/view_workitem.py` | 1 | AC-1 | `tests/tools/test_view_workitem.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes: work-list order check | `tools/view_workitem.py` | 1 | AC-2 | `tests/tools/test_view_workitem.py` | Confirmed by repository evidence |
| REQ-003 | Constraints: parseable output | `tools/view_workitem.py` | 1 | AC-3 | `tests/tools/test_view_workitem.py` | Confirmed by repository evidence |
| REQ-001 | Acceptance Criteria: unit tests | `tests/tools/test_view_workitem.py` | 1 | AC-1 | `tests/tools/test_view_workitem.py` | Confirmed by repository evidence |
| REQ-002 | Acceptance Criteria: unit tests | `tests/tools/test_view_workitem.py` | 1 | AC-2 | `tests/tools/test_view_workitem.py` | Confirmed by repository evidence |
| REQ-003 | Constraints: parseable output | `tests/tools/test_view_workitem.py` | 1 | AC-3 | `tests/tools/test_view_workitem.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes: TOOL_DESCRIPTIONS update | `tools/TOOL_DESCRIPTIONS.md` | 1 | AC-4 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-101716 -->
