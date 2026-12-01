# Retire the list and show commands of manage_workitem_stage

## Priority
Medium

## Summary
Remove the read-only `list` and `show` subcommands from `tools/manage_workitem_stage.py` and move every caller to `tools/view_workitem.py`, so that `manage_workitem_stage.py` is the write and transition tool only (close, set-status, set-step-status, detect-stale, detect-unexecuted-archive) and `view_workitem.py` is the single read-only entry point. The retirement is decided: the commands are removed, not kept as wrappers.

## Background
Both tools list work items; the overlap and the behaviors unique to the stage tool's `list` and `show` are described in issues/20261201-090709_wkitem002_workitem-viewer-filters.md. That issue extends the viewer to cover them. The stage tool's read commands are referenced by routing and skill text and by a validation gate (Explicit in code):
- `rules/tool-gates.md` "When to run which tool" row for in-flight work item status.
- `skills/code-implementation/workflow.md` pre-flight bullet that names `list` or `show`.
- A fast-mode gate named `manage_workitem_stage_list` in `tools/_validation_gate_defs.py`.
- The `manage_workitem_stage.py` entry and subcommand reference in `tools/TOOL_DESCRIPTIONS.md`, and the usage text in the module docstring.
- Tests of `list`, `show`, and `list --plan --order` in `tests/tools/test_manage_workitem_stage.py` and `tests/tools/test_manage_workitem_stage_new.py`.
- Other `skills/*/workflow*.md` files mention the tool for status updates and archival; whether any of them names `list` or `show` was not fully verified (Needs confirmation).

## Problem
Two entry points with different path handling and output shape make the reader choose, and the stage tool carries read logic (phase ordering, release-unit grouping) that belongs with the viewer. Leaving both in place keeps the duplication alive and the docs ambiguous about which tool is canonical.

## Reason for Change
After issues/20261201-090709_wkitem002_workitem-viewer-filters.md lands the viewer covers the stage tool's read behavior, so keeping both only adds maintenance cost and documentation drift. Removing the commands in the same change as the caller updates avoids a period with dangling references.

## Implementation Intent
- Remove the `list` and `show` subparsers, their command functions, and the read-only helpers used only by them from `manage_workitem_stage.py`. Keep every helper still imported by other tools (for example the Execution Status parsing used by `compute_plan_dependency_order.py` and the close, status, and detection commands).
- Replace each caller with the equivalent viewer command: the `rules/tool-gates.md` row, the `skills/code-implementation/workflow.md` pre-flight bullet, the validation gate definition, and `tools/TOOL_DESCRIPTIONS.md`.
- Delete or migrate the stage-tool tests of the removed commands; the equivalent behavior is covered by the viewer tests from the sibling issue.
- No deprecation wrapper and no alias: a removed subcommand fails with the standard argparse usage error.

## Target Files or Areas
- `tools/manage_workitem_stage.py`
- `tools/_validation_gate_defs.py` (gate `manage_workitem_stage_list`) and `tests/tools/test_run_validation_gates.py`
- `rules/tool-gates.md`
- `skills/code-implementation/workflow.md` (and any other skill or prompt found to name the removed commands)
- `tools/TOOL_DESCRIPTIONS.md`, `tools/check_tool_descriptions_sync.py` (if it references the removed commands)
- `tests/tools/test_manage_workitem_stage.py`, `tests/tools/test_manage_workitem_stage_new.py`, `tests/tools/test_find_tool.py` (if it references them)
- `tools/check_module_size_tools_baseline.txt` (baseline may shrink)

## Required Changes
- Before editing, list every reference to `manage_workitem_stage.py list` and `show` across `tools/`, `tests/`, `rules/`, `skills/`, `prompts/`, `docs/`, `templates/`, and `.pre-commit-config.yaml`, excluding `done/` directories, and update each one. Archived work items under `done/` are history and stay unchanged.
- Remove the two subcommands and their exclusive helpers; confirm with a search that no remaining module imports a removed symbol.
- Update the validation gate so the in-flight status check runs through the viewer, keeping the gate's path patterns and mode.
- Rewrite the routing and skill references to the viewer commands.
- Update `tools/TOOL_DESCRIPTIONS.md` for both tools in the same change and run the sync check.
- Remove or move the obsolete tests, keeping coverage of the commands that remain.

## Constraints
- Must land after issues/20261201-090709_wkitem002_workitem-viewer-filters.md; the viewer must already reproduce the removed behavior.
- `close-*`, `set-status`, `set-step-status`, `detect-stale`, and `detect-unexecuted-archive` keep their behavior and exit codes.
- Other tools import symbols from `manage_workitem_stage.py`; moving or deleting a symbol they import is a breaking change and needs the blast radius measured first (`rules/toolchain.md` impact-radius check).
- Under `AGENTS.md` Global Rule 9, run the checkers listed in `rules/tool-gates.md` for the changed `tools/`, `rules/`, and `skills/` files.

## Acceptance Criteria
- `uv run python tools/manage_workitem_stage.py list` and `... show` exit with a usage error, and `--help` no longer lists them.
- A search of `tools/`, `tests/`, `rules/`, `skills/`, `prompts/`, `docs/`, `templates/`, and `.pre-commit-config.yaml` finds no remaining instruction to run the removed commands (matches only in `done/` history are acceptable).
- The `manage_workitem_stage_list` gate (or its renamed replacement) runs the viewer equivalent and `uv run python tools/run_validation_gates.py drift` passes.
- `uv run python tools/check_tool_descriptions_sync.py`, ruff, mypy, bandit, `uv run pytest tests/tools`, and the pre-commit hooks pass.
- The remaining stage commands still pass their existing tests.

## Testing Expectations
- `uv run pytest tests/tools -v`, including `test_manage_workitem_stage*.py`, `test_run_validation_gates.py`, `test_view_workitem.py`, and `test_find_tool.py`.
- `uv run python tools/run_validation_gates.py` over the diff, plus `drift`.
- A manual run of the replaced pre-flight and gate commands on the live tree.
- Impact-radius search for imports of the removed symbols before deleting them.

## Documentation Impact
Routing and tool documentation must name `view_workitem.py` as the read-only entry point and `manage_workitem_stage.py` as the transition tool: `rules/tool-gates.md`, `skills/code-implementation/workflow.md`, `tools/TOOL_DESCRIPTIONS.md`. Skill edits that revise a procedure follow the `routing.md` Documentation row exception. No `docs/` change is expected; verify with the search under Required Changes.

## Out of Scope
- Changing the close, status-write, or detection subcommands.
- Extending the viewer (handled by issues/20261201-090709_wkitem002_workitem-viewer-filters.md) or caching (handled by issues/20261201-090708_wkitem001_workitem-index-cache.md).
- Rewriting archived work items in any `done/` directory.
- Keeping a compatibility alias or wrapper.

## Dependencies
- Depends on: issues/20261201-090709_wkitem002_workitem-viewer-filters.md (the viewer must cover status filters, plan-order listing, release-unit output, and multi-file section show first).
- Related, not blocking: issues/20261201-090708_wkitem001_workitem-index-cache.md.

## Unresolved Questions
- 不明: the complete set of callers. The search in Required Changes settles it; other skill workflows may name the commands.
- 不明: whether the gate should be renamed rather than keep the name `manage_workitem_stage_list`. Assumption: rename to match the viewer, and update the drift check accordingly.
- Assumption: no external consumer outside this repository calls the removed commands.

## AI Implementation Instruction
- Start with the reference search and the impact-radius check; do not delete a symbol another module imports.
- Do not leave a wrapper or alias for the removed commands.
- Do not edit the close, status-write, or detection commands, or any `done/` document.
- Stop and report if the viewer cannot reproduce a behavior the callers depend on, instead of keeping the old command.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-090710
- **Related target files**: `tools/manage_workitem_stage.py`, `tools/_validation_gate_defs.py`, `rules/tool-gates.md`, `skills/code-implementation/workflow.md`, `tools/TOOL_DESCRIPTIONS.md`, `tests/tools/test_manage_workitem_stage.py`, `tests/tools/test_manage_workitem_stage_new.py`
