# Rename four tools to the verb-and-target convention

## Priority
Low

## Summary
Rename `stale_detector.py`, `module_nodes.py`, `plan_dependency_order.py`, and `coverage_xml_changed.py` in `tools/` so that their names follow the documented `<verb>_<target>.py` convention, updating every live reference and the matching tests in the same change as each rename.

## Background
Filed from a naming review of `tools/` and its impact survey (2026-11-30). Verified against current master:
- Confirmed (`Explicit in docs`): `tools/TOOL_DESCRIPTIONS.md` states the naming convention `<verb>_<target>.py`. Of the public scripts (files that do not start with `_`), all but five follow it; `stale_detector.py` (an agent noun), `module_nodes.py` and `plan_dependency_order.py` (noun phrases), and `coverage_xml_changed.py` (noun and adjective) do not, and `gen_nuitka_helpers_header.py` (an abbreviated verb) is handled by issues/20261130-101304_toolname002_rename-nuitka-helpers-tool.md.
- Confirmed (`Explicit in code`): live references per tool (excluding the archived `*/done/` records and git-ignored caches):
  - `stale_detector.py`: the skills `code-implementation/workflow.md`, `plan-to-implementation-procedure/workflow.md` and `workflow-edge.md`; `templates/implementation-procedure.md`; executable path constants in `tools/check_procedure_pass.py`, `tools/finalize_procedures.py`, and `tools/mark_procedure_new_symbols.py`; messages in `tools/generate_repeated_procedures.py`; the `tools/check_module_size_tools_baseline.txt` entry (a size-gated module); about seven `tools/TOOL_DESCRIPTIONS.md` lines; the tests `test_stale_detector.py` (imports the module), `test_finalize_procedures.py`, and `test_mark_procedure_new_symbols.py`.
  - `plan_dependency_order.py`: the skills `code-implementation`, `issue-to-plan`, and `plan-to-implementation-procedure` (`workflow.md`); `templates/plan.md` and `templates/execution-status.md`; the row in `rules/tool-gates.md`; the gate definition (gate name and argument vector) in `tools/_validation_gate_defs.py`, which the gate drift check compares with `rules/tool-gates.md`; two `tools/TOOL_DESCRIPTIONS.md` lines; the test `test_plan_dependency_order.py` (imports the module); one open Plan (`plans/20261129-092633_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md`) and the open issues `wiio001` and `wiio002` that name it in prose.
  - `module_nodes.py`: the `rules/tool-gates.md` row, docstrings of `tools/_docs_content_policy_helpers.py` and `tools/_known_deviation_identifiers.py` (comments only), about eleven `tools/TOOL_DESCRIPTIONS.md` lines, and the tests `test_module_nodes.py` (imports the module and private helpers) and `test_module_nodes_extract_atomic.py`. It has three subcommands (`measure`, `extract`, `compare`) merged from three former tools, so a single-verb name is a weaker fit.
  - `coverage_xml_changed.py`: only its test and one `tools/TOOL_DESCRIPTIONS.md` line; no CI workflow, `tox.ini`, pre-commit hook, skill, or rule references it.
- Confirmed (`Explicit in code`): no CI workflow (`.github`), pre-commit hook, `tox.ini`, or `pyproject.toml` entry names any of the four tools; no code runs a tool by `python -m tools.<name>`.
- Confirmed (`Explicit in data`): the archived records mention the old names in many files (`stale_detector` 336, `plan_dependency_order` 93, `module_nodes` 41, `coverage_xml_changed` 0); they are history and are not edited.
- Confirmed (`Explicit in code`): `tools/scan_change_consumers.py` treats `tools/check_*.py` as inventory files, so a new `check_` name would change that tool's output; none of the proposed names uses the `check_` prefix.
- `Needs confirmation`: whether any checker or `repo_scan` test validates that a `tools/*.py` path cited in an archived record still exists; the survey found none, but a full run after the first rename must confirm it.

## Problem
Four scripts break the documented naming convention, which makes the tool list harder to scan and guess, and the convention is currently enforced by nothing.

## Reason for Change
Naming consistency only; there is no functional defect, and the references are numerous enough that the rename should be a deliberate, reviewed change rather than an opportunistic one. Priority is Low (wording and metadata cleanup).

## Implementation Intent
Rename each tool with `git mv` (to keep history), one tool per commit, and update in the same commit every live reference, the matching test file and its imports, the tool's own docstring path, the `tools/TOOL_DESCRIPTIONS.md` rows, and any size baseline entry. Keep behavior, command-line interface, and output unchanged. The proposed names (maintainer to confirm before the first rename) are: `detect_stale_references.py` (from `stale_detector.py`), `compute_plan_dependency_order.py` (from `plan_dependency_order.py`), `write_changed_coverage_xml.py` (from `coverage_xml_changed.py`), and `split_module_nodes.py` or keeping `module_nodes.py` (from `module_nodes.py`, the weakest fit because it also measures and compares).

## Target Files or Areas
- tools/stale_detector.py, tools/module_nodes.py, tools/plan_dependency_order.py, tools/coverage_xml_changed.py (renamed)
- tests/tools/test_stale_detector.py, test_module_nodes.py, test_module_nodes_extract_atomic.py, test_plan_dependency_order.py, test_coverage_xml_changed.py (renamed), and tests/tools/test_finalize_procedures.py, test_mark_procedure_new_symbols.py (imports and paths)
- tools/check_procedure_pass.py, tools/finalize_procedures.py, tools/mark_procedure_new_symbols.py, tools/generate_repeated_procedures.py, tools/_validation_gate_defs.py, tools/_docs_content_policy_helpers.py, tools/_known_deviation_identifiers.py
- tools/TOOL_DESCRIPTIONS.md, tools/check_module_size_tools_baseline.txt
- rules/tool-gates.md, templates/plan.md, templates/execution-status.md, templates/implementation-procedure.md
- skills/code-implementation/workflow.md, skills/issue-to-plan/workflow.md, skills/plan-to-implementation-procedure/workflow.md, skills/plan-to-implementation-procedure/workflow-edge.md

## Required Changes
- Confirm the four new names with the maintainer, then rename the tools one per commit with `git mv`.
- Update every live reference listed above, and the tool's own docstring path, in the commit that renames the tool.
- Rename the matching test files and fix their imports.
- Update `tools/TOOL_DESCRIPTIONS.md` and, for `stale_detector.py`, the key in `tools/check_module_size_tools_baseline.txt`.
- For `plan_dependency_order.py`, change the gate name and argument vector in `tools/_validation_gate_defs.py` and the `rules/tool-gates.md` row together so the drift check stays consistent.
- Decide, before renaming `coverage_xml_changed.py`, whether it should be renamed or removed because nothing runs it.

## Constraints
- Behavior, command-line options, exit codes, and output stay identical.
- Archived records under `issues/done/`, `plans/done/`, and `implementations/done/` are not edited.
- Rename one tool per commit so each is reviewable and revertible (changed on 2026-11-30: the maintainer chose a single commit for all four renames).
- The tools module-size gate and `uv run python tools/check_tool_descriptions_sync.py` must pass in the same commit; a baseline entry whose file is gone fails the size gate.
- Skill edits stay within the skill size limits (`uv run python tools/check_skill_size.py`).

## Acceptance Criteria
- [x] Each renamed tool follows the `<verb>_<target>.py` convention and keeps its history (`git log --follow` reaches the old name; verified for all four on 2026-11-30, commit 7d402611f).
- [x] `rg` for each old name finds no live reference outside the archived `*/done/` records and git-ignored caches, with one accepted exception: the Frozen open Plan `adrr012` keeps one prose mention of `plan_dependency_order` in its UNK-01 row (a Frozen Plan is not edited for a name).
- [x] The matching tests are renamed and pass (`tests/tools`: all passed).
- [x] `uv run python tools/check_tool_descriptions_sync.py`, the tools module-size gate, `uv run python tools/run_validation_gates.py drift`, and `uv run python tools/run_validation_gates.py` pass (after the single commit; the size baselines were kept at or below their recorded sizes, the `detect_stale_references.py` entry tightened).
- [x] A full run of the repository checkers (`uv run pytest -m repo_scan`: 11 passed, and `uv run pre-commit run --all-files`) after the rename shows no failure caused by a path cited in an archived record.

## Testing Expectations
- Run each renamed tool's own tests, mypy over `tools`, ruff, and the gate runner after each rename.
- Run `uv run pytest -m repo_scan` and `uv run pre-commit run --all-files` once after the first rename to confirm that archived citations are not validated.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md`, `rules/tool-gates.md`, the three templates, and the four skill workflow files change only in the tool name; no wording or behavior description changes.

## Out of Scope
- issues/20261130-101304_toolname002_rename-nuitka-helpers-tool.md (the deploy-script tool).
- Enforcing the naming convention with a checker (a follow-up that needs the renames first).
- Names with a weak verb such as `manage_*`.
- Editing archived records.

## Dependencies
- Independent of issues/20261130-101304_toolname002_rename-nuitka-helpers-tool.md.
- The open issues `issues/20261130-094858_wiio004_workitem-gate-coverage.md`, `issues/20261130-094855_wiio001_shared-workitem-markdown-parser.md`, and `issues/20261130-094856_wiio002_workitem-view-tool.md` cited the old names; their text was updated to the new names with the rename (2026-11-30).
- `tools/TOOL_DESCRIPTIONS.md` is also edited by `issues/20261130-094857_wiio003_workitem-status-close-consolidation.md` and the other tool issues; serialize the edits.
- No other open issue or in-flight plan targets these tools (checked on 2026-11-30); the open Plan `adrr012` mentions `plan_dependency_order.py` in prose only.

## Unresolved Questions
- Resolved 2026-11-30: the maintainer confirmed the four proposed names (`detect_stale_references.py`, `compute_plan_dependency_order.py`, `write_changed_coverage_xml.py`, `split_module_nodes.py`).
- Resolved 2026-11-30: `coverage_xml_changed.py` was renamed, not removed, by the maintainer's decision. Nothing in the repository runs `write_changed_coverage_xml.py` except its own test, so it remains a removal candidate for a separate issue (not filed).
- Left as is, without a maintainer ruling: the open Plan `adrr012` keeps its prose mention of the old name because it is a Frozen Plan (see the second acceptance criterion); revisit if that Plan is amended.
- `不明` (not checkable): whether anything outside the repository (shell aliases, personal scripts) calls the old names.

## AI Implementation Instruction
Do not rename any tool until the maintainer has confirmed its new name. Rename with `git mv`, one tool per commit, and search for every live reference before and after. Do not change behavior or edit archived records. Stop and report if a checker fails on an archived path, and report every acceptance criterion not proven.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261130-101303
- **Related target files**: `tools/stale_detector.py` (now `tools/detect_stale_references.py`), `tools/module_nodes.py` (now `tools/split_module_nodes.py`), `tools/plan_dependency_order.py` (now `tools/compute_plan_dependency_order.py`), `tools/coverage_xml_changed.py` (now `tools/write_changed_coverage_xml.py`), `tools/TOOL_DESCRIPTIONS.md`, `tools/_validation_gate_defs.py`, `rules/tool-gates.md`, `tools/check_module_size_tools_baseline.txt`
