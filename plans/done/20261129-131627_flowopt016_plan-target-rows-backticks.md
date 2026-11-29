## Goal
- Make `tools/check_plan_target_rows.py` read the Plan format `templates/plan.md` requires (backticked `File Path` cells), so it reports the companion test rows and the document count correctly, and make its output match what its docstring and tool row promise.

## Priority
Low

## Scope
- **In-Scope**: backtick stripping of the path cell, a 1-indexed `seq`, one output line per row, `,` and `;` as `Related Tests` separators, a new test module, and the two tool rows of `tools/TOOL_DESCRIPTIONS.md`.
- **Out-of-Scope**: the companion eligibility rules; the exit code (stays 0); the procedure generator.
- **Dependencies**: N/A: none.

## Background
- Reproduced (Step 2): on `plans/done/20261129-092431_flowopt014_append-work-items-current-formats.md` (backticked rows, one `tests/` row named by exactly one other row) the tool prints `companion test rows: 0` and `documents to generate: 4`; the correct answer is 1 and 3. Cause: `parse_rows` keeps the backticks of the path cell (`tools/check_plan_target_rows.py:22-44`), so `row["path"].startswith("tests/")` is false in `main` (`:47-77`), while the `Related Tests` side is stripped.
- Two more defects in the same file (found in Step 2, same parsing): `seq` is 0-indexed (`"seq": str(len(rows))` before the append), while a procedure's `seq` is the 1-indexed row position (`templates/plan.md`, `templates/implementation-procedure.md`), so `companion: seq 3 ... <- row 0` points at the wrong rows; and the output has no per-row lines although the docstring and the tool row (`tools/TOOL_DESCRIPTIONS.md` at the Work Items table) say it reports, per row, its `seq`, path, and `Related Tests` cell.
- `Related Tests` cells list tests with `,` in 26 of 281 recent cells and with `;` in 3 (checked in Step 2); the tool splits on `,` only.
- Effect on archived Plans (checked in Step 2): over 111 of the last 150 archived Plans that have procedures, the document count the tool reports equals the number of archived procedures for 56 Plans with the current code and 68 with the backtick fix; the remaining 43 differ for reasons outside the tool (rows already implemented in an earlier pass, partial passes, older Plans), so the acceptance is the reproduced Plan and the improvement, not equality.
- No test module exists for the tool (`ls tests/tools` shows none, checked in Step 3).

## Problem
The helper that `plan-to-implementation-procedure` Step 3 uses to count companions is wrong on the required Plan format, mis-numbers rows, and omits the per-row report.

## Reason for Change
A wrong document count sends the executor to a manual judgment on every Plan (it happened for the flowopt014 Plan).

## Implementation Intent
Normalize the parsed cells, number rows from 1, print the promised per-row lines, and add a test module.

## Requirements
- `REQ-001`: the path cell is compared without its backticks, so a backticked `tests/` row can be a companion.
- `REQ-002`: `seq` is the 1-indexed row position, in every output line.
- `REQ-003`: the tool prints one line per row in the form `row {seq} {path} | tests: {Related Tests cell}` before the summary lines; the exit code stays 0.
- `REQ-004`: `Related Tests` is split on `,` and `;`.
- `REQ-005`: a new test module covers a backticked Plan with one companion, an unbackticked Plan, a test row named by two rows (not a companion), the `itself` marker, a semicolon list, a duplicate `File Path`, and the 1-indexed seq.
- `REQ-006`: both tool rows describe the per-row lines and the 1-indexed seq; the flowopt014 Plan reports 1 companion and 3 documents.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_plan_target_rows.py` | Modify: strip backticks, 1-index `seq`, print per-row lines, split on `,` and `;` | The four parsing and output defects above | `REQ-001` to `REQ-004`; AC-1 to AC-4 | `parse_rows` at `:22-44`, `main` at `:47-77`; reproduction on the flowopt014 Plan (checked in Step 2); 2560 B (checked in Step 3) | `tests/tools/test_check_plan_target_rows.py` | Verified |
| `tests/tools/test_check_plan_target_rows.py` | Create: unit tests for the tool (new file) | No test module exists | `REQ-005`; AC-5 | `tests/tools/` holds one module per tool, none for this one (checked in Step 3) | `N/A: this row is the test file` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: the two `check_plan_target_rows.py` rows | The rows promise per-row output and do not state the seq base | `REQ-006`; AC-6 | the inventory row and the Work Items row beginning `check_plan_target_rows.py` (checked in Step 3) | `N/A: documentation row, checked by check_tool_descriptions_sync.py` | Verified |

Rules: one row per file, paths in backticks, rows in implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `skills/plan-to-implementation-procedure/SKILL.md` | The companion eligibility conditions the tool reports | `REQ-001` |
| `plans/done/20261129-092431_flowopt014_append-work-items-current-formats.md` | The reproduction Plan | `REQ-006` |

## Acceptance Criteria
- AC-1 (`REQ-001`): a backticked Plan reports its companion rows.
- AC-2 (`REQ-002`): the first row is `seq` 1 and a companion line names the owner row by its 1-indexed seq.
- AC-3 (`REQ-003`): one `row` line per target row precedes the summary; the exit code is 0.
- AC-4 (`REQ-004`): `tests/a.py; tests/b.py` names both tests.
- AC-5 (`REQ-005`): the listed cases pass; `ruff`, `mypy`, and `bandit` are clean.
- AC-6 (`REQ-006`): both rows are updated, `tools/check_tool_descriptions_sync.py` passes, and the flowopt014 Plan prints `companion test rows: 1` and `documents to generate: 3`.

## Tests
- `REQ-001` to `REQ-005`: `tests/tools/test_check_plan_target_rows.py` on temporary Plan files.
- `REQ-006`: the run on the flowopt014 Plan and the archived-Plan comparison of Step 2 (the match count must not fall below 68 of 111).

## Documentation Impact
Yes. The two tool rows (`REQ-006`); `docs/*.md` is not affected.

## Assumptions
- Printing per-row lines changes the tool's output; its only consumer is a person or an agent reading it in `plan-to-implementation-procedure` Step 3 (`rg` finds no script that parses it).
- Design decision: splitting on `;` as well is safe because a test path never contains `;`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Why 43 of 111 archived Plans differ from the reported document count | Per-Plan causes were not traced | Out of this Plan; the reasons listed in Background are outside the tool | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_plan_target_rows.py` | Modify | Low: read-only helper with no importer | 1 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_check_plan_target_rows.py` | Create | Low: its own suite | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: inventory text | 91 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path A (3 target rows, no interface or schema change). Direct verification: the fixes are in `parse_rows` (`path` stripped, `seq` from 1) and `main` (a loop printing one line per row, a split on `[,;]`).
- Predictable fallout check: module size not affected (2.5 KB, gate 24576 B); skill size, pinned counts, and generated blocks not affected; tool inventory: two rows edited, none added.
- Validation baseline: `N/A: tools/ is not measured by --cov=scripts`.

## Implementation steps
1. **Phase 1: Tool and tests (`REQ-001` to `REQ-005`)**
   - [ ] Fix the parsing and output in `tools/check_plan_target_rows.py` (`REQ-001` to `REQ-004`).
   - [ ] Create `tests/tools/test_check_plan_target_rows.py` (`REQ-005`).
2. **Phase 2: Tool rows (`REQ-006`)**
   - [ ] Update the two rows in `tools/TOOL_DESCRIPTIONS.md` (`REQ-006`).
3. **Phase 3: Validation (`REQ-005`, `REQ-006`)**
   - [ ] Run the `tools/` validation sequence of `routing.md` "Adding a new tool", the flowopt014 reproduction, the archived-Plan comparison, and `tools/check_tool_descriptions_sync.py`; no deploy step, since no `scripts/` or `config/` file changes (`REQ-005`, `REQ-006`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/check_plan_target_rows.py` | Unit | `uv run pytest tests/tools/test_check_plan_target_rows.py`; `ruff`, `mypy`, `bandit` on both files | all pass |
| `tools/check_plan_target_rows.py` | Reproduction and comparison | the tool on the flowopt014 Plan; the 111-Plan document-count comparison | 1 companion, 3 documents; at least 68 of 111 match |
| `tools/TOOL_DESCRIPTIONS.md` | Inventory sync | `uv run python tools/check_tool_descriptions_sync.py` | exit 0 |

## Risks
- **Risk**: the added per-row lines break a reader that expects the old output → **Mitigation**: no script parses it (`rg`), and the summary lines keep their text and order.
- **Risk**: the 1-indexed seq confuses someone used to the old numbers → **Mitigation**: it now equals the procedure `seq`, and the tool row says so.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Tool and tests | Completed | — | 20261129-141445 |  |
| 2 | Tool rows | Completed | — | 20261129-141445 |  |
| 3 | Validation | Completed | — | 20261129-143600 | reproduction and comparison hold; ruff, mypy, bandit, sync checker pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261129-140147_01_tools_check_plan_target_rows.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261129-140147_03_tools_TOOL_DESCRIPTIONS.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261129-101701_flowopt016_plan-target-rows-backticks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261129-131627
- **Evidence revision**: 8ccd4ca267eea83e9231a6ffb029ad5e7e5b1687
- **Related target files**: `tools/check_plan_target_rows.py`, `tests/tools/test_check_plan_target_rows.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 1; Background | `tools/check_plan_target_rows.py` | 1 | AC-1 | unit tests | Explicit in issue |
| REQ-002 | Evidence (seq 0-indexed, found in Step 2) | `tools/check_plan_target_rows.py` | 1 | AC-2 | unit tests | Confirmed by repository evidence |
| REQ-003 | Docstring and tool row promise per-row output (found in Step 2) | `tools/check_plan_target_rows.py` | 1 | AC-3 | unit tests | Confirmed by repository evidence |
| REQ-004 | Related Tests separators (found in Step 2) | `tools/check_plan_target_rows.py` | 1 | AC-4 | unit tests | Confirmed by repository evidence |
| REQ-005 | Required Changes 2 | `tests/tools/test_check_plan_target_rows.py` | 1 | AC-5 | pytest | Explicit in issue |
| REQ-006 | Acceptance Criteria 1; Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | 2 | AC-6 | `check_tool_descriptions_sync.py`; reproduction | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261129-140147 -->