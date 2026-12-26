## Goal
Test the Plan-backed exception for a missing directory and the new hint text (`REQ-001` to `REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: new tests and the hint constant; the existing tests stay unchanged.

## Assumptions
- `test_declared_new_target_with_missing_directory_is_reported` and `test_new_companion_in_missing_directory_reports_dir_missing` write procedures without a `Source plan` line, so they keep reporting `new_target_dir_missing` after the change.

## Design decisions
- One new test class `TestPlanCreatedDirectory` (new) with a helper that writes `plans/<name>.md` (a minimal `## Implementation Target Files` table with `File Path` and `Change Responsibility` columns) and a procedure with `### Target file`, an optional `### Companion test files` section, and a `## Traceability` `Source plan` line.

## Alternatives considered
N/A: unit tests in the existing module.

## Implementation
### Target file
`tests/tools/test_detect_stale_references.py`

### Procedure
1. Add `TestPlanCreatedDirectory` (new) after `TestFromProcedureDeclaredNewTarget`, with a static helper that writes the Plan under `plans/` or `plans/done/` and the procedure under the temporary root.
2. Add tests: `pkg/new_mod.py` (new) with `pkg/` absent and a `Create` row passes (no mismatch); the same with the Plan under `plans/done/`; a nested `a/b/new_mod.py`; a companion `tests/newdir/test_new.py` (new) with a `Create` row passes.
3. Add tests that still report `new_target_dir_missing`: no `Source plan` line; a `Source plan` naming a file that does not exist; a path not in the Plan; a row whose `Change Responsibility` starts with `Modify`.
4. Add a test that a file which already exists is `new_target_exists` even with a `Create` row.
5. Add a hint constant for `new_target_dir_missing` and a test in `TestFixHints` that the summary line equals it.

### Method
- Use `StaleResult.from_procedure(proc, source_dir=tmp_path)` and the class's `_types` helper pattern for the finding kinds.

### Details
- The helper's Plan text needs only the `## Implementation Target Files` heading, the header row with `File Path` and `Change Responsibility`, the separator, and one row per path.

## Compatibility considerations
N/A: test code.

## Security considerations
N/A: test code.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_detect_stale_references.py -q`; ruff on the module.

## Completion criteria
- Every case listed in Procedure has a passing test, and the two existing rejection tests pass unchanged.

## Out of Scope
- Changing existing tests.

- The detector's other checks (symbols, imports, line citations, `# Before:` blocks), creating directories from any tool, and the binmod001 Plan and its procedures (Plan Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `TestPlanCreatedDirectory` (new) and the hint test | Completed | 20261226-154109 | 20261226-154109 |  |
| 2 | Run the tests and ruff | Completed | 20261226-154109 | 20261226-154109 |  |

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
- **Requirement ID**: `REQ-001` (primary target), `REQ-002` (companion), `REQ-003` (keep the finding otherwise), `REQ-004` (hint text)
- **Source issue**: issues/20261226-151338_stalenewdir001_new-package-target-dir.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-151927_stalenewdir001_new-package-target-dir.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-152845
- **Related target files**: `tests/tools/test_detect_stale_references.py`
