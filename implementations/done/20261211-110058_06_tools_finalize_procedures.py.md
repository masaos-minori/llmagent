## Goal
Make `finalize_procedures` run the coverage and release-unit check right after generation, by reusing `append_plan_work_items.py --dry-run` (`REQ-003`).

## Scope
**Release unit**: finalize-release-unit

## Assumptions
- `run_check(root, tool, *args)` runs another tool and returns a `CheckResult`; `_print_failures(doc, results)` prints failures and returns their count (lines 93-97 and 207-213).
- A generated procedure file name starts with the generation prefix `YYYYMMDD-HHMMSS_` (matched by `^(\d{8}-\d{6})_`); the existing tests of this module use synthetic names such as `01_doc.md` and assert `len(rec.calls) == 5`, so names without the prefix are not checked and those counts stay unchanged (found in Step 3a).
- The dry run requires `Pending` Execution Status rows, so it must be skipped for archived procedures (`include_done`).

## Design decisions
- New helper `_release_unit_results` (new) groups the non-archived procedures whose names carry the timestamp prefix and runs `append_plan_work_items.py <prefix> <plan> --dry-run` once per prefix.
- `run` appends its failures after the per-procedure loop and before the coverage check; its output keeps the tool's `FINDING:` lines.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tools/finalize_procedures.py`

### Procedure
1. Add `_release_unit_results(plan: Path, root: Path, procedures: list[Path]) -> list[CheckResult]` that collects `sorted({m.group(1) for p in procedures if (m := re.match(r"(\d{8}-\d{6})_", p.name))})` and returns `run_check(root, "append_plan_work_items.py", prefix, plan.as_posix(), "--dry-run")` for each prefix.
2. In `run`, when `include_done` is false, add `failures += _print_failures(plan.name, _release_unit_results(plan, root, procedures))` before the coverage check.
3. Leave classification, `--apply`, and the coverage call unchanged.

### Method
- The dry run exits 1 with `FINDING:` lines on a mismatch; `CheckResult.failed` is derived from the exit code.

### Details
- New symbol: `_release_unit_results` (new); `re` is already imported in the module. Size 10682 bytes before; measure after.
- Coordination: the procspec001 procedure edits a different function (`_classify_document`) of this file and lands after this one.

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/tools/test_finalize_procedures.py tests/tools/test_append_plan_work_items.py -q`; mutation check: remove the call and confirm the seq 05 mismatch test fails; ruff, mypy, bandit on the file; size gate.

## Completion criteria
- `finalize_procedures.py` exits 1 with the finding for a mismatched release unit, passes for a consistent set, skips archived procedures, and existing tests pass (`REQ-003`).

## Out of Scope
- Changing `append_plan_work_items.py`, the stale or structure checks, or `--apply`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `_release_unit_results` (new) | Completed | 20261211-113801 | 20261211-113801 | Files: tools/finalize_procedures.py Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |
| 2 | Call it from `run` for non-archived procedures | Completed | 20261211-113801 | 20261211-113801 | Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |
| 3 | Run the tests and the mutation check | Completed | 20261211-113801 | 20261211-113801 | Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |
| 4 | Run ruff, mypy, bandit, and the size gate | Completed | 20261211-113801 | 20261211-113801 | Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261211-104218_toolwf001_close-plan-work-items.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-105248_toolwf001_close-plan-work-items.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-110058
- **Related target files**: `tools/finalize_procedures.py`
