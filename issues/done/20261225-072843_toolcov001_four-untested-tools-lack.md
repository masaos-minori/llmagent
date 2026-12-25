# Four untested tools lack documented status cells

## Priority
Low

## Summary
Four public `tools/` modules have no companion test and no recorded status cell in `tools/TOOL_DESCRIPTIONS.md`: `compare_worktree_with_remote.py`, `fix_rebase_notes_union.py`, `generate_mcp_inventory.py`, `scan_legacy_test_references.py`. Give each a companion test or a recorded `no test: <reason>` cell, matching the pattern the 2026-12-23 triage already applied to the other untested tools.

## Background
Measured at HEAD `7a3976450` during the 2026-12-25 whole-suite test audit (`docs/test_suite_audit_report.md`, Finding F-004; Task T-004). Of the 18 public `tools/*.py` modules with no `tests/tools/test_<name>.py` companion, every one except these four is already accounted for: eight carry a `no test: <reason>` cell in the `TOOL_DESCRIPTIONS.md` triage table (for example `set_cycle_rows.py` "no test: cycle aid, recorded keep" at `tools/TOOL_DESCRIPTIONS.md:87`, `summarize_pytest_failures.py`), and `check_import_cycles.py` plus `check_procedure_mutations.py` are the in-scope targets of the frozen `plans/20261224-182309_toolcheck001_checker-companion-tests.md`. The four named here appear only in the description table with no test-coverage note (`tools/TOOL_DESCRIPTIONS.md:252`, `:260`, `:224`/`:333`, `:207`), and `rg -l <name> tests/` reports zero test references for each. Three further zero-companion names first suspected (`check_procedures.py`, `generate_nuitka_helpers_header.py`, `scan_change_consumers.py`) were disproved: they are covered under different test-file names (`tests/tools/test_procedure_checks.py:17`, `tests/tools/test_build_binaries_script.py:15`, and the `tested` cell at `tools/TOOL_DESCRIPTIONS.md:99`).

## Problem
The repository convention (recorded in the `TOOL_DESCRIPTIONS.md` triage section) is that every public tool is either tested or carries a `no test: <reason>` cell. These four sit in neither category, so a later tool-inventory run cannot tell whether their missing tests are an oversight or a deliberate decision, and their behavior — one of which (`fix_rebase_notes_union.py`) writes files — is unpinned.

## Reason for Change
The 2026-12-23 triage (Plan wfeff008) recorded a keep-and-reason decision for the 30 then-unreferenced tools; closing the last four unaccounted modules finishes that policy rather than starting a new one, and is cheap: each is a small single-purpose module.

## Implementation Intent
For each of the four tools, decide test-or-reason:
- `compare_worktree_with_remote.py` and `scan_legacy_test_references.py` are read-only analyzers with pure enough surfaces to pin directly (fixture git worktrees / fixture markdown files); companion tests are the natural landing.
- `generate_mcp_inventory.py` reads agent config; a companion test against a fixture config, or a `no test` cell citing the config-test population, both close the gap.
- `fix_rebase_notes_union.py` has file-mutating behavior with refusal rules; a companion test over fixture conflict blocks is the natural landing (it was kept as "a cycle repair aid" at `tools/TOOL_DESCRIPTIONS.md:75` but never given a test or reason cell).
Record every decision in the `TOOL_DESCRIPTIONS.md` triage table so the inventory stays truthful.

## Target Files or Areas
- `tools/compare_worktree_with_remote.py`, `tools/fix_rebase_notes_union.py`, `tools/generate_mcp_inventory.py`, `tools/scan_legacy_test_references.py` (read-only unless a pin exposes a defect)
- `tests/tools/` (new companions)
- `tools/TOOL_DESCRIPTIONS.md` (status cells)

## Required Changes
- Add `tests/tools/test_compare_worktree_with_remote.py`, `tests/tools/test_fix_rebase_notes_union.py`, `tests/tools/test_generate_mcp_inventory.py`, `tests/tools/test_scan_legacy_test_references.py`, or record a `no test: <reason>` triage cell for a tool where the owner decides testing is not worth it.
- Re-verify at the implementation HEAD that each of the four still has zero test references before acting.
- Register any new test module in the taxonomy baseline if `tools/check_test_taxonomy.py` requires it.

## Constraints
- No production or `scripts/` change.
- `tools/check_tool_descriptions_sync.py` must stay green after the `TOOL_DESCRIPTIONS.md` edits (it cross-checks backticked names against `tools/*.py`).
- Companion tests must follow `tests/tools/` idiom (fixture files under tmp dirs; `compare_worktree_with_remote.py` pins must build a scratch git repo, not touch the repository worktree).
- `check_import_cycles.py` and `check_procedure_mutations.py` are owned by the frozen `toolcheck001` Plan and MUST NOT be targeted here (target-overlap check against that Plan).

## Acceptance Criteria
- Each of the four tools has either a same-named `tests/tools/` companion with passing defs, or a `no test: <reason>` cell in the `TOOL_DESCRIPTIONS.md` triage table.
- `tools/check_tool_descriptions_sync.py` and `tools/check_test_taxonomy.py` report no findings.
- A re-run of the zero-companion scan reports no public `tools/` module that is neither tested nor reason-recorded, apart from `toolcheck001`'s two planned modules if that Plan has not yet executed.

## Testing Expectations
The new companion tests are the tests. Regression: `uv run pytest tests/tools -q`, plus the two checker tools named in Acceptance Criteria.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md`: four triage-table rows (or the reason cells for the untested verdicts). No `docs/` change expected.

## Out of Scope
- `check_import_cycles.py`, `check_procedure_mutations.py` (frozen `toolcheck001` Plan).
- The eight tools already carrying `no test: <reason>` cells (policy satisfied).
- Tool retirement triage: this Issue pins or records, it does not retire.

## Dependencies
`plans/20261224-182309_toolcheck001_checker-companion-tests.md` (frozen, open): coordinate only to avoid its two target modules; no shared target file otherwise.

## Unresolved Questions
- None blocking. If the owner prefers reason cells over tests for any of the four, record the decision in the triage row; the Plan should ask before writing four test modules of marginal value.

## AI Implementation Instruction
Re-measure the zero-reference claim at your HEAD first. Prefer companion tests for the two read-only analyzers and the mutating tool; ask the owner about `generate_mcp_inventory.py` before choosing. Every triage row must carry a measured evidence string, following the existing rows' style.

## Traceability
- **Workflow phase**: `test-audit` (whole-suite audit of 2026-12-25, Task T-004 / Finding F-004)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-072843
- **Related target files**: `tools/compare_worktree_with_remote.py`, `tools/fix_rebase_notes_union.py`, `tools/generate_mcp_inventory.py`, `tools/scan_legacy_test_references.py`, `tests/tools/`, `tools/TOOL_DESCRIPTIONS.md`
