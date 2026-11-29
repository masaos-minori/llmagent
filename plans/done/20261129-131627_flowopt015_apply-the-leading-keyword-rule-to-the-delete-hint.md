## Goal
- Stop `tools/fill_affected_areas.py` from reporting `Delete` for an existing file whose `Change Responsibility` merely mentions `delete` or `remove`, by classifying `Delete` only when the cell states a file deletion.

## Priority
Low

## Scope
- **In-Scope**: the Delete rule of `change_kind`, its tests, the before and after comparison over all Plans, and the `fill_affected_areas.py` row of `tools/TOOL_DESCRIPTIONS.md`.
- **Out-of-Scope**: the Create rule (flowopt004, landed); `tools/audit_plan_target_paths.py`; other `Change` values.
- **Dependencies**: N/A: none. flowopt004 has landed.

## Background
- Verified (Step 2): `DELETE_HINTS = ("delete", "remove")` is tested as a substring after the create rule (`tools/fill_affected_areas.py:62,96-103`). Over the 66 target rows of the active Plans, `change_kind` returns `Delete` for 7 rows and all 7 are existing files that are edited ("Modify: delete the post-commit `events.jsonl` append block", "Delete the line `...` (line `:127`)", and similar); none is a file deletion.
- The Issue's proposed fix, a leading-keyword rule, is not enough (checked in Step 2 against the filesystem over 8238 rows of all Plans): rows that start with `delete` or `remove` number 332, of which 235 (71%) name files that still exist ("Remove wrapper methods, move ...", "Remove fixture keys"). Measured precision, taking a missing path as a deletion: the current substring rule flags 619 rows (136 missing, 483 existing); the leading-keyword rule 332 (97 missing, 235 existing); a rule that needs the cell to state a file deletion flags 53 (43 missing, 10 existing).
- Rule chosen (Step 2): `Delete` when the cell starts (after non-letters) with `delete` or `remove` followed within five words by a file noun (`file`, `module`, `script`, `tool`, `shim`, `document`, `doc`, `test file`), or when the label is `Delete` (exactly, or followed by `:`, `(`, or a dash). Of the 10 flagged existing files, 5 are the exact label `Delete` on a file that was later recreated or kept, which the label rule accepts as the author's statement.
- The Issue's `不明` ("Remove X and add Y") is answered: it is `Modify` unless the cell names a file, because adding is a modification.
- Applied after flowopt004 (`is_create` is in the file), so the Create rule is not edited twice.

## Problem
The Delete hint is a substring flaw like the Create hint was, and writes a wrong `Change` and `N/A (new)`-style churn and bus factor for an edited file.

## Reason for Change
All 7 `Delete` rows of the active Plans are wrong; each needs a hand correction.

## Implementation Intent
Add one compiled pattern pair and an `is_delete(text)` function next to `is_create`, keep the Create-first precedence, and describe the rule in the tool row.

## Requirements
- `REQ-001`: `change_kind` returns `Delete` only when the lowercased cell matches `^[\W_]*(delete|remove)\b(\W+\w+){0,5}?\W+(file|module|script|tool|shim|document|doc|test file)\b` or the label pattern `^[\W_]*delete\b\s*([:(—-]|$)`; a create signal still wins, and every other cell is `Modify`.
- `REQ-002`: tests cover `Modify`: "Modify: remove the assertions", "Delete the line `x` (line `:127`)", "Remove wrapper methods", "delete the post-commit block", "Remove X and add Y"; and `Delete`: "Delete the module", "remove the shim", "Delete the file", "Delete: obsolete", "Delete"; the existing cases keep passing.
- `REQ-003`: the before and after comparison over all Plans is recorded (flagged counts 619 to 53; active Plans 7 to 0) and each difference class is justified.
- `REQ-004`: the `fill_affected_areas.py` row of `tools/TOOL_DESCRIPTIONS.md` states the Delete rule.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/fill_affected_areas.py` | Modify: replace the `DELETE_HINTS` substring test with `is_delete` | The substring test flags 483 existing files | `REQ-001`, `REQ-003`; AC-1, AC-3 | `DELETE_HINTS` at `:62`, `change_kind` at `:96-103`; 7 of 66 active rows wrong (checked in Step 2); 10.8 KB against the 24576 B gate (checked in Step 3) | `tests/tools/test_fill_affected_areas.py` | Verified |
| `tests/tools/test_fill_affected_areas.py` | Modify: extend the `test_change_kind` cases | The cases pin only whole-cell inputs (checked in Step 3) | `REQ-002`; AC-2 | parametrization at `:96-116` (checked in Step 3) | `N/A: this row is the test file` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: the Delete wording in the `fill_affected_areas.py` description row | The row says `delete`/`remove` is Delete without a position (checked in Step 3) | `REQ-004`; AC-4 | the row beginning `fill_affected_areas.py` with `plans/*.md` (checked in Step 3) | `N/A: documentation row, checked by check_tool_descriptions_sync.py` | Verified |

Rules: one row per file, paths in backticks, rows in implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/audit_plan_target_paths.py` | Uses only the create rule; unchanged | `REQ-001` |

## Acceptance Criteria
- AC-1 (`REQ-001`): the Delete rule is as stated and the Create precedence is unchanged.
- AC-2 (`REQ-002`): the listed cases pass.
- AC-3 (`REQ-003`): the active Plans give 0 `Delete` rows (from 7); over all Plans the flagged rows are listed by class (43 missing paths kept, 10 existing flagged, the rest to `Modify`).
- AC-4 (`REQ-004`): the row states the rule and `tools/check_tool_descriptions_sync.py` passes.

## Tests
- `REQ-001`, `REQ-002`: `tests/tools/test_fill_affected_areas.py` (all existing tests must pass).
- `REQ-003`: the comparison script of the implementation phase, same method as Step 2.

## Documentation Impact
Yes. The tool row (`REQ-004`); `docs/*.md` is not affected.

## Assumptions
- Design decision: a missing path is used only to evaluate the rule, never inside the tool (the Plan may name a file that does not exist yet).
- Overlap (Step 8b): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan edits one phrase of one row, a compatible overlap.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a bare `Delete` label on a file that still exists is a real deletion | The 5 archived cases are ambiguous | Accepted as the author's statement; the label rule is documented in the tool row | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/fill_affected_areas.py` | Modify | Low: used by `issue-to-plan` Path B Step 5 only | 2 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_fill_affected_areas.py` | Modify | Low: its own suite | 2 | High (100% single author) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: inventory text | 91 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path A (3 target rows, no interface or schema change). Direct verification: `is_delete(text)` sits beside `is_create`; `change_kind` becomes `Create` if `is_create`, `Delete` if `is_delete`, else `Modify`.
- Predictable fallout check: module size not affected (10.8 KB, gate 24576 B); skill size, pinned counts, and generated blocks not affected; tool inventory: one row edited.
- Validation baseline: `radon cc` of `change_kind` is A (4) (checked in Step 2); diff-cover is `N/A: tools/ is not measured by --cov=scripts`.

## Implementation steps
1. **Phase 1: Delete rule (`REQ-001`, `REQ-002`)**
   - [ ] Add `is_delete` and use it in `change_kind` in `tools/fill_affected_areas.py` (`REQ-001`).
   - [ ] Extend `test_change_kind` in `tests/tools/test_fill_affected_areas.py` (`REQ-002`).
2. **Phase 2: Tool row (`REQ-004`)**
   - [ ] Update the Delete wording in the `fill_affected_areas.py` row of `tools/TOOL_DESCRIPTIONS.md` (`REQ-004`).
3. **Phase 3: Validation (`REQ-003`, `REQ-004`)**
   - [ ] Re-run the before and after comparison, the `tools/` validation sequence of `routing.md` "Adding a new tool", and `tools/check_tool_descriptions_sync.py`; no deploy step, since no `scripts/` or `config/` file changes (`REQ-003`, `REQ-004`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/fill_affected_areas.py` | Unit | `uv run pytest tests/tools/test_fill_affected_areas.py`; `ruff`, `mypy`, `bandit` on both files | all pass |
| `tools/fill_affected_areas.py` | Corpus comparison | `change_kind` over the rows of all Plans before and after | active 7 to 0 Delete; classes listed |
| `tools/TOOL_DESCRIPTIONS.md` | Inventory sync | `uv run python tools/check_tool_descriptions_sync.py` | exit 0 |

## Risks
- **Risk**: a real deletion phrased without a file noun becomes `Modify` → **Mitigation**: the author states `Delete:` or names the file; 43 of 53 corpus deletions are kept, and a wrong `Modify` shows in review of the Affected areas table.
- **Risk**: the noun list is incomplete → **Mitigation**: the corpus comparison lists what changed, and the list is one constant.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete rule | Completed | — | 20261129-141438 |  |
| 2 | Tool row | Completed | — | 20261129-141438 |  |
| 3 | Validation | Completed | — | 20261129-143600 | comparison re-run on the final code matches the Plan; ruff, mypy, bandit, sync checker pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261129-140144_01_tools_fill_affected_areas.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261129-140144_03_tools_TOOL_DESCRIPTIONS.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261129-101701_flowopt015_apply-the-leading-keyword-rule-to-the-delete-hint.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261129-131627
- **Evidence revision**: 8ccd4ca267eea83e9231a6ffb029ad5e7e5b1687
- **Related target files**: `tools/fill_affected_areas.py`, `tests/tools/test_fill_affected_areas.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 1; Background (leading-keyword rule extended, see Background) | `tools/fill_affected_areas.py` | 1 | AC-1 | pytest; comparison | Confirmed by repository evidence |
| REQ-003 | Required Changes 2 | `tools/fill_affected_areas.py` | 3 | AC-3 | comparison | Explicit in issue |
| REQ-002 | Required Changes 3 | `tests/tools/test_fill_affected_areas.py` | 1 | AC-2 | pytest | Explicit in issue |
| REQ-004 | Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | 2 | AC-4 | `check_tool_descriptions_sync.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261129-140144 -->