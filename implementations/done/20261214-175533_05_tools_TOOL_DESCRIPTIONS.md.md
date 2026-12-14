## Goal

- Rewrite the three tool rows in `tools/TOOL_DESCRIPTIONS.md` that plan
  `20261214-002207_basecmp001_baseline-rerun-classify` row 5 owns, so the description text names the
  classification options the procedures add and the no-skip rule (`REQ-008`, the documentation record), while the
  rows owned by the sibling Plans in this batch stay untouched (`AC-8`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-read the target file immediately before editing. Measured 2026-12-14 at HEAD `17baa1e2d`: the
  `compare_test_baseline.py` rows are at `:149` and `:335`, and the `run_tests_at_ref.py` row is at `:245`.
- Three other active Plans in this batch edit this file and add rows, so line numbers shift; locate each row by the
  tool name in its first cell and never by a remembered line number (the Plan's own Assumptions say the same).
- `tools/check_tool_descriptions_sync.py` verifies file-to-row existence both directions, the
  `<verb>_<target>.py` naming convention, and dangling `tools/<name>.py` references in CI or hook configuration;
  it does not parse row prose, so the wording contract is the Plan's `AC-8` and the file header.
- `tools/TOOL_DESCRIPTIONS.md` is not a covered instruction file for `tools/check_skill_size.py`, which covers
  `skills/**`, `rules/*.md`, `prompts/*.md`, `templates/*.md`, `routing.md`, `AGENTS.md`, `CLAUDE.md`.

## Design decisions
- Edit only the three rows this Plan owns, one after the other, and re-run the sync checker after each edit
  (Plan, Assumptions and Validation plan row 10).

## Alternatives considered
- N/A: revert the commit; the row set is fixed by the tool inventory, so no alternative shape is worth weighing.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
- Phase 6 of the Plan, the record half: rewrite the three rows in place.

### Method
- `:149` (Tool table row, `compare_test_baseline.py`): state the classification options — `--rerun-alone`,
  `--at-ref [REF]`, `--python` — the observation labels, and that the default run stays read-only.
- `:335` (detail-table row, `compare_test_baseline.py`): add the delegation to `tools/run_tests_at_ref.py` and the
  exit-code-only verdicts, and keep the explicit `--update` and `--add` modes named.
- `:245` (`run_tests_at_ref.py`): add `--junitxml <path>` and keep the no-skip, no-deselect, no-xfail rule
  (`REQ-005`).

### Details
- No row is added or removed; no tool name changes, so `tools/check_tool_descriptions_sync.py` only needs the
  edited rows to stay parseable (Plan, Predictable fallout check).

## Compatibility considerations
- The sibling Plans own the `check_ci_results.py` row at `:196`, the `generate_requirement_traceability.py` rows at
  `:156` and `:377`, and the `run_validation_gates.py` rows at `:244` and `:406`; no row is edited by two Plans and
  the overlap report's finding is judged compatible (Plan, Assumptions).

## Security considerations
- N/A: description text only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` exits 0 after each row edit (T-006, Validation plan row 10).
- `uv run python tools/run_validation_gates.py` on the changed file after `git add -N` for the procedure docs.

## Completion criteria
- The three rows name the options the procedures actually add, and the checker reports no drift (AC-8).
- The rows owned by the sibling Plans are byte-identical to their pre-edit state (AC-8).

## Out of Scope
- Adding or removing rows, renaming tools, and editing rows owned by the sibling Plans.
- The code changes themselves: procedures `20261214-175533_01` and `20261214-175533_02`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the three rows this Plan owns (`:149`, `:335`, `:245` by tool name) | Completed | 20261215-011200 | 20261215-011200 | REQ-008; rows located by tool name, `git diff` shows exactly these three rows changed |
| 2 | Run the documentation checkers: `tools/check_tool_descriptions_sync.py` and `tools/run_validation_gates.py` | Completed | 20261215-011200 | 20261215-011200 | `git add -N` the untracked procedure docs first; both exit 0. Note: the `:335` row's "It never runs pytest" claim was qualified, because `--rerun-alone` does run pytest for the new ids |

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
- **Requirement ID**: `REQ-008` (the documentation record for the new options)
- **Source issue**: `issues/20261213-170616_basecmp001_baseline-rerun-classify.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-002207_basecmp001_baseline-rerun-classify.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-175533
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
