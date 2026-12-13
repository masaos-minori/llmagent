# Unify the three procedure-check runners

## Priority
Medium

## Summary
Replace the three overlapping procedure-check runners with one shared check table and one runner implementation, so the structure, citation, and stale-reference checks are defined once, run in process where the repository already supports it, and covered by tests.

## Background
Verified against master at 7f6e7ee35 (labels per `skills/DESIGN.md`):
- `Explicit in code`: `tools/run_procedure_cycle_checks.py` (one document, prints `name: pass` or `name: exit N`, adds a note for a `new_target_exists` finding on the document's own target, optional `--gates`), `tools/check_procedure_batch.py` (many documents, `--only`, prints `[name] path: exit N` or `clean: path`), and `tools/check_procedure_stale_references.py` (stale check only, documents selected from a Plan's pass timestamp marker or `--pattern`) each start the same checkers as subprocesses. The first two each keep their own copy of the same three-entry check table (structure, citations with `--quiet` in only one of them, stale).
- `Explicit in code`: `tools/_inprocess_checks.py` `run_checker` already runs `detect_stale_references.py` and `check_workitem_structure.py` in process and falls back to a subprocess for any other tool. `tools/finalize_procedures.py`, `tools/mark_procedure_new_symbols.py`, `tools/generate_repeated_procedures.py`, and `tools/generate_procedures_from_spec.py` use it. The three runners above do not.
- `Explicit in data` (rg over `tests/`, run on 2026-12-12): no test file references any of the three runners by name.
- `Explicit in data` (rg over `skills/`, `prompts/`, `rules/`, `docs/`, `AGENTS.md`, `routing.md`): none of the three is referenced there; they are listed only in `tools/TOOL_DESCRIPTIONS.md` and `tools/check_tool_descriptions_sync.py`.
- `Explicit in data`: `tools/detect_stale_references.py` is 40812 B against a 40884 B baseline entry in `tools/check_module_size_tools_baseline.txt`, so it cannot grow.
- Related archived work: `issues/done/20261130-135033_wfinproc001_in-process-procedure-checks.md` (introduced the in-process helper for four other tools) and `issues/done/20261130-094857_wiio003_workitem-status-close-consolidation.md` (same consolidation approach for status updates).
- `Needs confirmation`: whether any untracked memo-driven batch flow or personal habit still invokes the three runners by name, which decides whether the command names must stay.

## Problem
The same three checks are wired up three times with slightly different options and output formats, none of the wirings is tested, and every run pays for a new interpreter per check per document although the helper that avoids it exists.

## Reason for Change
A change to a check (for example adding a fourth check, or changing how the citation checker is called) must be applied to every copy, and untested copies drift silently. The cost is small per run but repeats in every `code-implementation` cycle that uses them. No defect is observed, so the issue is maintainability work.

## Implementation Intent
Define the check table once in a private helper module under `tools/` and build the runners on `run_checker`. Prefer one public command that takes procedure paths and, as alternatives, a Plan selector (the pass timestamp or `--pattern`), with `--only`, `--quiet`, and `--gates` carried over; keep the three existing command names as thin wrappers only if the open question below says callers need them. Keep every checker's own rules and CLI unchanged and do not grow the size-limited checkers. Decide explicitly, and record in `tools/TOOL_DESCRIPTIONS.md`, which output format and exit codes survive.

## Target Files or Areas
- tools/run_procedure_cycle_checks.py, tools/check_procedure_batch.py, tools/check_procedure_stale_references.py
- tools/_inprocess_checks.py (only if the citation checker is added to its in-process map)
- A new private helper module under `tools/` (name: Unknown) and a new test module under `tests/tools/`
- tools/TOOL_DESCRIPTIONS.md and tools/check_tool_descriptions_sync.py (the weak-verb table lists `run_procedure_cycle_checks.py`)

## Required Changes
- Record the callers of the three runners (repository search plus the question below) before choosing the command surface.
- Add the single check table and runner; make the three tools use it or retire the redundant ones.
- Use `run_checker` for the two checks it supports in process; leave the citation check as a subprocess unless adding it to the in-process map is shown to be safe.
- Add tests for each public command: a clean procedure, a stale one, a structurally incomplete one, the `new_target_exists` note, and Plan-based selection.
- Update `tools/TOOL_DESCRIPTIONS.md` and the weak-verb table entry for any renamed or removed tool.

## Constraints
- The checkers' own rules, printed lines, and exit codes do not change.
- A new or renamed tool name uses a verb allowed by `tools/check_tool_descriptions_sync.py`.
- Mutating behavior is not introduced; all checks stay read-only (`--gates` only runs the gate runner, as today).
- `tools/detect_stale_references.py` and `tools/check_workitem_structure.py` do not grow.

## Acceptance Criteria
- The check table exists in exactly one module, and no runner keeps its own copy.
- A before and after comparison over the open procedures and one Plan with several procedures shows the same findings and the same pass or fail result for each check; any intentional output change is listed in the change.
- The two supported checks no longer start a subprocess per document.
- Every public command of the unified runner has a passing test in `tests/tools/`.
- `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
- Unit tests as listed in Required Changes, using the existing temporary-repository helpers of the neighboring tool tests where they exist.
- Run `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, ruff, bandit on the changed files, and the gate runner.
- Manual smoke run of each public command against live `implementations/` content, per `routing.md` "Adding a new tool".

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` must describe the unified runner and note any retired name. No `docs/` change is expected. Skill files are not changed here (see Out of Scope).

## Out of Scope
- Changing what any checker detects.
- Editing `skills/*/workflow*.md` to call the unified runner (a separate follow-up once this issue lands).
- The validation gate runner, which keeps running checkers as separate commands.
- The citation tools themselves (see the sibling issue in Dependencies).

## Dependencies
- Related, no required order: issues/20261212-130112_citetool001_consolidate-citation-tools.md (the citation checker called by these runners may be merged or renamed there; re-check the check table against its result).
- Related, no required order: issues/20261212-130113_toolinv001_triage-unreferenced-tools.md (these three runners appear in that inventory; this issue decides their disposition, so the inventory skips them).

## Unresolved Questions
- Which of the three command names are still used by a person or a memo-driven flow? `不明`; decides wrappers versus removal.
- Which output format (the cycle runner's `name: pass` lines or the batch runner's `clean:` lines) should survive? `不明`; the maintainer decides.
- Can `check_procedure_line_citations.py` join the in-process map without growing a size-limited module? `Needs confirmation`.

## AI Implementation Instruction
Change only the files named above. Keep the checkers unchanged. Compare outputs before and after before declaring parity. Do not edit skill files. If the callers of the three runners cannot be established, stop and report `不明` instead of removing a command name.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261212-130111
- **Related target files**: tools/run_procedure_cycle_checks.py, tools/check_procedure_batch.py, tools/check_procedure_stale_references.py, tools/_inprocess_checks.py, tools/TOOL_DESCRIPTIONS.md, tools/check_tool_descriptions_sync.py
