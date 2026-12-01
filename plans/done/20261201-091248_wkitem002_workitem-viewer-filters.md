## Goal
- Make `tools/view_workitem.py` the one read-only entry point that answers every question `tools/manage_workitem_stage.py list` and `show` answer today: filter plans and procedures by status, list one Plan's procedures in Plan phase order with gated and uncited markers, report release units, and read the same section from several work items in one call, without changing any existing viewer output for existing flags.

## Priority
Medium

## Scope
- **In-Scope**: `list --status` and `list --priority`; a Plan-order listing of one Plan's procedures; release-unit reporting for procedures; `show` over several paths and several sections; moving the phase-order logic that `manage_workitem_stage.py list --plan --order` uses into a shared helper module that both tools import; tests for each; the `tools/TOOL_DESCRIPTIONS.md` rows.
- **Out-of-Scope**: removing or deprecating `manage_workitem_stage.py list` / `show` (the sibling issue "retire-stage-list-show", id wkitem003); the index cache (the sibling issue "workitem-index-cache", id wkitem001); any change to `close-*`, `set-status`, `set-step-status`, `detect-stale`, or `detect-unexecuted-archive`; a dashboard or any new lineage view.
- **Dependencies**: This Plan waits for nothing. It blocks the issue "retire-stage-list-show" (wkitem003), which retires the `manage_workitem_stage.py` read commands and must land after this one. It is related to, but does not block, the issue "workitem-index-cache" (wkitem001): if the cache lands first, the new `Item` field added here needs a cache schema version bump.

## Background
Two read-only entry points overlap. `tools/view_workitem.py` covers issues, plans, and procedures, open and archived, with `list`, `trace`, and `show --section`. `tools/manage_workitem_stage.py` also has `list` and `show`, limited to plans and procedures, with behaviors the viewer lacks: `list --status` (substring match on the status summary, output grouped by status), `Unit:` grouping of procedures by release unit, `list --plan PLAN --order` (procedures of one Plan in Plan phase order, `[gated]` marker, a warning for a procedure no Plan step cites), and `show` printing the `### Execution Status` table plus a `Release unit:` line.

Corrected understanding from Step 2: the Issue says the status text sources of the two tools differ and that equivalence "must be checked, not assumed". Both tools read the status from the same function, `status_summary` in `tools/_workitem_status_table.py` (the viewer in `read_item`, the stage tool in `_get_status_from_file`), so the status strings are identical by construction. The remaining differences are: the stage tool resolves `plans/` and `implementations/` relative to the current directory while the viewer resolves them from `--root`; the stage tool defaults to plans and procedures while the viewer defaults to all kinds; the stage tool skips an item whose status is `None` while the viewer reports an empty status; and the stage tool groups output by status. The live-tree comparison in the Acceptance Criteria still runs, as the check that these differences are the only ones.

## Problem
A reader who wants "all open procedures that are `Pending`" or "the Execution Status of these five procedures" must use a different tool, with different path handling and output shape, from the one used to search issues and plans, or must call `show` once per file. The phase-order logic and the release-unit grouping exist only inside the stage tool, so the viewer cannot answer those questions at all.

## Reason for Change
The sibling issue that retires the stage tool's read commands can only land once the viewer covers what those commands provide. Nothing is time-critical, so the priority stays Medium.

## Implementation Intent
- Add `--status` and `--priority` filters to `view_workitem.py list`, with the same matching rule as `manage_workitem_stage.py list --status` (substring of the status summary).
- Move the phase-order logic out of `manage_workitem_stage.py` into a new shared helper module that does not import from `manage_workitem_stage.py`, so the later retirement stays possible. `manage_workitem_stage.py` imports the helpers from the new module until it is retired; its output stays byte-identical.
- Add a new `order PLAN` subcommand to the viewer that reproduces the semantics of `list --plan --order`, root-relative, with text and JSON output.
- Add release-unit information to the viewer for procedures that declare one.
- Let `show` take several paths and several `--section` names, with identical single-path single-section output.
- All new behavior is additive; existing flags keep their text output and exit codes.

## Requirements
- `REQ-001`: The phase-order logic of `manage_workitem_stage.py list --plan --order` MUST live in a shared helper module that does not import `manage_workitem_stage.py`; the stage tool MUST import it from there and keep its current output byte-identical.
- `REQ-002`: `view_workitem.py list` MUST accept `--status TEXT` (keep items whose status summary contains TEXT; items with no status are dropped) and `--priority VALUE` (keep items whose `## Priority` first line equals VALUE, case-insensitive; items with no Priority are dropped).
- `REQ-003`: The viewer MUST provide an `order PLAN` subcommand that lists the procedures whose `Source plan` is PLAN in Plan phase order, marks gated procedures, warns on stderr for a procedure no Plan step cites, finds a Plan under `plans/` or `plans/done/`, resolves paths from `--root`, and supports `--format text|json`.
- `REQ-004`: The viewer MUST report a procedure's release unit: a `release_unit` key in `list` JSON (empty when none), a `--by-unit` flag that groups the `list` text output under `Unit:` lines per Plan, and a `Release unit:` line after the table when `show` prints the `Execution Status` section of a procedure that declares one.
- `REQ-005`: `show` MUST accept several paths and several `--section` names in one call, print every found section, report each missing file or section on stderr without stopping, and exit with the code defined in Design; a single path with a single section MUST behave exactly as before.
- `REQ-006`: Every existing `view_workitem.py` flag and its text output and exit codes MUST stay unchanged, and `manage_workitem_stage.py`'s tests MUST pass unchanged.
- `REQ-007`: Each new behavior MUST have tests, and the viewer's result for `--status` and for plan order MUST be compared with the stage tool's on the live tree.
- `REQ-008`: `tools/TOOL_DESCRIPTIONS.md` MUST describe the new flags, the `order` subcommand, multi-section `show`, and the new helper module, and `tools/check_tool_descriptions_sync.py` MUST pass.

## Implementation Target Files
**Freeze status**: Frozen (set to `Frozen` only once `issue-to-plan` Step 8's
Implementation Target Files Validation passes — see `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/_workitem_plan_order.py` | create: shared pure helpers for Plan phase order (phase map, phase of targets, plan path normalization and lookup, gated and source-plan helpers) | New file. The helpers are private to `manage_workitem_stage.py` today; the viewer needs them without importing the stage tool. | REQ-001, REQ-003; AC-01, AC-03 | `_plan_phase_map`, `_phase_of_targets`, `_normalize_plan_path`, `_resolve_plan_file`, `_procedure_is_gated`, `_source_plan_path`, `_NO_PHASE`, `_PHASE_LINE_RE` are defined in `tools/manage_workitem_stage.py` and referenced only there (`scan_change_consumers.py` found two direct candidates, both in that file) (checked in Step 3) | `tests/tools/test_workitem_plan_order.py` | Verified |
| `tests/tools/test_workitem_plan_order.py` | create: unit tests of the helper module | New file, companion test of the helper row. | REQ-001, REQ-007; AC-01, AC-07 | Existing plan-order tests drive the logic only through `manage_main(["list", "--plan", ..., "--order"])` in `tests/tools/test_manage_workitem_stage.py`; no test imports the private helpers (checked in Step 3) | `tests/tools/test_workitem_plan_order.py` | Verified |
| `tools/manage_workitem_stage.py` | modify: import the phase-order helpers from the new module and delete the local copies; `cmd_list_order` output unchanged | Avoid two copies of the logic; keep the stage tool working until it is retired. | REQ-001, REQ-006; AC-01, AC-06 | `cmd_list_order` uses all the helpers at the lines where they are defined; its tests `test_list_order_*` in `tests/tools/test_manage_workitem_stage.py` pin the text and the stderr warning (checked in Step 3) | `tests/tools/test_manage_workitem_stage.py`, `tests/tools/test_manage_workitem_stage_new.py` | Verified |
| `tools/view_workitem.py` | modify: add `list --status`, `list --priority`, `list --by-unit`, the `release_unit` field of `Item`, the `order` subcommand, and multi-path multi-section `show` | The viewer must cover what the stage tool's `list` and `show` provide. | REQ-002, REQ-003, REQ-004, REQ-005, REQ-006; AC-02, AC-03, AC-04, AC-05, AC-06 | `Item` has no release-unit field and `cmd_show` takes one path and one section; `release_unit` already exists in `tools/_workitem_fields.py`; the module is 14607 B against the 24576 B gate (checked in Step 3) | `tests/tools/test_view_workitem.py` | Verified |
| `tests/tools/test_view_workitem.py` | modify: add tests for each new behavior and update the test that pins the JSON key set | `test_list_json_reports_every_field` compares the whole item dict, so the added `release_unit` key changes the expected value. | REQ-002, REQ-003, REQ-004, REQ-005, REQ-007; AC-02, AC-03, AC-04, AC-05, AC-07 | The fixture `repo` and the helper functions `_write`, `_lines`, `_paths` exist; the pinned dict is in `test_list_json_reports_every_field` (checked in Step 3) | `tests/tools/test_view_workitem.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | modify: update the two `view_workitem.py` rows, add a `Shared base` row for the new helper module | Tool inventory must match `tools/` (`check_tool_descriptions_sync.py`). | REQ-008; AC-08 | Rows for `view_workitem.py` exist in the summary table and the detail table; `Shared base` rows for `_workitem_fields.py` and `_workitem_trace.py` exist; the file is not covered by the skill size gate (checked in Step 3) | N/A: documentation; verified by `tools/check_tool_descriptions_sync.py` | Verified |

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
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_workitem_fields.py` | `release_unit`, `source_plan`, and `related_target_files` are the readers the viewer and the helper reuse | `tools/view_workitem.py`, REQ-004 |
| `tools/_workitem_status_table.py` | `status_summary` and `parse_execution_status_rows` define the status text both tools report | `tools/view_workitem.py`, REQ-002 |
| `tools/_workitem_markdown.py` | Section and table helpers (`section_text`, `section_bounds`, `parse_table`) the viewer's `show` uses | `tools/view_workitem.py`, REQ-005 |
| `tools/_workitem_trace.py` | Shows the shared-base module pattern and the `WorkItem` protocol the viewer's `Item` satisfies, so the new field stays compatible | `tools/view_workitem.py`, REQ-004 |
| `tools/check_tool_descriptions_sync.py` | The checker that fails when `tools/` and `tools/TOOL_DESCRIPTIONS.md` drift | `tools/TOOL_DESCRIPTIONS.md`, REQ-008 |
| `tools/check_module_size_tools_baseline.txt` | Records the baseline for oversized tool modules; `tools/manage_workitem_stage.py` is listed | `tools/manage_workitem_stage.py`, REQ-001 |

## Acceptance Criteria
- `AC-01` (REQ-001): The new helper module imports nothing from `tools/manage_workitem_stage.py`; `tools/manage_workitem_stage.py` imports the helpers from it and defines no local copy; `manage_workitem_stage.py list --plan P --order` prints byte-identical text and the same stderr warnings as before for the Plan fixtures of the existing tests and for one live Plan.
- `AC-02` (REQ-002): `view_workitem.py list --status X` and `--priority V` return the expected items on a fixture tree; for each of `Pending`, `In Progress`, `Completed`, the set of paths returned by `view_workitem.py list --kind K --status X` equals the set returned by `manage_workitem_stage.py list --kind K --status X` on the live tree, for K in `plan` and `implementation-procedure`, or each difference is explained and recorded in the implementing change.
- `AC-03` (REQ-003): `view_workitem.py order P` on a live Plan matches `manage_workitem_stage.py list --plan P --order` in membership, phase grouping, and `[gated]` and uncited markers; exit code 1 for a missing Plan; a Plan in `plans/done/` is found.
- `AC-04` (REQ-004): A procedure with a release unit shows `release_unit` in JSON, appears under a `Unit:` line with `--by-unit`, and `show` of its Execution Status section ends with a `Release unit:` line; a procedure without a unit changes none of these outputs except the added empty JSON key.
- `AC-05` (REQ-005): `show P1 P2 --section A --section B` prints every requested section in one call, reports a missing file or section on stderr, and exits as defined in Design; `show P --section A` prints exactly what it printed before.
- `AC-06` (REQ-006): Every pre-existing test of `tests/tools/test_view_workitem.py` except the one that pins the JSON key set passes unchanged, that test differs only by the added key, and `tests/tools/test_manage_workitem_stage.py` and `tests/tools/test_manage_workitem_stage_new.py` pass unchanged.
- `AC-07` (REQ-007): The new tests exist for each behavior listed under Tests and pass.
- `AC-08` (REQ-008): `uv run python tools/check_tool_descriptions_sync.py`, ruff, mypy, bandit, and `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` pass for the changed files.

## Tests
- Helper module (`REQ-001`, `REQ-007`): phase map of a Plan with several phases; a target cited by no phase; first-citing-phase wins; `plans/done/` twin resolution; gated detection from `Gated:` Notes; source-plan normalization.
- `list --status` and `--priority` (`REQ-002`): substring match, an item with no status dropped, combination with `--kind` and `--dir`, priority case-insensitive.
- `order` (`REQ-003`): phases in order, `seq` order within a phase, gated marker, uncited procedure warning on stderr, a procedure of another Plan excluded, a Plan with no procedures, a missing Plan (exit 1), JSON output.
- Release unit (`REQ-004`): JSON key present and empty without a unit, `--by-unit` grouping text, `show` prints the `Release unit:` line, and a procedure without a unit prints nothing extra.
- Multi-show (`REQ-005`): two paths and two sections, one missing file, one missing section, exit code, JSON list form, single-path output unchanged.
- Regression (`REQ-006`): the existing viewer and stage-tool tests; the JSON key-set test updated by the added key only.
- Live tree (`REQ-007`): the comparisons of `AC-02` and `AC-03`, run manually and recorded.

## Documentation Impact
N/A: no `docs/*.md` change is required. The tool documentation is `tools/TOOL_DESCRIPTIONS.md` (REQ-008). Routing and skill references to `manage_workitem_stage.py list` / `show` are updated by the sibling issue that retires those commands, not here.

## Assumptions
- The `order` subcommand name is chosen over `list --plan P --order` because its output is grouped by phase and does not combine with `list`'s filters. Falsified if the owner prefers the stage tool's flag shape for easier caller migration; the helper module is unaffected either way.
- `--priority` applies to issues and plans only: a procedure has no `## Priority` section, so it is dropped when `--priority` is given (the viewer already reports an empty priority for procedures).
- `show` with several paths or sections exits `1` if any file is missing, else `3` if any section is missing, else `0`; found sections are still printed. Falsified by a caller that needs a single combined code per file; single-path behavior (`1` for a missing file, `3` for a missing section) is unchanged.
- `--by-unit` is a flag, not default behavior, so the text output of `list` stays byte-identical for existing flags even for a procedure that declares a release unit. The JSON output gains one key, `release_unit`, in every item; the only repository test that pins the JSON key set is in `tests/tools/test_view_workitem.py` and is a target row.
- The sibling issue "workitem-index-cache" (wkitem001) is still open, so no cache schema exists yet and no version bump is needed here.
- Overlap judgment (Step 8b, `uv run python tools/check_plan_target_overlaps.py` at HEAD `5df0e0f44`): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the Frozen Plans adrr011 (the `check_adr_structure.py` row) and adrr012 (the two `check_adr_preservation.py` rows). The designs are compatible: this Plan edits different rows (the two `view_workitem.py` rows and one new `Shared base` row), anchored by tool name and not by line number. No other target file of this Plan is shared with another Frozen Plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether any consumer of `view_workitem.py list --format json` rejects an unknown key | Consumers were checked only in the repository: skills use the text form; a consumer outside the repository, if any, is not visible | At implementation, run `rg -n "view_workitem.py list.*--format json" skills rules prompts tools tests`; the key-set test is the one known pin | False |
| UNK-02 | Whether `tools/view_workitem.py` stays under the 24576 B module size gate after the additions | The final size is known only after implementation (14607 B now) | Measure with `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`; if it would pass the gate, move the `order` and multi-show rendering into a further `tools/_workitem_*.py` module and amend the Plan with a new row (Fallout class) | False |

## Affected areas
`skills/DESIGN.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_workitem_plan_order.py` | Create | Low: imported only by the two tools of this Plan | N/A: new file | N/A: new file | not applicable (rsynced) |
| `tests/tools/test_workitem_plan_order.py` | Create | Low: test only | N/A: new file | N/A: new file | not applicable (rsynced) |
| `tools/manage_workitem_stage.py` | Modify | Medium: imported by `tools/close_procedures_batch.py`, `tools/complete_doc_procedure.py`, `tools/compute_plan_dependency_order.py`, and four test modules; the moved helpers are private and have no outside importer | 10 | High (100% single author) | not applicable (rsynced) |
| `tools/view_workitem.py` | Modify | Medium: its text output is read by skill workflows (`skills/issue-creator/workflow.md`, `skills/issue-to-plan/workflow.md`, `skills/code-implementation/workflow.md`); existing text output is kept | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_view_workitem.py` | Modify | Low: test only | 3 | High (100% single author) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: read by `tools/find_tool.py` and `tools/check_tool_descriptions_sync.py` | 112 | High (100% single author) | not applicable (rsynced) |

## Design
- **Helper module boundary**: `tools/_workitem_plan_order.py` holds pure functions only: the phase map of a Plan's `## Implementation steps`, the phase that first cites any of a procedure's targets, `plans/` versus `plans/done/` path normalization and lookup (taking a root directory), the gated check, and the normalized `Source plan`. It reads no directory itself. File discovery stays with each caller (the stage tool from the current directory, the viewer from `--root`), which is the one difference between the two tools that must be preserved. It imports only from `tools/_workitem_fields.py` and `tools/_workitem_status_table.py`, never from either tool.
- **Name clash noted**: `tools/check_workitem_traceability.py` defines its own private `_resolve_plan_file` with a different contract. It is unrelated and not touched.
- **`order` output**: text mirrors the stage tool's `list --plan P --order` lines (`Plan: P`, `  Phase N`, `    path [status] [gated]`, `  Phase (unmatched)`), uncited warnings on stderr, exit `1` for a missing Plan; JSON adds a list of phases with their procedures.
- **`list --status`**: the filter applies after the existing filters and drops items whose status is empty, as the stage tool skips an item with no status. Because issues have no status, `--status` without `--kind` returns only plans and procedures, which is the stage tool's default.
- **Release unit**: `Item` gains a `release_unit` string (from `release_unit` in `tools/_workitem_fields.py`, empty for non-procedures). `--by-unit` groups procedure lines under `Unit: NAME (PLAN)` lines, and procedures without a unit are listed ungrouped, as the stage tool does. `show` appends `Release unit: NAME` after the section when the file declares one and the section is `Execution Status`.
- **Multi-show**: `show` takes `path` with `nargs="+"` and `--section` as a repeatable option. With one path and one section the code path and output are unchanged. With more, text output prints a `== PATH :: SECTION` header line before each body and JSON output is a list of the existing single payloads. A missing file or section is reported on stderr and processing continues; the exit code follows the Assumptions rule.
- **Consumer scan** (`scan_change_consumers.py --seed _plan_phase_map`): two direct candidates, both in `tools/manage_workitem_stage.py`; the import candidates are test modules importing public stage-tool names, none of the moved helpers. Moved helpers: `not affected` outside `tools/manage_workitem_stage.py`.
- **Predictable fallout check**: module size — `tools/view_workitem.py` is 14607 B against the 24576 B gate, `tools/manage_workitem_stage.py` is baselined at 28672 B and only shrinks; tool inventory — the new `tools/_workitem_plan_order.py` needs its `tools/TOOL_DESCRIPTIONS.md` row (row 6); pinned counts — `test_list_json_reports_every_field` pins the JSON key set (row 5); skill size and generated blocks — `not affected: no covered instruction file and no generated-reference domain changes`.
- **Path classification**: Path B (more than 3 target files and a runtime-facing CLI contract change); the four Path B analyses are recorded under Risks and Affected areas. Architecture: `tools/` is outside the `scripts/` import-linter contracts. Dependency graph: see Affected areas. Operational dependencies: none (no network, DB, or port).
- **Validation quality baseline** (before any change): `radon cc` grades — `tools/view_workitem.py` worst function `B (6)`; `tools/manage_workitem_stage.py` worst `B (9)` (`cmd_detect_stale`); `vulture scripts/ --min-confidence 80` reports pre-existing findings in `scripts/` unrelated to these targets; `bandit -r scripts/` reports pre-existing findings in `scripts/` (Medium 7, High 38 before any change). `diff-cover` measures `scripts/` only (`rules/toolchain.md` section 7), and no row of this Plan is under `scripts/`, so the changed-line coverage is vacuously met; the Plan still runs the toolchain gates below.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Extract the phase-order helpers**
   - [ ] Create `tools/_workitem_plan_order.py` with the pure helpers moved from the stage tool (REQ-001; `tools/_workitem_plan_order.py`)
   - [ ] Create `tests/tools/test_workitem_plan_order.py` for the helpers (REQ-001, REQ-007; `tests/tools/test_workitem_plan_order.py`)
   - [ ] Switch `tools/manage_workitem_stage.py` to import the helpers and delete its local copies; run the stage tool's existing tests unchanged (REQ-001, REQ-006; `tools/manage_workitem_stage.py`)
2. **Phase 2: Extend the viewer**
   - [ ] Add `list --status`, `--priority`, `--by-unit`, the `release_unit` field, the `order` subcommand, and multi-path multi-section `show` (REQ-002, REQ-003, REQ-004, REQ-005, REQ-006; `tools/view_workitem.py`)
   - [ ] Add tests for each behavior and update the JSON key-set test (REQ-002 to REQ-005, REQ-007; `tests/tools/test_view_workitem.py`)
3. **Phase 3: Documentation and live-tree verification**
   - [ ] Update the `view_workitem.py` rows and add the helper-module row; run `check_tool_descriptions_sync.py` (REQ-008; `tools/TOOL_DESCRIPTIONS.md`)
   - [ ] Run the live-tree comparisons of `AC-02` and `AC-03` and record the results in the implementing change (REQ-007; `tools/view_workitem.py`)
   - [ ] No deploy step: no file under `scripts/` or `config/` changes, so `skills/deploy/SKILL.md` is not involved.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/_workitem_plan_order.py` | Unit | `uv run pytest tests/tools/test_workitem_plan_order.py -v` | helper cases pass |
| `tools/manage_workitem_stage.py` | Regression | `uv run pytest tests/tools/test_manage_workitem_stage.py tests/tools/test_manage_workitem_stage_new.py -v` | pass unchanged |
| `tools/view_workitem.py` | Unit and live smoke | `uv run pytest tests/tools/test_view_workitem.py -v`; compare `view_workitem.py list --kind K --status X` and `order P` against `manage_workitem_stage.py list` on the live tree | pass; sets equal or differences explained |
| All changed `tools/*.py` | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run bandit tools/<file>.py`, `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | clean |
| `tools/TOOL_DESCRIPTIONS.md` | Consistency | `uv run python tools/check_tool_descriptions_sync.py` | pass |
| Whole change | Gates | `uv run python tools/run_validation_gates.py` | no `Fail` or `Blocked` |

## Risks
- **Risk**: Moving the phase-order helpers changes the stage tool's output or stderr (likelihood: low) → **Mitigation**: the existing `test_list_order_*` tests pin text and warnings and run unchanged; `AC-01` compares one live Plan before and after.
- **Risk**: `tools/manage_workitem_stage.py` is imported by three tools and four test modules; a mistaken removal of a public name breaks them (likelihood: low; blast radius measured: 3 tool modules, 4 test modules) → **Mitigation**: only private helpers move, `scan_change_consumers.py` found no outside importer, and the full `tests/tools` run covers the importers.
- **Risk**: The added JSON key breaks a consumer that rejects unknown keys (likelihood: low) → **Mitigation**: UNK-01; the one pinning test is a target row and is updated in the same change.
- **Risk**: `tools/view_workitem.py` grows past the module size gate (likelihood: medium) → **Mitigation**: UNK-02; the helper module already carries the largest new logic, and a split row can be added as a Fallout amendment.
- **Risk**: The viewer's `--status` result differs from the stage tool's on the live tree for a reason not yet seen (likelihood: low; both read `status_summary`) → **Mitigation**: `AC-02` compares the sets and records every difference before the sibling retirement issue relies on the viewer.
- **Risk**: If the sibling cache issue lands first, a new `Item` field leaves stale caches (likelihood: low) → **Mitigation**: the cache schema version bump is recorded in Scope Dependencies; the cache does not exist yet.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extract the phase-order helpers into `tools/_workitem_plan_order.py`; switch `tools/manage_workitem_stage.py` to import them | Completed | — | 20261201-095220 |  |
| 2 | Extend `tools/view_workitem.py` (status and priority filters, release unit, `order`, multi-path multi-section `show`) with tests | Completed | — | 20261201-095220 |  |
| 3 | Update `tools/TOOL_DESCRIPTIONS.md` and run the live-tree comparisons | Completed | — | 20261201-095220 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261201-092303_01_tools__workitem_plan_order.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261201-092303_02_tests_tools_test_workitem_plan_order.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261201-092303_03_tools_manage_workitem_stage.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261201-092303_04_tools_view_workitem.py.md | 2,3 | Procedure | Completed | — | — |
| implementations/20261201-092303_05_tests_tools_test_view_workitem.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-092303_06_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261201-090709_wkitem002_workitem-viewer-filters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261201-091248
- **Evidence revision**: 5df0e0f443d114520a21200fba2820403b13d13b
- **Related target files**: `tools/_workitem_plan_order.py`, `tests/tools/test_workitem_plan_order.py`, `tools/manage_workitem_stage.py`, `tools/view_workitem.py`, `tests/tools/test_view_workitem.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent; `_plan_phase_map` and helpers defined only in the stage tool | `tools/_workitem_plan_order.py` | Phase 1 | AC-01 | Tests: helper module | Confirmed by repository evidence |
| REQ-001 | Implementation Intent | `tests/tools/test_workitem_plan_order.py` | Phase 1 | AC-01 | Tests: helper module | Confirmed by repository evidence |
| REQ-001 | Implementation Intent | `tools/manage_workitem_stage.py` | Phase 1 | AC-01 | Validation plan: stage tool regression | Confirmed by repository evidence |
| REQ-002 | Implementation Intent; `cmd_list` `--status` rule | `tools/view_workitem.py` | Phase 2 | AC-02 | Tests: list filters | Explicit in issue |
| REQ-002 | Implementation Intent | `tests/tools/test_view_workitem.py` | Phase 2 | AC-02 | Tests: list filters | Explicit in issue |
| REQ-003 | Implementation Intent; `cmd_list_order` | `tools/view_workitem.py` | Phase 2 | AC-03 | Tests: order | Derived from confirmed evidence |
| REQ-003 | Implementation Intent | `tests/tools/test_view_workitem.py` | Phase 2 | AC-03 | Tests: order | Derived from confirmed evidence |
| REQ-003 | Implementation Intent | `tools/_workitem_plan_order.py` | Phase 1 | AC-03 | Tests: helper module | Derived from confirmed evidence |
| REQ-004 | Implementation Intent; `release_unit` in `tools/_workitem_fields.py` | `tools/view_workitem.py` | Phase 2 | AC-04 | Tests: release unit | Confirmed by repository evidence |
| REQ-004 | Implementation Intent | `tests/tools/test_view_workitem.py` | Phase 2 | AC-04 | Tests: release unit | Confirmed by repository evidence |
| REQ-005 | Required Changes; `cmd_show` takes one path and one section | `tools/view_workitem.py` | Phase 2 | AC-05 | Tests: multi-show | Explicit in issue |
| REQ-005 | Required Changes | `tests/tools/test_view_workitem.py` | Phase 2 | AC-05 | Tests: multi-show | Explicit in issue |
| REQ-006 | Constraints | `tools/manage_workitem_stage.py` | Phase 1 | AC-06 | Validation plan: stage tool regression | Explicit in issue |
| REQ-006 | Constraints | `tools/view_workitem.py` | Phase 2 | AC-06 | Tests: regression | Explicit in issue |
| REQ-007 | Testing Expectations | `tests/tools/test_view_workitem.py` | Phase 2 | AC-07 | Tests: live tree | Explicit in issue |
| REQ-007 | Testing Expectations | `tests/tools/test_workitem_plan_order.py` | Phase 1 | AC-07 | Tests: helper module | Explicit in issue |
| REQ-008 | Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | Phase 3 | AC-08 | Validation plan: consistency | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261201-092303 -->
