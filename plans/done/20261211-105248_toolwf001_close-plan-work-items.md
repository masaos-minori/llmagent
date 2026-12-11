## Goal
- Make `close-plan` refuse to archive a Plan whose generated procedures are not recorded in `### Work Items Created`, and make `finalize_procedures.py` report a release-unit mismatch between a procedure and its Plan right after generation.

## Priority
Medium

## Scope
- **In-Scope**: a `close-plan` refusal for a remaining placeholder row when a procedure names the Plan, with a `--force --reason` override; the placeholder predicate; running the existing coverage and release-unit check from `finalize_procedures.py`; the two tool-description rows.
- **Out-of-Scope**: changing `append_plan_work_items.py` (it already exits 1 on a finding); `close-issue` and `close-implementation` behavior; writing the rows from `close-plan`; the plan-finalization helpers (planfin001) and the procedure generator (procspec001).
- **Dependencies**: Sequencing only: the procspec001 Plan also edits `tools/finalize_procedures.py` and its test, and the gitrename001, planfin001, and procspec001 Plans edit `tools/TOOL_DESCRIPTIONS.md` rows of other tools; this Plan lands first.

## Background
- In the binswap001 batch `append_plan_work_items.py` printed `FINDING: ... names unit binary-swap-report (Phases [1, 2]), the plan cites the row in [3, 5]` and returned 1 (`tools/append_plan_work_items.py` lines 279-280); the batch command chain did not stop on that exit code, `close-plan` ran, and the Plan moved with the template placeholder row still in `Work Items Created`. The rows were appended to the archived Plan afterwards.
- `cmd_close_plan` calls only `move_to_done` (`tools/manage_workitem_stage.py` lines 371-375); the module docstring lists extra refusals for `close-issue` (a non-Frozen Plan) and `close-implementation` (a `Pending` row) only (lines 8-30). The `close-plan` argument parser lives in `tools/_workitem_stage_parser.py` (lines 118-122), which the Issue did not name.
- `finalize_procedures.run` (lines 239-263) runs the stale, structure, and plan-coverage checks; the release-unit check is `_phase_findings` in `tools/append_plan_work_items.py` (lines 164-186), reached only through that tool. The same procedures passed `finalize_procedures` with `OK: 4 procedure(s) checked`.
- `tools/_workitem_items_table.py` has the table reader, `add_rows`, and `PLACEHOLDER_CELLS` (lines 29-95) but no predicate for "only the placeholder remains".
- `skills/plan-to-implementation-procedure/workflow.md` Step 4 requires the rows before the move.

## Problem
The rule that every generated procedure is recorded before the Plan moves is enforced only by the order of the executor's commands, and the release-unit mismatch is detected late.

## Reason for Change
A Plan archived without its procedure rows loses the link that later batch tools and coverage checks depend on. Both checks reuse existing code.

## Implementation Intent
Add the refusal to `close-plan` through a small predicate in the items-table module and the same `--force --reason` override shape the other subcommands use; reuse `append_plan_work_items.py --dry-run` from `finalize_procedures.py` instead of copying its logic. Write the fixtures first so they fail before the change.

## Requirements
- `REQ-001`: `close-plan` MUST exit 1 and move nothing when the Plan's `### Work Items Created` table holds only the placeholder row and at least one procedure in `implementations/` or `implementations/done/` names the Plan as Source plan; the message MUST name `append_plan_work_items.py`; `--force` with `--reason` overrides, and `--force` without `--reason` is an error.
- `REQ-002`: A Plan with recorded rows, or with no procedure naming it, MUST move exactly as before.
- `REQ-003`: `finalize_procedures.py` MUST run `append_plan_work_items.py <prefix> <plan> --dry-run` once per generation prefix of the Plan's non-archived procedures and report its findings as a failure (exit 1); archived procedures MUST be skipped.
- `REQ-004`: Exit codes and behavior of `close-issue`, `close-implementation`, `append_plan_work_items.py`, and the other checks of `finalize_procedures.py` MUST NOT change, and the two tool-description rows MUST describe the new behavior.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/tools/test_manage_workitem_stage.py` | Add fixtures for `close-plan`: refused with a placeholder row and a generated procedure, allowed with recorded rows, allowed with no procedures, allowed with `--force --reason` | No test covers a `close-plan` refusal; the new fixtures must fail first | REQ-001, REQ-002, REQ-004; AC-1, AC-2, AC-4 | `cmd_close_plan` (`tools/manage_workitem_stage.py` lines 371-375) calls only `move_to_done`; existing `close-plan` tests cover remote conflicts only (lines 605-660 of the test) (checked in Step 2) | `tests/tools/test_manage_workitem_stage.py` | Verified |
| `tools/_workitem_stage_parser.py` | Add `--force` and `--reason` to the `close-plan` subparser | The `close-plan` parser has only the commit-mode arguments (lines 118-122) | REQ-001; AC-1 | Lines 118-122 of the parser; `close-issue` defines the same two flags at lines 109-114 (checked in Step 2); size 7365 bytes | `tests/tools/test_manage_workitem_stage.py` | Verified |
| `tools/_workitem_items_table.py` | Add a reader that tells whether a Plan's Work Items Created table still holds only the placeholder row | `add_rows` knows `PLACEHOLDER_CELLS` but no public predicate exists for the close gate | REQ-001; AC-1 | `_table`, `add_rows`, and `PLACEHOLDER_CELLS` at lines 51-95; size 5223 bytes (checked in Step 3) | `tests/tools/test_manage_workitem_stage.py` | Verified |
| `tools/manage_workitem_stage.py` | Make `cmd_close_plan` refuse while the placeholder row remains and a procedure names the Plan, with the `--force --reason` override | `close-plan` has no check beyond the shared move checks; a Plan moved with the placeholder row | REQ-001, REQ-002, REQ-004; AC-1, AC-2, AC-4 | `cmd_close_plan` lines 371-375; docstring lines 8-30 list the extra refusals of the other subcommands; size 21198 bytes (checked in Step 2) | `tests/tools/test_manage_workitem_stage.py` | Verified |
| `tests/tools/test_finalize_procedures.py` | Add fixtures: a procedure naming the wrong release unit is reported; a consistent pass is not; archived procedures skip the check | The check does not exist in `finalize_procedures`; the fixture must fail first | REQ-003; AC-3 | `run` (`tools/finalize_procedures.py` lines 239-263) runs stale, structure, and coverage checks only (checked in Step 2) | `tests/tools/test_finalize_procedures.py` | Verified |
| `tools/finalize_procedures.py` | Run `append_plan_work_items.py --dry-run` per generation prefix and report its findings as a failure | `finalize_procedures` reported OK for procedures whose release unit disagreed with the Plan; the mismatch surfaced only at Step 4 | REQ-003; AC-3 | `append_plan_work_items._phase_findings` lines 164-186 produce the finding; `run_check`/`run_checker` run another tool (lines 93-97); size 10682 bytes (checked in Step 3) | `tests/tools/test_finalize_procedures.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Update the rows of `manage_workitem_stage.py` and `finalize_procedures.py` | The rows describe the old refusals and checks | REQ-004; AC-5 | Rows for both tools in the table (checked in Step 3) | N/A: documentation-only | Verified |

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
| `tools/append_plan_work_items.py` | Owns the release-unit and coverage findings that `finalize_procedures` will reuse through `--dry-run`; read, never edited | REQ-003 |
| `tools/_workitem_fields.py` | `source_plan` reads a procedure's Source plan, which the close gate uses to find the Plan's procedures | REQ-001 |
| `tools/check_workitem_traceability.py` | `--plan-coverage` already runs inside `finalize_procedures` and stays unchanged | REQ-003 |
| `skills/plan-to-implementation-procedure/workflow.md` | Step 4 requires the rows before the move and names the preferred tools; read to keep the tool behavior consistent with it | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): the placeholder-row fixture exits 1 with the named hint and the Plan stays in `plans/`; `--force --reason` moves it; `--force` alone exits 1.
- AC-2 (REQ-002): the recorded-rows and no-procedure fixtures move the Plan.
- AC-3 (REQ-003): a procedure naming the wrong release unit makes `finalize_procedures.py` exit 1 with the finding text; a consistent set passes; archived procedures are skipped.
- AC-4 (REQ-004): the existing tests of `close-issue`, `close-implementation`, and `append_plan_work_items.py` pass unchanged.
- AC-5 (REQ-004): `uv run python tools/check_tool_descriptions_sync.py` passes and the rows describe the new behavior.
- AC-6: ruff, mypy, bandit pass on each changed tool, and the tools size gate reports no regression.

## Tests
- `REQ-001`, `REQ-002`: fixtures in `tests/tools/test_manage_workitem_stage.py` using the existing `temp_git_repo` fixture, with a Plan, a procedure, and the placeholder or recorded row.
- `REQ-003`: fixtures in `tests/tools/test_finalize_procedures.py` with a Plan declaring a release unit and a procedure naming another.
- Mutation check: remove the new refusal and the new check, one at a time, and confirm the fixtures fail.
- Smoke run on a live archived Plan with `finalize_procedures.py --include-done` to confirm the archived skip.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` rows of `manage_workitem_stage.py` and `finalize_procedures.py` (REQ-004). No `docs/*.md` change; the skill text of Step 4 already describes the required order.

## Assumptions
- The override mirrors `close-issue`: `--force` requires `--reason`.
- `run_checker` runs `append_plan_work_items.py` as a subprocess because it is not one of the in-process tools; the dry run writes nothing.
- A procedure "names the Plan" when `_workitem_fields.source_plan` returns the Plan's base name, the same rule `find_procedures` uses.
- The generation prefix is the first 15 characters (`YYYYMMDD-HHMMSS`) of a procedure file name, as the tool's `prefix` argument expects.
- The procspec001 Plan edits other functions of `tools/finalize_procedures.py` and lands after this one (compatible, sequencing).
- Compatible overlap on `tools/TOOL_DESCRIPTIONS.md` with the gitrename001, planfin001, and procspec001 Plans: each edits a different tool's row; re-read the file before editing.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `close-plan` should write the rows itself instead of refusing | No maintainer statement | Refuse, as the other subcommands do; a separate Issue if the maintainer wants auto-write | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/tools/test_manage_workitem_stage.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tools/_workitem_stage_parser.py` | Modify | Medium: argument parser of the stage tool | 5 | High (100% single author) | not applicable (not rsynced) |
| `tools/_workitem_items_table.py` | Modify | Medium: shared by three work-item tools | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/manage_workitem_stage.py` | Modify | High: archival tool used by every pipeline phase | 8 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_finalize_procedures.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tools/finalize_procedures.py` | Modify | Medium: run for every Plan's procedures | 3 | High (100% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 133 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path B (7 target files), decided in Step 3. Architecture and dependency analysis: all tools import only the standard library and sibling `tools/` modules; `tools/manage_workitem_stage.py` imports `tools._workitem_items_table` and gains the predicate and a `finalize_procedures.find_procedures` call; `finalize_procedures` already imports `run_checker`, so no new dependency direction appears (checked in Step 3: `finalize_procedures` does not import `manage_workitem_stage`). `lint-imports` does not apply to `tools/`.
- Close gate: if the Plan text has a Work Items Created table whose only data row is a placeholder (`PLACEHOLDER_CELLS`) and `find_procedures(plan, root, include_done=True)` is non-empty, refuse with exit 1 unless the override holds. A Plan without the heading is treated as no gate.
- Finalize check: after the existing checks, group the non-archived procedures by prefix and run `append_plan_work_items.py <prefix> <plan> --dry-run`; a non-zero exit is reported through `_print_failures`.
- Sizes: `tools/manage_workitem_stage.py` 21198, `tools/finalize_procedures.py` 10682, `tools/_workitem_items_table.py` 5223, `tools/_workitem_stage_parser.py` 7365 bytes, all below the 32768-byte gate with no baseline row.
- Consumer scan: no symbol is renamed or removed; `_workitem_items_table` gains a function. Predictable fallout: `tools/TOOL_DESCRIPTIONS.md` rows (row 7); no covered instruction file gains text; `check_tool_descriptions_sync.py` checks the rows' existence.
- Python quality baseline: `radon cc`, `vulture`, and `bandit` run on each changed tool at implementation start; diff-cover is `N/A: coverage measures scripts/ only and no scripts/ file changes`.
- Historical analysis (30 days, commits across the tool set): see Affected areas; operational dependency inspection: no port or lock.

## Implementation steps
1. **Phase 1: close-plan fixtures**
   - [ ] Add the `close-plan` fixtures and confirm the refusal tests fail (REQ-001, REQ-002, REQ-004; `tests/tools/test_manage_workitem_stage.py`)
2. **Phase 2: close-plan flags**
   - [ ] Add `--force` and `--reason` to the `close-plan` subparser (REQ-001; `tools/_workitem_stage_parser.py`)
3. **Phase 3: placeholder reader**
   - [ ] Add the placeholder predicate (REQ-001; `tools/_workitem_items_table.py`)
4. **Phase 4: close-plan gate**
   - [ ] Refuse the move while the placeholder row remains and a procedure names the Plan; honor the override (REQ-001, REQ-002, REQ-004; `tools/manage_workitem_stage.py`)
5. **Phase 5: finalize fixtures**
   - [ ] Add the release-unit fixtures and confirm they fail (REQ-003; `tests/tools/test_finalize_procedures.py`)
6. **Phase 6: finalize check**
   - [ ] Run the coverage and release-unit dry run per prefix in `finalize_procedures` (REQ-003; `tools/finalize_procedures.py`)
7. **Phase 7: tool descriptions**
   - [ ] Update the two rows (REQ-004; `tools/TOOL_DESCRIPTIONS.md`)
8. **Phase 8: Verification**
   - [ ] Run the new tests, ruff, mypy, bandit on each changed tool, the tools size gate, a smoke run on a live Plan, and `uv run python tools/run_validation_gates.py` (REQ-001 to REQ-004; `tools/manage_workitem_stage.py`, `tools/finalize_procedures.py`). No file under `scripts/` or `config/` changes, so no deploy step is required.

### Release units
**Unit**: close-plan-gate | **Phases**: 1, 2, 3, 4 | **Reason**: the Phase 1 fixtures fail until Phases 2 to 4 land, and the flags, predicate, and gate depend on each other.
**Unit**: finalize-release-unit | **Phases**: 5, 6 | **Reason**: the Phase 5 fixtures fail until the Phase 6 check lands.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/manage_workitem_stage.py` and its helpers | Unit | `uv run pytest tests/tools/test_manage_workitem_stage.py tests/tools/test_manage_workitem_stage_new.py -q` | New fixtures fail before Phase 4, pass after |
| `tools/finalize_procedures.py` | Unit | `uv run pytest tests/tools/test_finalize_procedures.py tests/tools/test_append_plan_work_items.py -q` | New fixtures fail before Phase 6, pass after |
| The four changed tools | Lint, type, security, size | `uv run ruff check` and `uv run mypy` and `uv run bandit` on each file; `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`; `uv run python tools/check_tool_descriptions_sync.py` | No findings |
| Whole change | Gate runner | `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: the gate refuses a legitimate move (a Plan whose procedures were generated outside this pipeline) → **Mitigation**: the override with `--reason` exists, and a Plan with no procedure naming it is unaffected.
- **Risk**: `finalize_procedures` fails on archived or already executed procedures because the dry run requires `Pending` rows → **Mitigation**: the check is skipped for archived procedures and the fixture pins that.
- **Risk**: the extra subprocess slows `finalize_procedures` → **Mitigation**: one dry run per prefix, which is one in practice.
- **Risk**: the edit of `tools/manage_workitem_stage.py` collides with the gitrename001 or procspec001 work → **Mitigation**: they edit other files or other functions; this Plan lands first.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Add the close-plan fixtures in `tests/tools/test_manage_workitem_stage.py` | Completed | — | 20261211-113807 |  |
| 2 | Add `--force` and `--reason` in `tools/_workitem_stage_parser.py` | Completed | — | 20261211-113807 |  |
| 3 | Add the placeholder predicate in `tools/_workitem_items_table.py` | Completed | — | 20261211-113807 |  |
| 4 | Add the gate in `tools/manage_workitem_stage.py` | Completed | — | 20261211-113807 |  |
| 5 | Add the release-unit fixtures in `tests/tools/test_finalize_procedures.py` | Completed | — | 20261211-113807 |  |
| 6 | Add the check in `tools/finalize_procedures.py` | Completed | — | 20261211-113807 |  |
| 7 | Update the rows in `tools/TOOL_DESCRIPTIONS.md` | Completed | — | 20261211-113807 |  |
| 8 | Verification: tests, lint, type, bandit, size gate, validation gates | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-110058_01_tests_tools_test_manage_workitem_stage.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-110058_02_tools__workitem_stage_parser.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261211-110058_03_tools__workitem_items_table.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261211-110058_04_tools_manage_workitem_stage.py.md | 4,8 | Procedure | Completed | — | — |
| implementations/20261211-110058_05_tests_tools_test_finalize_procedures.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261211-110058_06_tools_finalize_procedures.py.md | 6,8 | Procedure | Completed | — | — |
| implementations/20261211-110058_07_tools_TOOL_DESCRIPTIONS.md.md | 7 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261211-104218_toolwf001_close-plan-work-items.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-105248
- **Evidence revision**: 836584277e06dd899e5a89b9e9226d0665fc19ac
- **Related target files**: `tests/tools/test_manage_workitem_stage.py`, `tools/_workitem_stage_parser.py`, `tools/_workitem_items_table.py`, `tools/manage_workitem_stage.py`, `tests/tools/test_finalize_procedures.py`, `tools/finalize_procedures.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes 1; Background (close-plan has no check) | `tests/tools/test_manage_workitem_stage.py` | 1 | AC-1, AC-2, AC-4 | `close-plan` fixtures; mutation check | Confirmed by repository evidence |
| REQ-002 | Issue Constraints 2 | `tests/tools/test_manage_workitem_stage.py` | 1 | AC-1, AC-2, AC-4 | Recorded-rows and no-procedure fixtures | Explicit in issue |
| REQ-004 | Issue Required Changes 3; Constraints 1 | `tests/tools/test_manage_workitem_stage.py` | 1 | AC-1, AC-2, AC-4 | Existing stage and procedure tests; `check_tool_descriptions_sync.py` | Explicit in issue |
| REQ-001 | Issue Required Changes 1; Background (close-plan has no check) | `tools/_workitem_stage_parser.py` | 2 | AC-1 | `close-plan` fixtures; mutation check | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes 1; Background (close-plan has no check) | `tools/_workitem_items_table.py` | 3 | AC-1 | `close-plan` fixtures; mutation check | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes 1; Background (close-plan has no check) | `tools/manage_workitem_stage.py` | 4, 8 | AC-1, AC-2, AC-4 | `close-plan` fixtures; mutation check | Confirmed by repository evidence |
| REQ-002 | Issue Constraints 2 | `tools/manage_workitem_stage.py` | 4, 8 | AC-1, AC-2, AC-4 | Recorded-rows and no-procedure fixtures | Explicit in issue |
| REQ-004 | Issue Required Changes 3; Constraints 1 | `tools/manage_workitem_stage.py` | 4, 8 | AC-1, AC-2, AC-4 | Existing stage and procedure tests; `check_tool_descriptions_sync.py` | Explicit in issue |
| REQ-003 | Issue Required Changes 2; Background (finalize_procedures checks) | `tests/tools/test_finalize_procedures.py` | 5 | AC-3 | Release-unit fixtures; mutation check | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes 2; Background (finalize_procedures checks) | `tools/finalize_procedures.py` | 6, 8 | AC-3 | Release-unit fixtures; mutation check | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes 3; Constraints 1 | `tools/TOOL_DESCRIPTIONS.md` | 7 | AC-5 | Existing stage and procedure tests; `check_tool_descriptions_sync.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-110058 -->
