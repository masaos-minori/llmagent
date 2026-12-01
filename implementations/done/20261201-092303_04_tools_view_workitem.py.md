## Goal
Extend `tools/view_workitem.py` so it answers what `manage_workitem_stage.py list` and `show` answer: status and priority filters, release-unit reporting, a Plan-order listing, and `show` over several paths and sections (`REQ-002` filters; `REQ-003` Plan order; `REQ-004` release unit; `REQ-005` multi-show; `REQ-006` existing behavior unchanged).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `list --status`, `--priority`, `--by-unit`; the `release_unit` field of `Item`; the new `order` subcommand; `show` with several paths and several `--section` options.
- Depends on the seq 01 module (`tools/_workitem_plan_order.py`), which must exist first.
- Out of scope: the index cache (sibling issue), removing the stage tool's commands (sibling issue), any change to `trace`.

## Assumptions
- The viewer and the stage tool read the status from the same `status_summary` in `tools/_workitem_status_table.py`, so status strings are identical by construction (Plan Background, Step 2 correction). Remaining differences: root resolution, default kinds, empty-status handling, grouping.
- `release_unit` already exists in `tools/_workitem_fields.py` (verified in Step 3a) and returns `None` for `N/A` or an absent line.
- The module is 14607 B against the 24576 B gate. If the additions would exceed the gate, the `order` and multi-show rendering move to a further `tools/_workitem_*.py` module; that is a new target file and requires a Plan amendment of the Fallout class (Plan UNK-02), so stop and report rather than adding a file silently.
- A procedure has no `## Priority` section, so `--priority` drops it (Plan Assumptions).
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- `Item` gains one field, `release_unit` (new), a string that is empty for non-procedures and for a procedure without a unit. The JSON output of `list` therefore gains one key for every item; the text output of `list` is unchanged unless `--by-unit` is given.
- The `order` subcommand is separate from `list` because its output is grouped by phase and does not combine with `list`'s filters. It takes a Plan path, resolves it under `--root`, and delegates the ordering to `order_procedures` (new, from seq 01).
- `show` keeps one code path: with exactly one path and one section the output is exactly the current output; with more, each requested section is printed behind a `== PATH :: SECTION` header (text) or collected into a JSON list of the existing single payloads.
- Multi-show exit code: 1 if any file is missing, else 3 if any section is missing, else 0; found sections are still printed and each failure is reported on stderr.

## Alternatives considered
- `list --plan P --order` mirroring the stage tool: rejected, because the grouped output and its single required argument do not fit `list`'s filter model; a caller migrates by changing one command name.
- Printing the unit in every procedure line of `list`: rejected, because it would change existing text output for procedures that declare a unit.
- A separate `show-many` subcommand: rejected, because `show` with repeated options keeps one command to learn and leaves the single-file form valid.

## Implementation
### Target file
`tools/view_workitem.py`

### Procedure
1. Import `order_procedures` (new) and `resolve_plan_file` (new) from `tools._workitem_plan_order`, and `release_unit` from `tools._workitem_fields`.
2. Add the `release_unit` field to `Item` and fill it in `read_item` for procedures.
3. Add `--status`, `--priority`, and `--by-unit` to the `list` parser; extend `_keep` for the two filters; add the grouping output for `--by-unit`.
4. Add the `order` subcommand (parser, `cmd_order` (new), text and JSON rendering).
5. Change the `show` parser to accept one or more paths and a repeatable `--section`; adapt `cmd_show` to loop, keeping the single-path output and exit codes.
6. Print a `Release unit: NAME` line after the body when `show` prints the `Execution Status` section of a procedure that declares a unit.

### Method
- `--status TEXT` keeps items whose status summary contains TEXT (case-sensitive substring, as `manage_workitem_stage.py list --status`); an item whose status is empty is dropped when the option is given.
- `--priority VALUE` keeps items whose priority first line equals VALUE ignoring case; an item with no priority is dropped when the option is given.
- `--by-unit` prints, for the selected procedures, a `Unit: NAME (PLAN)` line per `(Source plan, unit)` pair followed by the member lines indented, and lists procedures without a unit ungrouped, in the layout of `cmd_list` in `tools/manage_workitem_stage.py`.
- `order PLAN` prints `Plan: PLAN`, then `  Phase N` or `  Phase (unmatched)` lines and `    PATH [STATUS]` lines with ` [gated]` when gated, writes `WARNING: no Plan step cites PATH` to stderr for each uncited procedure, prints `No procedures found for plan PLAN` when there are none, and exits 1 with an error when the Plan is not found. It reads procedures from `implementations/` under `--root` (open directory only, as the stage tool does). `--format json` prints the phases with their procedures.
- `show PATH [PATH ...] --section NAME [--section NAME ...]`: for each path and each section in the order given, apply the existing lookup; text output is the body alone when there is one path and one section, else with the `== PATH :: SECTION` header.

### Details
- Keep every existing flag, text output, and exit code; new JSON key `release_unit` is the only change to existing output, and `tests/tools/test_view_workitem.py` is updated for it (seq 05).
- Keep complexity low (`radon cc` baseline for this file is grade B at worst); split a helper if a function grows past grade B.
- JSON via `orjson` as the module already does.

## Compatibility considerations
- Existing `list`, `trace`, and `show` invocations keep their text output and exit codes. The `list` JSON gains the `release_unit` key; skills read the text form (`skills/issue-creator/workflow.md`, `skills/issue-to-plan/workflow.md`, `skills/code-implementation/workflow.md`), and the one test that pins the key set is updated in seq 05 (Plan UNK-01 covers consumers outside the repository).
- If the cache sibling issue lands first, the new field requires a cache schema version bump.

## Security considerations
N/A: read-only; no new network, subprocess, or write path. The `order` and `show` path arguments are resolved under `--root` and checked as the existing `show` does.

## Rollback considerations
Revert the commit. The change is additive; the helper module (seq 01) and the stage tool (seq 03) do not depend on it.

## Validation plan
- `uv run pytest tests/tools/test_view_workitem.py -v` (updated in seq 05).
- `uv run ruff format tools/view_workitem.py`, `uv run ruff check tools/view_workitem.py --fix`, `uv run mypy tools/view_workitem.py`, `uv run bandit tools/view_workitem.py`.
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`.
- Live-tree comparison (Plan `REQ-007`): for each of `Pending`, `In Progress`, `Completed` and each kind in `plan` and `implementation-procedure`, compare the path sets of `uv run python tools/view_workitem.py list --kind K --status X --format json` and `uv run python tools/manage_workitem_stage.py list --kind K --status X`; compare `uv run python tools/view_workitem.py order plans/20261201-091248_wkitem002_workitem-viewer-filters.md` with `uv run python tools/manage_workitem_stage.py list --plan plans/20261201-091248_wkitem002_workitem-viewer-filters.md --order`. Record the result and explain each difference.

## Completion criteria
- `list --status`, `--priority`, `--by-unit`, `order`, and multi-path multi-section `show` behave as specified under Method.
- Single-path single-section `show` and every existing flag print exactly what they printed before (apart from the added JSON key).
- The live-tree comparisons match or each difference is recorded and explained.
- Lint, type, security, and module size checks pass.

## Out of Scope
- Removing or deprecating `manage_workitem_stage.py list` or `show`; the index cache; changes to `trace`.
- Adding a new file; if the module size gate would be exceeded, report it (Assumptions).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-094047 | 20261201-094248 | Files: tools/view_workitem.py Stale check clean; list filters, --by-unit, release_unit, order, multi show added |
| 2 | Add or update tests per Validation plan | N/A | — | 20261201-094248 | Tests are the next procedure (seq 05) N/A: tests are procedure seq 05 |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the live-tree comparison | Completed | 20261201-094248 | 20261201-095156 | ruff, mypy, bandit, module size (22774 B of 24576 B) pass; live-tree comparison: --status sets for plan and procedure x Pending/In Progress/Completed equal to the stage tool, order output identical; awaiting end-of-batch full suite End-of-batch full suite 17098 passed, 4 skipped (-n logical, repo_scan deselected); diff-cover: no lines with coverage information (no scripts/ change), N/A |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | 20261201-094248 | Documentation is a later procedure (seq 06) N/A: tool docs are procedure seq 06; no docs/00_index.md mapping |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (filters), `REQ-003` (Plan order), `REQ-004` (release unit), `REQ-005` (multi-show), `REQ-006` (existing behavior unchanged)
- **Source issue**: issues/20261201-090709_wkitem002_workitem-viewer-filters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-091248_wkitem002_workitem-viewer-filters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-092303
- **Related target files**: `tools/view_workitem.py`
