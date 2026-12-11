## Goal
Pin the release-unit check of `finalize_procedures` with fixtures that fail first (`REQ-003`).

## Scope
**Release unit**: finalize-release-unit

## Assumptions
- The module's `repo` fixture writes `plans/<PLAN_NAME>` and two procedures named `01_doc.md` and `02_doc.md`; `Recorder` replaces `fp.run_check` by monkeypatch and returns scripted exit codes keyed by `(tool, last argument)`; the existing tests assert `len(rec.calls) == 5` (lines 164-212, checked in Step 3a).
- The new fixtures add procedures with real-looking names (`20261211-000000_01_x.md`) so the new check runs for them; the existing synthetic names are not checked, so the pinned call counts stay.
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
- Mismatch: with `Recorder({("append_plan_work_items.py", "--dry-run"): (1, "FINDING: x names unit u")})` and a timestamp-named procedure, `fp.main([plan, "--root", root])` returns 1 and the output contains `append_plan_work_items.py` and the finding.
- Consistent: the default Recorder; returns 0 and prints the `OK:` line; the recorded calls include one `append_plan_work_items.py` call with `--dry-run`.
- Archived: with `--include-done` (or `include_done=True`) the Recorder sees no `append_plan_work_items.py` call.
- Existing synthetic-name tests keep `len(rec.calls) == 5`.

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
| 1 | Add the three release-unit tests | Completed | 20261211-113801 | 20261211-113801 | Files: tests/tools/test_finalize_procedures.py Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |
| 2 | Run the module against the unchanged tool and confirm the mismatch test fails | Completed | 20261211-113801 | 20261211-113801 | Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |
| 3 | Run ruff format and ruff check | Completed | 20261211-113801 | 20261211-113801 | Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |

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
