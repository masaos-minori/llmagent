# Tools and Pipeline Layout

Moved out of `routing.md` so that it stays small. Load this file when a task uses, adds, or retires a `tools/*.py` script, or needs the `issues/` -> `plans/` -> `implementations/` directory layout or the `prompts/` workflow files.

## Tools

Scripts in `tools/` for one-off operations on source code or documentation. Not triggered by routing; AI invokes these during investigation or refactoring tasks. Find a tool with `uv run python tools/find_tool.py KEYWORD` (one line per matching tool). MUST NOT read `tools/TOOL_DESCRIPTIONS.md` whole (about 220 KB); read only the row of a tool found by `find_tool.py`, with `rg -n "<tool_name>" tools/TOOL_DESCRIPTIONS.md`.

### Adding a new tool

A new or modified `tools/*.py` script does not route through `python-implementation`
— that skill's scope is `scripts/` (see `routing.md` "Source code layout"). Apply this
lighter validation sequence instead, then consider the tool done:

1. `uv run ruff format tools/<file>.py` and `uv run ruff check tools/<file>.py --fix`,
   then confirm clean with `uv run ruff check tools/<file>.py`.
2. `uv run mypy tools/<file>.py` — pass the file path explicitly as the narrowest check;
   `pyproject.toml`'s mypy `files` scope covers `scripts/`, `tests/eventbus`, and `tools/`, so a bare
   `uv run mypy` (no path) also checks this file but reports every file's findings.
3. `uv run bandit tools/<file>.py`.
4. A manual smoke-test invocation against real repository data (not only a
   hand-crafted fixture) — confirm the tool's actual output on live
   `issues/`/`plans/`/`implementations/`/`docs/` content before trusting it as
   evidence elsewhere.
5. Apply `AGENTS.md` Global Rule 7 (script-worthiness) and Global Rule 9: run
   `uv run python tools/check_tool_descriptions_sync.py` and add the new tool's row to
   `tools/TOOL_DESCRIPTIONS.md` in the same change. If the tool should run
   automatically at a defined trigger point rather than only ad hoc, add it to "When
   to run which tool" in `rules/tool-gates.md` too.

### Retiring a tool

A tool is retired only by an owner-approved change that removes, together, the script, its
tests, its `tools/TOOL_DESCRIPTIONS.md` row, and any gate or hook mapping. Record the evidence
of non-use in the change (a `git log -S` for the name and a search of `skills/`, `rules/`,
`docs/`, CI, and hooks), and run `uv run python tools/check_tool_descriptions_sync.py` and
`uv run python tools/run_validation_gates.py drift`. A tool with no reference may still be used
through `tools/find_tool.py`: when use cannot be ruled out, keep it.

### Checkers by situation

The table of checkers to run, by situation, is `rules/tool-gates.md` "When to run which tool".
Before finishing a task that added, edited, or removed a file, run
`uv run python tools/run_validation_gates.py`: it runs the path-keyed rows for the changed
files (`AGENTS.md` Global Rule 9 requires this for `docs/` and `tools/` changes) and never sees an
untracked file, so run `git add -N <path>` for each new file first. Load the table only for a row
the tool reports `Not available` or omits (a runtime argument), or when the tool is unavailable.

### Cross-source contract checks

| Checker | Compares |
|---|---|
| `tools/check_contract_drift.py` | `config/tool_catalog.toml` `owned_tools` versus each server's `TOOL_LIST`, `config/*.toml` keys versus the DTO fields they configure, and artifact writer payload keys versus the reader key sets; names the mismatched key and both source files and exits 1. Run it when a tool registry entry, a config key or its DTO field, or an artifact writer or reader key set changes (`rules/tool-gates.md`). |

## Workflow files

Invoke directly by filename. Not triggered by routing.

| Workflow | File |
|---|---|
| Issue → plan (raw issue → work plan, no standalone requirement doc) | `prompts/01_issue-to-plan.md` |
| Implementation procedure (work plan → file-level implementation procedure docs) | `prompts/02_plan-to-implementation-procedure.md` |
| Implementation (implementation procedure doc → code, tests, docs) | `prompts/03_implementation.md` |
| Refactor (direct refactor execution on named source files) | `prompts/04_refactor.md` |
| Skills/routing reorganization (Context Loader Pattern restructuring of skills and routing.md) | `prompts/05_skills.md` |
| Test suite audit (run tests, find coverage/validation gaps, produce improvement plan) | `prompts/07_test-audit.md` |
| Design docs refactor (add implementation intent to design docs, supported by code) | `prompts/08_document-sync.md` |

There is no standalone requirement-document stage and no separate "design" phase:
`prompts/02_plan-to-implementation-procedure.md` produces the implementation procedure, not an
architecture design document. `prompts/04`–`08` are auxiliary maintenance workflows outside
the pipeline, invoked by filename when the situation applies (ad-hoc refactor, skill/doc
reorganization, test audit).

## Work item identity

The repository-relative path identifies a work item. The `{id}` part of a filename does not: numbering
restarts with each batch, so several files can share one. Cite another work item by its path, and stop
when a lookup by ID matches more than one file.

`requires/` is a retired layer: read-only, never written by this pipeline, and kept because archived
work items cite its files as their source requirement.

## Document workflow directories

The full pipeline runs across three top-level directories, in order:
`issues/` -> `plans/` -> `implementations/` -> code.

| Directory | Contents |
|---|---|
| `issues/` | Raw, unformatted issues — the pipeline entry point. Populated manually (code review findings, proposals, audit results), and automatically by `skills/issue-to-plan/workflow.md` Step 6 (unresolved unknowns and risks, filed as issues). Consumed by `prompts/01_issue-to-plan.md`. |
| `issues/done/` | Issue files consumed by `prompts/01_issue-to-plan.md` — either converted into a work plan, or found already resolved/no longer applicable. |
| `plans/` | Work plan docs produced by `prompts/01_issue-to-plan.md`, ready for `prompts/02_plan-to-implementation-procedure.md`. |
| `plans/done/` | Plan docs consumed by `prompts/02_plan-to-implementation-procedure.md`. |
| `implementations/` | File-level implementation procedure docs produced by `prompts/02_plan-to-implementation-procedure.md`, ready for `prompts/03_implementation.md`. |
| `implementations/done/` | Implementation procedure docs consumed by `prompts/03_implementation.md`. Only executed procedures are stored here; a procedure reaches this directory only via the `code-implementation` Step 7 archival move, never by an earlier phase. |
