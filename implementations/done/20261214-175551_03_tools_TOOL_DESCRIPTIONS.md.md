## Goal

- Rewrite the two rows of `tools/TOOL_DESCRIPTIONS.md` that plan
  `20261214-003839_reqtrace001_traceability-verification-reqs` row 3 owns, so they state the whole-table behavior,
  the verification-only row, the `itself` rule, and the new `unmapped:` reports that the tool procedure
  `20261214-175551_01` adds (`REQ-006`, the documentation record; `AC-6`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-read the target file immediately before editing. Measured 2026-12-14 at HEAD `17baa1e2d`: the inventory row is
  at line 156 and the detail row at line 377.
- Three other active Plans in this batch edit this file and may add rows, so line numbers shift; locate each row by
  the tool name in its first cell and never by a remembered line number (the Plan's own Assumptions say the same).
- `tools/check_tool_descriptions_sync.py` verifies file-to-row existence both directions, the
  `<verb>_<target>.py` naming convention, and dangling `tools/<name>.py` references in CI or hook configuration; it
  does not parse row prose, so the wording contract is the Plan's `AC-6` and the file header.
- No tool is added or removed, so no new allowed-verb word is needed (`tools/check_tool_descriptions_sync.py:47-50`).

## Design decisions
- Edit only the two rows this Plan owns, one after the other, and re-run the sync checker after each edit
  (Plan, Assumptions and Validation plan).

## Alternatives considered
- N/A: revert the commit; the row set is fixed by the tool inventory, so no alternative shape is worth weighing.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
- Phase 5 of the Plan, the record half: rewrite the two rows in place.

### Method
- Line 156 (inventory row): keep the read-only-by-default statement and add that every Requirement in the Plan's
  `## Requirements` list gets a row, including one no target row cites whose target cell is
  `N/A: verification only, no file row`.
- Line 377 (detail row): state the second row source, the derived step and acceptance cells, the `itself`
  resolution for a test-module row, and that what cannot be derived is reported on standard error and never guessed.

### Details
- The `--insert` and `--columns` wording already present in the inventory row stays, since the writing half does not
  change (Plan D6).

## Compatibility considerations
- The sibling Plans own the `check_ci_results.py`, `compare_test_baseline.py`, `run_tests_at_ref.py`, and
  `run_validation_gates.py` rows; no row is edited by two Plans and no behavior claim overlaps between them, so the
  overlap report's finding is judged compatible (Plan, Assumptions).

## Security considerations
- N/A: description text only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` exits 0 after each row edit (T-006, AC-6).
- `uv run python tools/run_validation_gates.py` on the changed file after `git add -N` for the procedure docs.

## Completion criteria
- The two rows describe the behavior the implementation actually produces, including the two derivations and the
  reports, and the checker reports no drift (AC-6).
- The rows owned by the sibling Plans are byte-identical to their pre-edit state (AC-6).

## Out of Scope
- Adding or removing rows, renaming tools, and editing rows owned by the sibling Plans.
- The code change itself (`20261214-175551_01`) and the skill sentence (`20261214-175551_04`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the two rows this Plan owns (by tool name, not line number) | Completed | 20261215-072744 | 20261215-072744 | REQ-006 both rows rewritten in place, located by tool name; only these two rows changed (git diff: 2 insertions, 2 deletions) |
| 2 | Run the documentation checkers: `tools/check_tool_descriptions_sync.py` and `tools/run_validation_gates.py` | Completed | 20261215-072744 | 20261215-072744 | `git add -N` the untracked procedure docs first check_tool_descriptions_sync.py exits 0 after each row edit; run_validation_gates.py passes on the changed file; rows match the behavior implemented by 20261214-175551_01 |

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
- **Requirement ID**: `REQ-006` (the documentation record for the whole-table behavior)
- **Source issue**: `issues/20261213-170617_reqtrace001_traceability-verification-reqs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-003839_reqtrace001_traceability-verification-reqs.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-175551
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
