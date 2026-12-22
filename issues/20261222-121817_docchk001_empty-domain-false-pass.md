# Make check_docs_consistency fail when a domain folder has no Markdown files

## Priority
Low

## Summary
`tools/check_docs_consistency.py` prints a message and exits 0 when the selected domain folder contains no `*.md` files. A renamed or emptied domain folder therefore passes the consistency gate. Make the missing-input case a failure and state the checker's coverage limits accurately.

## Background
Source: `memo-issue.md` Issue 11 (GV-014, GV-023, GV-026), re-verified on 2026-12-22.
- `tools/check_docs_consistency.py` `main()` resolves `DOMAIN_SUBFOLDERS[args.domain]`, calls `discover_md_files`, and on an empty result prints `No *.md files found in docs/{subfolder}/.` to stderr and returns 0. The docs directory itself missing already returns 1.
- The domain-to-folder map is a hard-coded literal (for example `overview` maps to `01_overview`), so a folder rename leaves a stale entry that passes silently.
- A search of `tests/tools/test_check_docs_consistency*.py` found no test for the empty-folder branch.
- The memo's claim that only some domains are gated in CI is refuted: `.github/workflows/` has one consistency workflow per domain, including `overview`, `shared`, and `governance`.
- The memo's claim about `tools/check_contract_drift.py` covering mapped pairs only was not inspected here.

## Problem
A required input that is missing is reported as success, so the gate cannot detect a stale domain mapping or an emptied folder.

## Reason for Change
Low risk today because the folders exist and the checker passes, but the failure would be silent. Not time-sensitive.

## Implementation Intent
Treat an empty domain corpus as an error (non-zero exit with a clear message), keep the docs-directory-missing behavior, and add regression tests for the empty and populated cases. Align the coverage wording in `docs/00_governance/governance_04_documentation-checks.md` (GV-014, GV-023, GV-026 rows) with what the checker verifies; do not add new policy.

## Target Files or Areas
- `tools/check_docs_consistency.py`
- `tests/tools/test_check_docs_consistency_checks.py` (or a new sibling test file)
- `docs/00_governance/governance_04_documentation-checks.md`
- `tools/TOOL_DESCRIPTIONS.md` (only if the documented exit codes change)

## Required Changes
- Return a non-zero exit code when `discover_md_files` finds nothing for the selected domain.
- Add tests: empty domain folder fails, populated folder still passes, missing docs directory still fails.
- Correct any governance_04 statement that implies complete semantic coverage.

## Constraints
- Run every domain once before and after the change and confirm no currently passing domain starts failing.
- Do not change which checks each domain runs.

## Acceptance Criteria
- [ ] An empty domain folder exits non-zero with a message naming the folder.
- [ ] All eight domains still pass on the current tree.
- [ ] The new tests fail on the old behavior and pass on the new.
- [ ] `tools/TOOL_DESCRIPTIONS.md` matches the exit-code behavior, and `uv run python tools/run_validation_gates.py` reports no new finding.

## Testing Expectations
Unit tests for the empty and populated cases with `tmp_path`; run `uv run pytest tests/tools -q -k docs_consistency` and each `--domain` invocation.

## Documentation Impact
Yes, small: the checker's exit-code behavior and its stated coverage limits.

## Out of Scope
- `tools/check_contract_drift.py` behavior (unverified).
- Any new policy on semantic coverage.
- The other memo items (owner decisions tracked in the governance ledger).

## Dependencies
- Related: `issues/20261222-113439_overview004_overview-memory-wal-accuracy.md` (its validation runs this checker for the overview domain; no ordering required).

## Unresolved Questions
- Does `check_contract_drift.py` report success for an unmapped required pair? Unknown; not inspected.
- Should an empty folder be an error for every domain? Assumed yes because every domain folder is non-empty today.

## AI Implementation Instruction
Change only the empty-corpus branch, its tests, and the directly affected documentation. Do not run or alter other checkers. Report the before/after exit codes of all domains.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-121817
- **Related target files**: `tools/check_docs_consistency.py`, `tests/tools/test_check_docs_consistency_checks.py`, `docs/00_governance/governance_04_documentation-checks.md`
