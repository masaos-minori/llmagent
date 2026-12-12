# Make the Known Deviation sync check scan the whole corpus for dangling IDs

## Priority
Medium

## Summary
`tools/check_known_deviation_sync.py` is meant to report a Known Issue ID cited outside the ledger that has no ledger entry, but its reference scan covers two files because the canonical-document discovery returns the whole corpus. A cited ID such as SHARED-009 therefore passes. Fix the discovery, make the scan size visible, and list the findings the corrected check produces on the current corpus.

## Background
- `collect_issues` scans `discover_reference_docs()`, which is every document except those of `discover_canonical_docs()`; measured on 2026-12-11, `discover_canonical_docs()` returns 179 files (the whole `docs/` corpus, including `security_01_architecture-and-trust-boundaries.md`) and `discover_reference_docs()` returns 2 (`00_index.md`, `test_audit_report.md`) (Operationally observed; `tools/check_known_deviation_sync.py` lines 155-205, 533-558).
- The module docstring lists failure mode 4: a document that cites a Known Issue ID with no entry is an ERROR (Explicit in code). `docs/91_security/security_01_architecture-and-trust-boundaries.md:125` cites SHARED-009, which has no entry (`rg "^#### SHARED-"` lists SHARED-003 to SHARED-006), and the check exits 0 (Operationally observed).
- `docs/00_governance/governance_04_documentation-checks.md` (GV-022) documents the dangling-ID rule as an Error (Explicit in docs).
- The documentation Plan adrdev001 removes the two live SHARED-009 citations, so the corrected check should find no new ERROR once that Plan is implemented (Derived from confirmed evidence).

## Problem
The dangling-ID check cannot detect the cases it exists for, so a resolved ledger entry can stay referenced in current specifications unnoticed.

## Reason for Change
The gate reports success without checking what it claims to check, the same class of gap as the validator hardening Issue adrval001.

## Implementation Intent
Restrict `discover_canonical_docs()` to the Known Issue ledger document(s) (the files the parser actually reads entries from), print the number of reference documents scanned, and fail when that number is implausibly small. Run the corrected check on the corpus and list each new finding in the change report instead of fixing documents in the same change.

## Target Files or Areas
- `tools/check_known_deviation_sync.py`
- `tests/tools/test_check_known_deviation_sync.py`

## Required Changes
- Narrow the canonical-document discovery to the ledger, keeping the reverse and ADR checks unchanged.
- Report the count of scanned reference documents and add a guard for an empty or tiny scan.
- Add a fixture with a dangling ID in a nested directory that fails before the fix.
- Record every new finding the corrected check reports on the live corpus as a follow-up item.

## Constraints
- Severity and exit-code contract of the check stay unchanged.
- No document edit in this change; new corpus findings are listed, not fixed.
- `tools/check_known_deviation_sync.py` is 24130 bytes with no baseline row.

## Acceptance Criteria
- A fixture with a dangling ID in a nested document is reported before commit gates pass; it is not reported by the unfixed tool.
- The number of scanned reference documents is printed and is near the corpus size on the live tree.
- The live-corpus run is recorded with each finding listed.

## Testing Expectations
Unit tests in the named test modules that fail before the change and pass after it, a mutation check (revert one change and confirm its test fails), Documentation consistency of `tools/TOOL_DESCRIPTIONS.md` (`uv run python tools/check_tool_descriptions_sync.py`) and the tool validation sequence of `routing.md` "Adding a new tool" (ruff format and check, mypy on the file, bandit, a smoke run on live data).

## Documentation Impact
`docs/00_governance/governance_04_documentation-checks.md` only if the documented scan scope differs from the corrected one.

## Out of Scope
- Editing the documents that the corrected check flags.
- The adrval001 validator gaps.

## Dependencies
- Sequencing only: implement after the adrdev001 Plan so the two known SHARED-009 citations are already removed.

## Unresolved Questions
- Which files the ledger parser should treat as canonical (`Needs confirmation`; read `parse_canonical_statuses` and `discover_canonical_docs` before changing).

## AI Implementation Instruction
Reproduce with a fixture first. Do not edit documents. Measure the live-corpus result and list each finding. Report commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-104221
- **Related target files**: `tools/check_known_deviation_sync.py`, `tests/tools/test_check_known_deviation_sync.py`
