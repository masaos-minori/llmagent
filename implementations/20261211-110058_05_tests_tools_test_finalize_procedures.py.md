## Goal
Pin the release-unit check of `finalize_procedures` with fixtures that fail first (`REQ-003`).

## Scope
**Release unit**: finalize-release-unit

## Assumptions
- The module already builds Plans and procedures in `tmp_path` repositories to exercise `run`; the new fixtures follow its helpers (read the file's first fixtures before adding).
- The release-unit finding text is `<doc>: names unit <u> (Phases [...]), the plan cites the row in [...]` from `append_plan_work_items._phase_findings`.
- Fails before seq 06, passes after.

## Design decisions
- One fixture with a Plan declaring `### Release units` and a procedure naming another unit; one consistent pass; one with an archived procedure under `implementations/done/` and `include_done` true.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tests/tools/test_finalize_procedures.py`

### Procedure
1. Add the three tests using the existing Plan and procedure builders of the module.
2. Run the module against the unchanged tool and confirm the mismatch test fails.

### Method
- Mismatch: `run(plan, root, apply=False, dry_run=False, include_done=False)` returns 1 and the captured output contains `names unit`.
- Consistent: returns 0 and prints the `OK:` line.
- Archived: with `include_done=True` and a procedure whose status rows are `Completed`, the new check is skipped and the result matches today's.

### Details
- New test names: `test_release_unit_mismatch_is_reported` (new), `test_release_unit_consistent_pass` (new), `test_archived_procedures_skip_the_release_unit_check` (new).

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/tools/test_finalize_procedures.py -q`; the new fixtures fail before the matching change and pass after it; `uv run ruff format` and `uv run ruff check` on the file.

## Completion criteria
- Three new tests exist; the mismatch test fails on the unchanged tool and passes after seq 06 (`REQ-003`).

## Out of Scope
- Changing existing tests or the tool.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the three release-unit tests | Pending | — | — | Files: tests/tools/test_finalize_procedures.py |
| 2 | Run the module against the unchanged tool and confirm the mismatch test fails | Pending | — | — |  |
| 3 | Run ruff format and ruff check | Pending | — | — |  |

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
- **Related target files**: `tests/tools/test_finalize_procedures.py`
