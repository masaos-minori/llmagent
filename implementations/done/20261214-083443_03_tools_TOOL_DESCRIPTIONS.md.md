## Goal

- Rewrite the single `check_ci_results.py` row in `tools/TOOL_DESCRIPTIONS.md` so its description states the per-commit mode procedure `20261214-083443_01` adds — commit selector, failed jobs and steps, error-text groups, hook ids, baseline marks, bounded wait — while `tools/check_tool_descriptions_sync.py` keeps passing and the rows owned by the four sibling Plans stay untouched (`AC-7`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The row to edit is the table row whose first cell names `check_ci_results.py`; it sits at line 195 measured 2026-12-14, but a sibling Plan (`plans/20261214-072327_testsel001_impact-selected-cycle-tests.md`) adds a row to this file, so locate the row by its tool name and never by a remembered line number.
- `tools/check_tool_descriptions_sync.py` verifies file-to-row existence both directions, the `<verb>_<target>.py` naming convention, and dangling `tools/<name>.py` references in CI/hook configuration; it does not parse row prose. The wording contract itself is the Plan's `AC-7` and the header of `tools/TOOL_DESCRIPTIONS.md`.
- The `gh` authenticated fact this row's behavior depends on is already recorded in `rules/toolchain-extras.md` (re-verified this cycle: `gh run view 49086513064 --json status,conclusion,jobs` returned real data).

## Design decisions
- Keep the row's category cell `Test` and the fixed three-cell table shape; extend only the description cell. One row, one sentence set, in the file's existing terse register (what the tool does, the allowlist, the exit codes).
- Name the new options in the row (`--commit`, `--wait`, `--interval`, `--timeout`) because the Plan's `Validation plan` row 7 requires the options to appear in this row and in `rules/toolchain-extras.md` (procedure 04), and `AC-7` requires the description to match the tool's behavior.

## Alternatives considered
- Add a second row for the per-commit mode: rejected — the file is a per-tool inventory (`tools/` file to row), not a per-command inventory; one tool keeps one row.
- Also rewrite the `Exit codes:` convention paragraph near the top of the file (it mentions this tool's explicit `return 2` as an example): rejected — that example stays true after the change and belongs to the CLI-convention Plan, not this one.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
- Replace the description cell of the `check_ci_results.py` row in place; touch no other row.

### Method
- One edit: find the row starting with `` | `check_ci_results.py` | `` and rewrite its third cell to cover, in this order: recent-run grouping report (existing behavior), per-commit mode behind `--commit <sha-or-prefix>` (run state, failed jobs with failed step names, failed tests grouped by the pytest summary line's error text with counts, failed `pre-commit` hook ids, `known`/`not in baseline` marks through the known-failure baseline), bounded polling behind `--wait` with `--interval`/`--timeout` defaults, the fixed read-only gh allowlist (`run list`, `run view`), and exit `0`/`1`/`2`.

### Details
- Keep the existing phrases the sibling rows and `rules/toolchains` references rely on: "Read-only CI result reporter", the allowlist wording, and the `0`/`1`/`2` exit triple; append the per-commit clauses rather than re-deriving the sentence from scratch.
- Do not add line-number citations inside the new cell content: `detect_stale_references.py` treats prose of the form "line N links <path>" as a file line citation, and this file's rows are line-cited by other Plans.

## Compatibility considerations
- `rules/toolchain-extras.md` describes the same tool and is procedure `20261214-083443_04`; both rows must describe the same post-change behavior in the same commit chain (Plan `AC-7`).
- Four other frozen Plans edit other rows of this file (`compare_test_baseline.py`/`run_tests_at_ref.py`, `generate_requirement_traceability.py`, `run_validation_gates.py`, and one new row). The Plan's `Assumptions` — verified this cycle by `tools/check_plan_target_overlaps.py` — records the overlap as compatible: disjoint rows, edits applied one after the other, `tools/check_tool_descriptions_sync.py` re-run after each.
- `tools/check_tool_descriptions_sync.py` also runs inside `tools/run_validation_gates.py` and the pre-commit hook; this edit adds no tool file, so existence and naming checks are unaffected.

## Security considerations
- Documentation only; no execution surface.

## Rollback considerations
- Revert the row edit together with procedure 01's tool change; the file is pure documentation.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` — exit 0 (`AC-7`).
- `uv run python tools/detect_stale_references.py tools/TOOL_DESCRIPTIONS.md` after the edit — no new stale findings against the tool file.
- Diff review: only the `check_ci_results.py` row changed (`git diff` shows one hunk in this file).
- `uv run python tools/run_validation_gates.py --base <sha>` — the sync gate passes with the new row (`rules/toolchain.md` section 10).

### Verification corrections applied this cycle
- Row-number correction: the row this procedure rewrites reads at `tools/TOOL_DESCRIPTIONS.md`:196, one later than the line number the Assumptions bullet recorded; the row was located by tool name as that bullet prescribes.
- Live measurements for this cycle: 206,433 B before the edit and 206,839 B after it, so the row grew by 406 B, and `git diff` shows one hunk in this file. `tools/check_tool_descriptions_sync.py` exits 0 after the edit, and `tools/run_validation_gates.py` reports `Pass` for it.

## Completion criteria
- The `check_ci_results.py` row names all four new options, states the per-commit report contents (state, failed jobs/steps, error-text groups, hook ids, baseline marks) and the `0/1/2` exit contract, `check_tool_descriptions_sync.py` exits 0, and no other row in the file is touched.

## Out of Scope
- `tools/check_ci_results.py` (procedure 01), `tests/tools/test_check_ci_results.py` (procedure 02), `rules/toolchain-extras.md` (procedure 04).
- The rows the four sibling Plans own in this file, and the file's top-level exit-code convention paragraph.
- `docs/*.md`: this change's operational home is `rules/toolchain-extras.md` (`docs/00_index.md` has no task-scope row mapping a `tools/` inventory edit into `docs/`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261214-154500 | 20261214-154500 | row located by tool name at line 196, description cell rewritten |
| 2 | Add or update tests per Validation plan | Completed | 20261214-154500 | 20261214-154500 | gate-validated documentation, no new test node |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261214-154500 | 20261214-154500 | check_tool_descriptions_sync exit 0, gates Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261214-154500 | 20261214-154500 | companion is procedure 04 |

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
- **Requirement ID**: `AC-7` (`REQ-001` to `REQ-006` describe the behavior this row records)
- **Source issue**: `issues/done/20261213-170615_ciresult001_ci-results-per-commit.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-000614_ciresult001_ci-results-per-commit.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-083443
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
