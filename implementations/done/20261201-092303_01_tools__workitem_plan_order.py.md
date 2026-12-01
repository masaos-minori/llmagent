## Goal
Create the shared helper module that holds the Plan phase-order logic now private to `tools/manage_workitem_stage.py`, so that `tools/view_workitem.py` can list a Plan's procedures in phase order without importing the stage tool (`REQ-001`: one shared, stage-tool-independent helper; `REQ-003`: the logic the viewer's `order` subcommand needs).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new module only. Moving the logic out of `tools/manage_workitem_stage.py` is the next procedure (seq 03); using it from the viewer is seq 04.
- The module must exist and be tested (seq 02) before either caller switches to it.

## Assumptions
- The helpers are moved without behavior change. The behavior to preserve is the one in `cmd_list_order` and its helpers `_plan_phase_map`, `_phase_of_targets`, `_normalize_plan_path`, `_resolve_plan_file`, `_procedure_is_gated`, and `_source_plan_path` in `tools/manage_workitem_stage.py` (verified in Step 3a against the unchanged source; `check_evidence_freshness.py` reported the Plan's evidence unchanged at its recorded revision).
- Name clash noted in the Plan: `tools/check_workitem_traceability.py` has its own private `_resolve_plan_file` with a different contract. It is not touched and not imported.
- Overlap judgment carried from the Plan (Step 2): no other Frozen Plan targets this file.

## Design decisions
- The module exposes pure functions plus one small immutable record. The only filesystem access is the `is_file` check inside `resolve_plan_file` (new), which takes a root directory so the stage tool (current directory) and the viewer (`--root`) can both use it. File discovery and reading stay with each caller.
- `order_procedures` (new) takes already-read `(path, content)` pairs and returns them ordered by `(phase, seq)`; it reads no directory. This keeps the difference between the two tools (where files are found) out of the shared logic.
- The module imports only from `tools/_workitem_fields.py` and `tools/_workitem_status_table.py`; it never imports `tools/manage_workitem_stage.py` or `tools/view_workitem.py`.

## Alternatives considered
- The viewer imports the helpers from `tools/manage_workitem_stage.py`: rejected, because the sibling retirement issue removes the stage tool's read commands and the viewer would then depend on a tool whose job is transitions only.
- Duplicate the logic in the viewer: rejected, two copies would drift and the stage tool's tests would not cover the viewer's copy.
- Put the helpers in `tools/_workitem_fields.py` or `tools/_workitem_trace.py`: rejected, the first holds single-line field readers and the second the lineage walk; phase ordering is a separate responsibility.

## Implementation
### Target file
`tools/_workitem_plan_order.py` (new)

### Procedure
1. Create the module with a docstring stating that it holds the Plan phase-order helpers shared by the stage tool and the viewer.
2. Copy the logic of the six private helpers from `tools/manage_workitem_stage.py` into public names without changing behavior.
3. Add `order_procedures` (new) and the record type `OrderedProcedure` (new) that wrap the existing sort in `cmd_list_order`.
4. Add the module to the Plan's inventory row in `tools/TOOL_DESCRIPTIONS.md` (done by seq 06, not here).

### Method
- `NO_PHASE` (new): `float("inf")`, the phase of a procedure no Plan step cites.
- `plan_phase_map(plan_text)` (new): returns `(phase number, item text)` for each item of `## Implementation steps`; an item opens at a line starting with `N. ` and runs through its sub-bullets. Same regular expressions as `_PHASE_LINE_RE` and the `## Implementation steps` section lookup in `_plan_phase_map`.
- `phase_of_targets(targets, phases)` (new): the first phase whose text cites any target as a standalone path (same lookbehind and lookahead as `_phase_of_targets`), else `NO_PHASE` (new).
- `normalize_plan_path(path)` (new): treat `plans/done/x.md` and `plans/x.md` as one Plan (same replacement as `_normalize_plan_path`).
- `resolve_plan_file(plan_arg, root)` (new): the file at `root / plan_arg`, or its `plans/` or `plans/done/` twin; `root` defaults to the current directory so the stage tool's behavior is unchanged.
- `procedure_is_gated(content)` (new): true when any row of the procedure's Execution Status table has Notes starting with `Gated:` (reads rows through `parse_execution_status_rows` from `tools/_workitem_status_table.py`).
- `source_plan_path(content)` (new): the normalized `Source plan` value through `source_plan` from `tools/_workitem_fields.py`, or `None`.
- `order_procedures(plan_key, plan_text, procedures)` (new): for each `(path, content)` whose `source_plan_path` equals `plan_key`, compute the target list from `related_target_files` (backticks removed, comma-split), the `seq` from the file name pattern `\d{8}-\d{6}_(\d+)_` (0 when absent), and the phase; return `OrderedProcedure` (new) records (fields `phase`, `seq`, `path`, `content`) sorted by `(phase, seq)`.

### Details
- Keep type annotations complete: `mypy` runs over `tools/` (`rules/toolchain.md`).
- Comments and docstrings in English; no `print`; no `json` use.
- Keep the module small (well under the 24576 B module size gate).

## Compatibility considerations
New internal module with no existing importer. After seq 03 the stage tool imports it; after seq 04 the viewer does. Until then nothing changes.

## Security considerations
N/A: reads local Markdown only, no external input, no network, no subprocess.

## Rollback considerations
Revert the commit. The module has no caller until seq 03 and seq 04 land; if those landed, revert them first.

## Validation plan
- `uv run ruff format tools/_workitem_plan_order.py` then `uv run ruff check tools/_workitem_plan_order.py --fix` and confirm clean.
- `uv run mypy tools/_workitem_plan_order.py`.
- `uv run bandit tools/_workitem_plan_order.py`.
- `uv run pytest tests/tools/test_workitem_plan_order.py -v` (written in seq 02).
- Smoke run against live data once seq 03 uses it: `uv run python tools/manage_workitem_stage.py list --plan plans/20261201-091248_wkitem002_workitem-viewer-filters.md --order` prints the same text as before the change.

## Completion criteria
- `tools/_workitem_plan_order.py` exists, imports nothing from either tool, and exposes the names listed under Method.
- Each helper reproduces the behavior of its private original on the existing fixtures.
- ruff, mypy, and bandit are clean for the file.

## Out of Scope
- Editing `tools/manage_workitem_stage.py` (seq 03) or `tools/view_workitem.py` (seq 04).
- Changing phase-mapping semantics, the `Gated:` marker rule, or the `Source plan` normalization.
- Touching `_resolve_plan_file` of `tools/check_workitem_traceability.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-093832 | 20261201-093859 | Files: tools/_workitem_plan_order.py Stale check clean; ruff, mypy, bandit, lint-imports, module size pass |
| 2 | Add or update tests per Validation plan | N/A | — | 20261201-093859 | Tests are the next procedure (seq 02) N/A: tests are procedure seq 02; run after it |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-093859 | 20261201-095156 | Static checks pass; awaiting end-of-batch full suite End-of-batch full suite 17098 passed, 4 skipped (-n logical, repo_scan deselected); diff-cover: no lines with coverage information (no scripts/ change), N/A |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | 20261201-093859 | Documentation is a later procedure (seq 06) N/A: no docs/00_index.md task-scope mapping for tools/_workitem_plan_order.py; tool docs are procedure seq 06 |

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
- **Requirement ID**: `REQ-001` (shared stage-tool-independent helper), `REQ-003` (logic for the viewer's `order`)
- **Source issue**: issues/20261201-090709_wkitem002_workitem-viewer-filters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-091248_wkitem002_workitem-viewer-filters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-092303
- **Related target files**: `tools/_workitem_plan_order.py`
