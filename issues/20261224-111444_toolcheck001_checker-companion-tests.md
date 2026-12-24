# Two repository checkers are exercised by no test and five have no companion test file

## Priority
Medium

## Summary
Give the untested `tools/check_*.py` checkers a test home, starting with the two no test references
at all.

## Background
The repository ships 45 `tools/check_*.py` checkers (`ls tools/check_*.py | wc -l` → 45, at HEAD
`1ccb5881b`). Two of their names appear in no test file — `rg -c -F "<basename>" tests/` reports zero
for `tools/check_import_cycles.py` and `tools/check_procedure_mutations.py`. Five of the 45 have no
same-named companion test file (`for t in tools/check_*.py; do n=tests/tools/test_$(basename "$t"
.py).py; [ -f "$n" ] || echo "$t"; done`): `check_adr_authority.py`, `check_docs_consistency.py`,
`check_import_cycles.py`, `check_procedure_mutations.py`, `check_procedures.py`. The three that are
named by existing tests are named by differently-shaped modules: `check_adr_authority` appears in
`tests/tools/test_adr_authority.py` (2) and `tests/tools/test_tool_report_output.py` (1),
`check_docs_consistency` in `tests/tools/test_check_docs_consistency_checks.py` (3),
`tests/tools/test_check_docs_consistency_port.py` (2), `tests/tools/test_check_command_contracts.py`
(2), `tests/tools/test_check_agent_docs_consistency.py` (1) and
`tests/tools/test_removed_memory_surface_scan.py` (1), and `check_procedures` in
`tests/tools/test_procedure_checks.py` (2). Their gap is therefore the missing companion file, not
missing exercise.

## Problem
These checkers are gates: `check_import_cycles.py` guards the import-layer contract that
`skills/DESIGN.md` states as an architectural rule, and `check_procedure_mutations.py` guards the
procedure-document mutation rule. A checker that no test reads can regress into a no-op — a wrong
path pattern, a swallowed finding, a wrong exit code — and every gate keeps reporting Pass. The two
fully unreferenced checkers have no pin even for their happy path.

## Reason for Change
The gates' value is proportional to whether anything verifies they still report what they claim to
report, and the rest of the checker family is already held to that standard by same-named test
modules.

## Implementation Intent
Follow the family's existing shape: a `tests/tools/test_check_<name>.py` module that builds a small
temporary tree under a fixture root, feeds it to the checker's entry point, and pins the finding set,
the exit code, and the summary line — the shape
`tests/tools/test_audit_plan_target_paths.py` and `tests/tools/test_check_db_separation.py` already
use. Cover the live-repository run only where the checker's own tests already do that in the
`repo_scan`-marked style.

## Target Files or Areas
- `tests/tools/test_check_import_cycles.py` (new), `tests/tools/test_check_procedure_mutations.py`
  (new), `tests/tools/test_check_adr_authority.py` (new), `tests/tools/test_check_docs_consistency.py`
  (new), `tests/tools/test_check_procedures.py` (new)
- `tools/check_import_cycles.py`, `tools/check_procedure_mutations.py`,
  `tools/check_adr_authority.py`, `tools/check_docs_consistency.py`, `tools/check_procedures.py`
  (read only unless a pin exposes a defect)
- `tools/TOOL_DESCRIPTIONS.md` (only if a checker's described behavior turns out to differ)

## Required Changes
- Add the two missing test modules for the unreferenced checkers, each covering: a clean tree, one
  seeded violation, and the exit code.
- Add the three remaining companion modules for the checkers that are exercised indirectly.
- Mark any new whole-repository scan with `@pytest.mark.repo_scan` per the rule
  `rules/toolchain.md` section 6 states, and note that `tools/check_import_cycles.py` walks the whole
  tree.
- Report any checker whose behavior differs from `tools/TOOL_DESCRIPTIONS.md` as a finding before
  changing either.

## Constraints
- New checker tests must not depend on production state under `/opt/llm`; build temporary trees.
- Whole-repository runs are slow and belong under the `repo_scan` marker, consistent with the marker
  boundary decision in issues/20261224-111432_taudit001_repo-scan-marker-normalization.md.
- Do not change what a checker reports in this issue; pins record current behavior, and a behavior
  change needs its own decision.

## Acceptance Criteria
- `for t in tools/check_*.py; do n=tests/tools/test_$(basename "$t" .py).py; [ -f "$n" ] || echo
  "$t"; done` reports nothing.
- Each new module pins a clean-tree Pass, a seeded violation with its finding text, and the exit code.
- `uv run pytest tests/tools -q` and the full filtered run pass, and `-m repo_scan` passes if a new
  whole-tree pin is added.

## Testing Expectations
- Unit pins in `tests/tools/test_check_*.py`, one module per checker.
- `uv run python tools/check_test_taxonomy.py` and `uv run python tools/check_conftest_integrity.py`
  report no findings.
- Full: `rules/toolchain.md` section 6 filtered run, plus `-m repo_scan` when a marked pin is added.

## Documentation Impact
If a pin shows a checker behaves differently from `tools/TOOL_DESCRIPTIONS.md`, update that entry in
the same change so the tool registry and the tests agree. Otherwise no documentation change.

## Out of Scope
- Changing checker logic, severity, or exit-code semantics.
- Adding new checkers.
- Consolidating the checker family into one runner.

## Dependencies
Sequenced loosely with issues/20261224-111432_taudit001_repo-scan-marker-normalization.md: the marker boundary decision decides how the new
whole-tree pins are marked. No functional dependency.

## Unresolved Questions
- Do `check_adr_authority.py`, `check_docs_consistency.py`, and `check_procedures.py` need companion
  files, or is their existing indirect coverage enough and the naming convention the only thing to
  settle?

## AI Implementation Instruction
Copy the existing checker-test shape before inventing one. Seed violations in temporary trees under
the fixture root. Pin exit codes explicitly (`== 0` and `== 1`), not truthiness.

## Traceability
- **Workflow phase**: test-audit
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-111444
- **Related target files**: `tools/check_import_cycles.py`, `tools/check_procedure_mutations.py`, `tools/check_adr_authority.py`, `tools/check_docs_consistency.py`, `tools/check_procedures.py`, `tests/tools`
