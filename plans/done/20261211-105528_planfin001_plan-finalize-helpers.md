## Goal
- Let `check_evidence_freshness.py`, `generate_requirement_traceability.py`, and `fill_affected_areas.py` write their results into a Plan directly, so that a Plan can be finalized without hand edits or scratch scripts, while every tool keeps its print-only default.

## Priority
Medium

## Scope
- **In-Scope**: `record --write` for the Evidence revision; table creation and an optional column map for the Requirement Traceability generator; a `--blast` option for the Affected areas filler; the matching fixtures and tool-description rows.
- **Out-of-Scope**: wiring the writers into `tools/finalize_plan.py` (its docstring keeps it check-only, so it is not a target; a wrapper is a separate decision); changing the Plan template or the freeze rules; judging Blast Radius automatically.
- **Dependencies**: N/A: none. The tools are not targeted by another open Plan except through `tools/TOOL_DESCRIPTIONS.md`, where the toolwf001 and gitrename001 Plans edit other tools' rows (compatible).

## Background
- `check_evidence_freshness.py record PLAN` prints `- **Evidence revision**: <sha>` and returns 0 or 1 (`tools/check_evidence_freshness.py` lines 183-192); the line was pasted or substituted with `sed` for each of nine Plans finalized on 2026-12-11.
- `generate_requirement_traceability.py --insert` replaces only a placeholder row and otherwise raises `no placeholder row to replace` (`insert_rows`, lines 154-171); `build_rows` leaves the `Source Issue section or evidence` and `Status` cells empty by design (docstring line 10-11) and fills the test column from the target row's Related Tests.
- `fill_affected_areas.py` already writes rows with `--insert`, but `Blast Radius` is always the placeholder `TODO: author judgment` (docstring line 13, `PLACEHOLDER` line 54).
- `tools/finalize_plan.py` states that it never records the Evidence revision or fills Requirement Traceability or Affected areas (docstring), so those writes belong to their own tools.
- The scratchpad helpers used for these steps are not repository tools.

## Problem
Plan finalization needs four manual edits spread over three tools whose outputs must be merged by hand, repeated for every Plan.

## Reason for Change
`AGENTS.md` Global Rule 7 asks for an operation repeated three or more times to become a tool; it was repeated nine times in one session.

## Implementation Intent
Give each tool a write mode that edits only its own part of the Plan, atomically and with `--dry-run`, keep the default behavior unchanged, and leave the orchestration to the executor so that the check-only tool keeps its scope. The author-supplied values enter through explicit arguments or a JSON map, never through guessing.

## Requirements
- `REQ-001`: `check_evidence_freshness.py record --write PLAN` MUST replace the value of the `- **Evidence revision**:` line with the current `HEAD` and write the file atomically, MUST refuse (exit 1, nothing written) when the line is absent or when cited files are uncommitted, and MUST leave every other byte unchanged; without `--write` the output stays as today.
- `REQ-002`: `generate_requirement_traceability.py --insert` MUST create the table skeleton when the section has no data row, and `--columns FILE` (JSON keyed by Requirement ID with optional `source`, `status`, `test`) MUST fill only empty Source, Status, and `N/A` test cells and never overwrite a filled cell; an ID absent from the map keeps empty cells.
- `REQ-003`: `fill_affected_areas.py` MUST accept repeatable `--blast FILE=Low|Medium|High[: reason]`, replace the placeholder only for a file that is a row of the Plan, and refuse an unknown file or level; without `--blast` the output is unchanged.
- `REQ-004`: The three rows of `tools/TOOL_DESCRIPTIONS.md` MUST describe the write modes, and defaults, exit codes, and every other flag MUST NOT change.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/tools/test_check_evidence_freshness.py` | Add fixtures for `record --write`: replaces the revision value in place, refuses when the field is absent, refuses with uncommitted cited files, leaves other text untouched | No test covers a write mode | REQ-001; AC-1 | `record` prints the line only (`tools/check_evidence_freshness.py` lines 183-192) (checked in Step 2) | `tests/tools/test_check_evidence_freshness.py` | Verified |
| `tools/check_evidence_freshness.py` | Add `record --write` that patches the `- **Evidence revision**:` value of the document | The command prints a line that was pasted or substituted with `sed` for nine Plans | REQ-001; AC-1 | Lines 183-192 of the tool; size 7732 bytes (checked in Step 2) | `tests/tools/test_check_evidence_freshness.py` | Verified |
| `tests/tools/test_generate_requirement_traceability.py` | Add fixtures: a table skeleton is generated when the section has none or an empty one; a column map fills only empty Source, Status, and Test cells; existing rows are never overwritten | No test covers table creation or the map | REQ-002; AC-2 | `insert_rows` raises `no placeholder row to replace` (lines 154-171) and `build_rows` leaves Source and Status empty (lines 127-150) (checked in Step 2) | `tests/tools/test_generate_requirement_traceability.py` | Verified |
| `tools/generate_requirement_traceability.py` | Add table-skeleton generation when the section has no data row, and accept `--columns FILE` (JSON by Requirement ID) for the Source, Status, and Test cells | `--insert` refuses without a hand-added header and placeholder row, and the author columns are filled by hand | REQ-002; AC-2 | Same lines; size 8041 bytes (checked in Step 2) | `tests/tools/test_generate_requirement_traceability.py` | Verified |
| `tests/tools/test_fill_affected_areas.py` | Add fixtures: `--blast FILE=LEVEL[: reason]` replaces the placeholder for that file, an unknown file or level is refused, and no `--blast` keeps today's output | No test covers supplied Blast Radius values | REQ-003; AC-3 | `PLACEHOLDER` at line 54 and the docstring at line 13 (checked in Step 2) | `tests/tools/test_fill_affected_areas.py` | Verified |
| `tools/fill_affected_areas.py` | Add the repeatable `--blast FILE=LEVEL[: reason]` option | Blast Radius is always the `TODO: author judgment` placeholder and is replaced by hand | REQ-003; AC-3 | Lines 13 and 54; `build_arg_parser` lines 259-272; size 10426 bytes (checked in Step 2) | `tests/tools/test_fill_affected_areas.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Update the rows of the three tools | The rows describe print-only behavior | REQ-004; AC-4 | Rows of the three tools in the table (checked in Step 3) | N/A: documentation-only | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks.
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/finalize_plan.py` | Its docstring states that it never records the Evidence revision or fills Requirement Traceability or Affected areas, so it stays check-only and is not edited | REQ-001 |
| `templates/plan.md` | Defines the Evidence revision line, the Requirement Traceability columns, the Affected areas columns, and the `Blast Radius` values | REQ-002 |
| `templates/requirement-traceability.md` | Canonical columns of the table the generator writes | REQ-002 |
| `tools/_atomic_write.py` | Atomic write and `--dry-run` helpers the write modes reuse | REQ-001 |
| `skills/issue-to-plan/workflow.md` | Steps 5, 7, and 8 name the tools whose write modes are added | REQ-004 |

## Acceptance Criteria
- AC-1 (REQ-001): `record --write` updates a copy of a Plan's revision line, leaves the rest identical, and refuses on a missing line or a dirty cited file.
- AC-2 (REQ-002): a Plan with a bare `### Requirement Traceability` heading gets a complete table, and a column map fills the empty cells only.
- AC-3 (REQ-003): `--blast` values appear in the Affected areas rows; an unknown file or level exits non-zero; no flag keeps the old output.
- AC-4 (REQ-004): `uv run python tools/check_tool_descriptions_sync.py` passes and the rows describe the new options.
- AC-5: a copy of a live Plan can be finalized with the three tools and `finalize_plan.py` without a scratch script.
- AC-6: ruff, mypy, bandit pass on each changed tool and the tools size gate reports no regression.

## Tests
- `REQ-001` to `REQ-003`: fixtures in the three test modules, each failing before its tool change and passing after.
- Mutation check: revert one option at a time and confirm its fixtures fail.
- Smoke run (AC-5) on a copy of a frozen Plan from `plans/done/`.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` rows of the three tools (REQ-004). `skills/issue-to-plan/workflow.md` is not edited in this Plan; if the maintainer wants the Steps to name the new options, that edit is a separate change checked against `tools/check_skill_size.py --headroom` first.

## Assumptions
- `record --write` reuses the existing dirty-file refusal of `record` so a Plan never records a revision for uncommitted cited files.
- The JSON map is supplied by the caller at run time and is not stored next to the Plan; its format is `{"REQ-001": {"source": "...", "status": "...", "test": "..."}}` (UNK-01).
- `fill_affected_areas.py --insert` already exists, so `--blast` only supplies the Blast Radius value to that path.
- Compatible overlap on `tools/TOOL_DESCRIPTIONS.md` with the toolwf001, gitrename001, and procspec001 Plans: each edits other tools' rows; re-read the file before editing.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The map file format and whether a Markdown form (as `generate_issue_batch.py` uses) is preferred over JSON | No maintainer statement | Proceed with JSON keyed by Requirement ID; amend the Plan if the maintainer chooses another form | False |
| UNK-02 | Whether a thin wrapper that runs the three tools plus `finalize_plan.py` is wanted | No decision; `finalize_plan.py` is documented as check-only | Not planned here; a separate Issue if wanted | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/tools/test_check_evidence_freshness.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tools/check_evidence_freshness.py` | Modify | Medium: used by the plan and procedure freshness checks | 2 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_generate_requirement_traceability.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tools/generate_requirement_traceability.py` | Modify | Medium: used in Step 7 of every Plan | 2 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_fill_affected_areas.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tools/fill_affected_areas.py` | Modify | Medium: used in Step 5 of Path B Plans | 5 | High (100% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 133 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path B (7 target files), decided in Step 3. The three tools import only the standard library and sibling `tools/` helpers (`_atomic_write`, `_workitem_*`); no cycle is added. `lint-imports` does not apply to `tools/`.
- Evidence: `record --write` calls the existing dirty check and `HEAD` read, then rewrites the single line through `atomic_write_text`; `--dry-run` prints the intended diff (the shared `add_dry_run_argument`).
- Traceability: the table skeleton is the header and separator of `templates/requirement-traceability.md`; the column map is applied after `build_rows` and before the write, to empty cells only.
- Blast Radius: `--blast` values are parsed once, validated against the Plan's target rows and the three levels, and substituted for the placeholder in the rows `insert_rows` writes.
- Sizes: 7732, 8041, and 10426 bytes against the 32768-byte gate, no baseline rows; each addition is a few dozen lines.
- Consumer scan: no symbol is renamed or removed; the print-only paths keep their signatures. Predictable fallout: the three rows of `tools/TOOL_DESCRIPTIONS.md` (row 7); no covered instruction file changes; no pinned count.
- Python quality baseline for the three tools: measured at implementation start; diff-cover `N/A: no scripts/ change`.

## Implementation steps
1. **Phase 1: Evidence write mode**
   - [ ] Add the `record --write` fixtures, then the option (REQ-001; `tests/tools/test_check_evidence_freshness.py`)
2. **Phase 2: Evidence write mode implementation**
   - [ ] Patch the Evidence revision value in place and refuse on a missing field or uncommitted cited files (REQ-001; `tools/check_evidence_freshness.py`)
3. **Phase 3: Traceability fixtures**
   - [ ] Add the table-creation and column-map fixtures and confirm they fail (REQ-002; `tests/tools/test_generate_requirement_traceability.py`)
4. **Phase 4: Traceability generator**
   - [ ] Create the table when absent and apply `--columns` to empty cells only (REQ-002; `tools/generate_requirement_traceability.py`)
5. **Phase 5: Blast Radius fixtures**
   - [ ] Add the `--blast` fixtures and confirm they fail (REQ-003; `tests/tools/test_fill_affected_areas.py`)
6. **Phase 6: Blast Radius option**
   - [ ] Add `--blast` and validate its input (REQ-003; `tools/fill_affected_areas.py`)
7. **Phase 7: Tool descriptions**
   - [ ] Update the three rows (REQ-004; `tools/TOOL_DESCRIPTIONS.md`)
8. **Phase 8: Verification**
   - [ ] Run the new tests, ruff, mypy, bandit on each changed tool, the tools size gate, a smoke run that finalizes a copy of a live Plan end to end without a scratch script, and `uv run python tools/run_validation_gates.py` (REQ-001 to REQ-004; `tools/check_evidence_freshness.py`, `tools/generate_requirement_traceability.py`, `tools/fill_affected_areas.py`). No file under `scripts/` or `config/` changes, so no deploy step is required.

### Release units
**Unit**: evidence-write | **Phases**: 1, 2 | **Reason**: the Phase 1 fixtures fail until Phase 2 lands.
**Unit**: traceability-write | **Phases**: 3, 4 | **Reason**: the Phase 3 fixtures fail until Phase 4 lands.
**Unit**: blast-write | **Phases**: 5, 6 | **Reason**: the Phase 5 fixtures fail until Phase 6 lands.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| The three test modules | Unit | `uv run pytest tests/tools/test_check_evidence_freshness.py tests/tools/test_generate_requirement_traceability.py tests/tools/test_fill_affected_areas.py tests/tools/test_finalize_plan.py -q` | New fixtures fail before their phase and pass after |
| The three tools | Lint, type, security, size | `uv run ruff check`, `uv run mypy`, `uv run bandit` on each file; `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`; `uv run python tools/check_tool_descriptions_sync.py` | No findings |
| Whole change | Smoke and gates | Finalize a copy of a frozen Plan end to end; `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: a write mode corrupts a Plan → **Mitigation**: atomic writes, `--dry-run`, refusal on a missing target, and fixtures that compare every other byte.
- **Risk**: the column map overwrites an author's judgment → **Mitigation**: it fills empty cells only, pinned by a fixture.
- **Risk**: `record --write` records a revision for uncommitted evidence → **Mitigation**: it keeps the existing dirty-file refusal.
- **Risk**: the executor still needs the scratch glue for orchestration → **Mitigation**: accepted; orchestration stays outside the check-only `finalize_plan.py` (UNK-02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Add the `record --write` fixtures in `tests/tools/test_check_evidence_freshness.py` | Completed | — | 20261211-130207 |  |
| 2 | Add `record --write` in `tools/check_evidence_freshness.py` | Completed | — | 20261211-130207 |  |
| 3 | Add the traceability fixtures in `tests/tools/test_generate_requirement_traceability.py` | Completed | — | 20261211-130207 |  |
| 4 | Add table creation and `--columns` in `tools/generate_requirement_traceability.py` | Completed | — | 20261211-130207 |  |
| 5 | Add the `--blast` fixtures in `tests/tools/test_fill_affected_areas.py` | Completed | — | 20261211-131500 |  |
| 6 | Add `--blast` in `tools/fill_affected_areas.py` | Completed | — | 20261211-131500 |  |
| 7 | Update the rows in `tools/TOOL_DESCRIPTIONS.md` | Completed | — | 20261211-131754 |  |
| 8 | Verification: tests, lint, type, bandit, size gate, smoke run, validation gates | Completed | 20261211-111215 | 20261211-132444 | 88 passed across tests/tools/test_check_evidence_freshness.py, tests/tools/test_generate_requirement_traceability.py, tests/tools/test_fill_affected_areas.py, tests/tools/test_finalize_plan.py; ruff format and check, mypy, bandit pass on the three changed tools; tools size gate: no new violations; smoke run on an in-repo copy of a live Plan: check_evidence_freshness check then record --write (revision replaced with HEAD), generate_requirement_traceability --insert --columns (skeleton plus authored cells), fill_affected_areas --insert --blast (wrote the level and reason; exit 1 on an unknown file and an unknown level), finalize_plan pre-freeze (3 checks) and post-freeze (report-only overlap from the copy's own duplicate target); run_validation_gates.py fast mode: every reported gate Pass; check_workitem_traceability.py --plan-coverage: No findings. Finding: finalize_plan pre-freeze aborts because check_workitem_structure.py raises ValueError in relative_to(ROOT_DIR) for a document outside the repository, so a smoke copy must live under the repo root |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-111215_01_tests_tools_test_check_evidence_freshness.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-111215_02_tools_check_evidence_freshness.py.md | 2,8 | Procedure | Completed | — | — |
| implementations/20261211-111215_03_tests_tools_test_generate_requirement_traceability.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261211-111215_04_tools_generate_requirement_traceability.py.md | 4,8 | Procedure | Completed | — | — |
| implementations/20261211-111215_05_tests_tools_test_fill_affected_areas.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261211-111215_06_tools_fill_affected_areas.py.md | 6,8 | Procedure | Completed | — | — |
| implementations/20261211-111215_07_tools_TOOL_DESCRIPTIONS.md.md | 7 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261211-104223_planfin001_plan-finalize-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-105528
- **Evidence revision**: 836584277e06dd899e5a89b9e9226d0665fc19ac
- **Related target files**: `tests/tools/test_check_evidence_freshness.py`, `tools/check_evidence_freshness.py`, `tests/tools/test_generate_requirement_traceability.py`, `tools/generate_requirement_traceability.py`, `tests/tools/test_fill_affected_areas.py`, `tools/fill_affected_areas.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes 1; Background (record prints the line) | `tests/tools/test_check_evidence_freshness.py` | 1 | AC-1 | `record --write` fixtures; mutation check | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes 1; Background (record prints the line) | `tools/check_evidence_freshness.py` | 2, 8 | AC-1 | `record --write` fixtures; mutation check | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes 2; Background (insert refuses without a placeholder) | `tests/tools/test_generate_requirement_traceability.py` | 3 | AC-2 | Table and column-map fixtures; mutation check | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes 2; Background (insert refuses without a placeholder) | `tools/generate_requirement_traceability.py` | 4, 8 | AC-2 | Table and column-map fixtures; mutation check | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes 3; Background (Blast Radius is a placeholder) | `tests/tools/test_fill_affected_areas.py` | 5 | AC-3 | `--blast` fixtures; mutation check | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes 3; Background (Blast Radius is a placeholder) | `tools/fill_affected_areas.py` | 6, 8 | AC-3 | `--blast` fixtures; mutation check | Confirmed by repository evidence |
| REQ-004 | Issue Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | 7 | AC-4 | `check_tool_descriptions_sync.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-111215 -->
