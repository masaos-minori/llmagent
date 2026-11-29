## Goal
- Make `tools/append_plan_work_items.py` accept the current Plan and procedure formats, so that `plan-to-implementation-procedure` Step 4 can use it as the preferred path.

## Priority
Medium

## Scope
- **In-Scope**: the three parser fixes (backticked `File Path`, release-unit phase, any backticked path in `Implementation steps`), the rule for a row covered by an earlier pass, tests for each, and the two documents that describe the tool's behavior (`workflow-edge.md` known-refusals text and `tools/TOOL_DESCRIPTIONS.md`).
- **Out-of-Scope**: loosening a coverage rule; the Step 4 sentence in `workflow.md` (flowopt003, already landed); new command-line options other than those named here.
- **Dependencies**: N/A: none. The edge section it updates exists in the repository (flowopt003 is archived).

## Background
- Evidence (checked in Step 2, `--dry-run` on a scratch copy of the archived Plan adrr003 with its procedures): the tool refuses every real row. `parse_target_rows` keeps the backticks of the `File Path` cell (`tools/append_plan_work_items.py:57-71`); `DOC_RELEASE_UNIT_RE` needs `(Phase N)` (`:43-45`) while documents carry `N/A: not part of a release unit` or a bare unit name (`templates/implementation-procedure.md`); `PATH_RE` lists seven top-level directories (`:46`); a row covered by an earlier pass has no document (`:187-206`).
- The test fixtures use unbackticked rows and `(Phase N)` (`tests/tools/test_append_plan_work_items.py:_target_row`, `_doc`), which is why the suite passes while real data fails.
- The Plan template declares units as `**Unit**: {name} | **Phases**: {N, N} | **Reason**: ...` under `### Release units` (`templates/plan.md`), and `plan-to-implementation-procedure` Step 3c copies the unit name when the row's citing step is listed in `Phases`.
- `main` has cyclomatic complexity D (26) (`radon cc`, checked in Step 5), so the added logic needs helper functions, not more branches in `main`.

## Problem
The tool cannot write the `Work Items Created` rows for a real Plan, so runs keep using a hand edit; `workflow-edge.md` currently lists the three refusal causes as known defects.

## Reason for Change
flowopt003 made the tool the preferred path; that only helps once it accepts current formats.

## Implementation Intent
Normalize the parsed values rather than loosen the checks: strip backticks from the row path, derive the phase check from the Plan's declared release units, find any backticked path in a step, and treat a row already covered by an archived or active document of the same Plan as covered.

## Requirements
- `REQ-001`: A target row's `File Path` is compared without its backticks.
- `REQ-002`: The phase check follows the Plan's `### Release units`: a document naming a unit requires that unit to be declared and that at least one phase citing its row be among the unit's `Phases`; a document with `N/A` requires that no citing phase belongs to a declared unit. The `Related Step` value stays the phases citing the row.
- `REQ-003`: Any backticked repository path in an `Implementation steps` item counts as a citation, whatever its top-level directory.
- `REQ-004`: A row with no document in this pass is covered when an existing document under `implementations/` or `implementations/done/` has this Plan as `Source plan` and the row's path as its target or a companion; otherwise it stays a finding.
- `REQ-005`: `workflow-edge.md` and `tools/TOOL_DESCRIPTIONS.md` describe the behavior after the fix; the known-refusal list is replaced by the remaining non-checks.
- `REQ-006`: The scratch run on the archived Plan adrr003 exits 0 and prints three rows; `main` is split so that no new branch is added to it.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/append_plan_work_items.py` | Modify: strip backticks, parse `### Release units`, widen the citation pattern, add the earlier-pass coverage rule, split `main` into helpers | The three parsers and the coverage rule refuse current formats | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-006`; AC-1 to AC-4, AC-6 | `parse_target_rows` at `:57-71`, `DOC_RELEASE_UNIT_RE` at `:43-45`, `PATH_RE` at `:46`, uncovered-row handling at `:187-206`; scratch dry-run output (checked in Step 2); 8808 B against the 24576 B gate (checked in Step 3) | `tests/tools/test_append_plan_work_items.py` | Verified |
| `tests/tools/test_append_plan_work_items.py` | Modify: switch fixtures to backticked rows and real release-unit lines; add one test per requirement | The fixtures encode the formats the tool wrongly expects (checked in Step 3) | `REQ-001` to `REQ-004`; AC-1 to AC-4 | `_target_row`, `_doc`, `PLAN_TEMPLATE` (checked in Step 3); 6 existing tests | `N/A: this row is the test file` | Verified |
| `skills/plan-to-implementation-procedure/workflow-edge.md` | Modify: replace the "Known refusals" paragraph of `### Step 4: append_plan_work_items.py` with the post-fix behavior | The paragraph names the defects this Plan fixes (checked in Step 3) | `REQ-005`; AC-5 | The section added by flowopt003; 9965 B, headroom 10515 B (checked in Step 3) | `N/A: skills file, checked by the skill checkers` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: update the two `append_plan_work_items.py` rows (release-unit rule, earlier-pass rows) | The rows describe the phase check by the old rule (checked in Step 3) | `REQ-005`; AC-5 | Inventory row and Work Items row beginning `append_plan_work_items.py` (checked in Step 3) | `N/A: documentation row, checked by check_tool_descriptions_sync.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure): one row per file, paths in backticks, rows in
implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `templates/plan.md` | The `### Release units` line format the parser reads | `REQ-002` |
| `templates/implementation-procedure.md` | The `Release unit` line and `### Companion test files` format of a document | `REQ-002`, `REQ-004` |
| `skills/plan-to-implementation-procedure/workflow.md` | Step 3c's unit-name rule and Step 4's checklist | `REQ-002`, `REQ-004` |
| `plans/done/20261128-172904_adrr003_adr013-invariant-coverage.md` | The scratch-run Plan (copied, not edited) | `REQ-006` |

## Acceptance Criteria
- AC-1 (`REQ-001`): a Plan whose `File Path` cells are backticked passes the target comparison.
- AC-2 (`REQ-002`): a document naming a declared unit, a document with `N/A`, a document naming an undeclared unit, and a row whose citing phase is in a unit but whose document says `N/A` each give the expected pass or finding.
- AC-3 (`REQ-003`): a row under `skills/` gets its citing phase.
- AC-4 (`REQ-004`): a row covered by an archived document of the same Plan is not reported as uncovered; a row covered by none still is.
- AC-5 (`REQ-005`): the edge section and both tool rows describe the new behavior; `tools/check_tool_descriptions_sync.py` and the skill checkers pass.
- AC-6 (`REQ-006`): the scratch run on the adrr003 copy exits 0 and prints three rows; `radon cc` of `main` is lower than before (26).

## Tests
- `REQ-001` to `REQ-004`: new tests in `tests/tools/test_append_plan_work_items.py`, one per requirement plus the negative cases of AC-2 and AC-4.
- `REQ-006`: the scratch run recorded in the Validation plan.

## Documentation Impact
Yes. `workflow-edge.md` and `tools/TOOL_DESCRIPTIONS.md` (`REQ-005`); `docs/*.md` is not affected.

## Assumptions
- Design decision (the Issue's `不明`): a row covered by an earlier pass is skipped rather than refused, because `plan-to-implementation-procedure` Step 3c already treats it as `Already implemented` and Step 4 counts it as covered. Alternative considered: keep refusing and add a flag; rejected, since it would make the preferred path fail on every resumed pass.
- Overlap (Step 8b): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the Plans adrr009 and adrr011; this Plan edits only the two `append_plan_work_items.py` rows, a compatible overlap.
- Companion judgment (plan-to-implementation-procedure Step 2, 2026-11-29): `tests/tools/test_append_plan_work_items.py` is a companion of the tool row (a `tests/` row of this Plan, named in exactly one other row's `Related Tests`, no design decision of its own), so 3 documents are generated for 4 rows. `tools/check_plan_target_rows.py` reports 0 companions for this Plan because it does not strip the backticks of the `File Path` cell (`cells[0].startswith("tests/")`); the judgment was made by hand.
- The tool keeps its command line; only `--dry-run` exists and none is added.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `radon cc` of `main` can be brought below its current value without changing its output | The split is not yet written | The implementation phase measures it; a result at or above 26 is reported, not hidden | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/append_plan_work_items.py` | Modify | Low: no importer (`rg`: only its test, the two documents, and the workflow text name it) | 2 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_append_plan_work_items.py` | Modify | Low: its own suite | 2 | High (100% single author) | not applicable (rsynced) |
| `skills/plan-to-implementation-procedure/workflow-edge.md` | Modify | Low: loaded only by Step 4 and the final report | 4 | High (100% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: inventory text | 87 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path B (4 target rows). Architecture: the tool imports only the standard library; no importer exists, so no layering contract applies. Dependency graph: callers are the workflow text and `tests/tools/test_append_plan_work_items.py`. Historical: 2 commits in 30 days on the tool and its test. Operational: no process, port, or lock is involved.
- Parsing: `parse_target_rows` strips backticks; a new `parse_release_units` maps unit name to phases from the `### Release units` lines; the document's unit is read from the `Release unit` line and is `None` for `N/A`; the citation pattern is "a backticked token containing `/`". A `covered_earlier` helper reads `Source plan` and `Related target files` of the documents under `implementations/` and `implementations/done/`, treating `plans/x.md` and `plans/done/x.md` as the same path.
- `main` is split into `collect_findings` and `render_rows`; behavior and exit codes stay (0 coverage holds, 1 a finding or an absent section).
- Consumer scan (Step 3): no symbol is renamed or removed and the command line is unchanged, so no consumer changes; the scan is `not affected: no importer`.
- Predictable fallout check (Step 3): module size not affected (8808 B, gate 24576 B; growth is a few hundred bytes); skill size: `workflow-edge.md` headroom 10515 B, the paragraph shrinks; pinned counts not affected (no test pins the tool's output length); tool inventory: the rows are edited, no row is added or removed; generated blocks not affected.
- Validation baseline (Step 5): `radon cc` `main` D (26), `parse_target_rows` B (8), `parse_phase_citations` B (7); bandit reports nothing on the file; diff-cover is `N/A: tools/ is not measured by --cov=scripts`.

## Implementation steps
1. **Phase 1: Tool and tests (`REQ-001` to `REQ-004`, `REQ-006`)**
   - [ ] Fix the parsers, add the coverage rule, and split `main` in `tools/append_plan_work_items.py` (`REQ-001` to `REQ-004`, `REQ-006`).
   - [ ] Update the fixtures and add the tests in `tests/tools/test_append_plan_work_items.py` (`REQ-001` to `REQ-004`).
2. **Phase 2: Edge section (`REQ-005`)**
   - [ ] Replace the "Known refusals" paragraph in `skills/plan-to-implementation-procedure/workflow-edge.md` (`REQ-005`).
3. **Phase 3: Tool rows (`REQ-005`)**
   - [ ] Update both rows in `tools/TOOL_DESCRIPTIONS.md` (`REQ-005`).
4. **Phase 4: Validation (`REQ-005`, `REQ-006`)**
   - [ ] Run the scratch dry-run on the adrr003 copy, the `tools/` validation sequence of `routing.md` "Adding a new tool", the skill checkers, and `tools/check_tool_descriptions_sync.py`; no deploy step, since no `scripts/` or `config/` file changes (`REQ-005`, `REQ-006`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/append_plan_work_items.py` | Unit | `uv run pytest tests/tools/test_append_plan_work_items.py`; `uv run ruff format`, `ruff check`, `mypy`, `bandit` on the file | all pass |
| `tools/append_plan_work_items.py` | Integration (scratch copy) | the dry-run on a scratch repository copy holding the adrr003 Plan and its three archived documents | exit 0, three rows |
| `tools/append_plan_work_items.py` | Complexity | `uv run radon cc tools/append_plan_work_items.py -s` | `main` below D (26) |
| `skills/plan-to-implementation-procedure/workflow-edge.md`, `tools/TOOL_DESCRIPTIONS.md` | Checkers | `tools/check_skill_size.py`, `check_skills_references.py`, `check_skills_heading_cycles.py`, `check_tool_descriptions_sync.py` | exit 0 |

## Risks
- **Risk**: the stricter unit rule refuses a pass that Step 3c allows (a row cited by a step that is in a unit while the document kept `N/A`) → **Mitigation**: that is the inconsistency the rule is meant to expose; the finding names the document, the phase, and the unit, and Step 4's checklist applies.
- **Risk**: skipping an earlier-pass row hides a row whose earlier document no longer matches the Plan → **Mitigation**: the skip requires the same `Source plan` and the row's path as target or companion, as Step 3c's `Already implemented` does; the scope check stays Step 3c's.
- **Risk**: the edge paragraph and the tool drift again → **Mitigation**: the paragraph states only what the tool does not check, not a dated defect list.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Tool and tests | Completed | — | 20261129-093806 |  |
| 2 | Edge section | Completed | — | 20261129-093806 |  |
| 3 | Tool rows | Completed | — | 20261129-093806 |  |
| 4 | Validation | Completed | — | 20261129-095600 | scratch run on the adrr003 copy exits 0 with 3 rows; ruff, mypy, bandit, skill checkers, tool-description sync pass; full suite only the 3 baselined git MCP failures |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261129-092933_01_tools_append_plan_work_items.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261129-092933_03_skills_plan-to-implementation-procedure_workflow-edge.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261129-092933_04_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261129-084626_flowopt014_append-work-items-current-formats.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261129-092431
- **Evidence revision**: 3610235ee5df6a2815aeba2a70522a06dbeaa612
- **Related target files**: `tools/append_plan_work_items.py`, `tests/tools/test_append_plan_work_items.py`, `skills/plan-to-implementation-procedure/workflow-edge.md`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background bullet 1; Required Changes 1 | `tools/append_plan_work_items.py` | 1 | AC-1 | new test | Confirmed by repository evidence |
| REQ-002 | Background bullets 1 and 2; Required Changes 1 | `tools/append_plan_work_items.py` | 1 | AC-2 | new tests | Confirmed by repository evidence |
| REQ-003 | Background bullet 3; Required Changes 1 | `tools/append_plan_work_items.py` | 1 | AC-3 | new test | Confirmed by repository evidence |
| REQ-004 | Background bullet 4; Required Changes 2 | `tools/append_plan_work_items.py` | 1 | AC-4 | new tests | Confirmed by repository evidence |
| REQ-006 | Required Changes 3; Acceptance Criteria 1; Constraints | `tools/append_plan_work_items.py` | 1, 4 | AC-6 | scratch run; `radon cc` | Derived from confirmed evidence |
| REQ-001 | Testing Expectations | `tests/tools/test_append_plan_work_items.py` | 1 | AC-1 | pytest | Explicit in issue |
| REQ-005 | Documentation Impact; flowopt003 Plan risk (edge paragraph goes stale) | `skills/plan-to-implementation-procedure/workflow-edge.md` | 2 | AC-5 | skill checkers | Derived from confirmed evidence |
| REQ-005 | Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-5 | `check_tool_descriptions_sync.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261129-092933 -->