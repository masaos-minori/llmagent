## Goal
- Add a `--status` option that prints the Writer's status reply as JSON, so an operator reads the capacity readings without a new health format (REQ-005; AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/writer_main.py`: one new argument, one new read-only printer, and the module docstring line that lists the options. `--check` and the start path are not changed.

## Assumptions
- `_probe` already answers with the status reply, so this row reads through it and adds no second socket path. Verification 2026-12-07: in commit 485816540 `_probe` is at `scripts/audit_store/writer_main.py:71`, not 62, and `parse_args` is at 48 rather than 45-51; the retention row moved both. The file is 6221 B, under the 32768 B gate.
- The reply carries the state and the readings added by the server row; the printer dumps whatever the reply holds, so a reply without the new keys prints the existing three.

## Design decisions
- Print the reply with `json.dumps` and no sorting, so the output is the reply itself and not a reformatted view that a checker would have to match.
- Keep `run_check` as the exit-code path and add `run_status` (new) as the printing path, so the two behaviors do not mix and the documented exit codes stay as they are.

## Alternatives considered
- `N/A: single-option change with no public contract, no persistence and no security impact.`

## Implementation
### Target file
`scripts/audit_store/writer_main.py`
### Procedure
- Add `--status` to `parse_args` (line 48 in commit 485816540, was 45-51) with `action="store_true"`.
- Add `run_status` (new): probe once, print `json.dumps` of the reply, and return the existing not-ready exit code when nothing answers.
- Dispatch `--status` in `main` before the start path, the way `--check` is dispatched.
- Update the docstring usage line (the option list is at line 4, the usage sentence at 3) to list `--status` and state that it prints the reply as JSON. The exit-code block at lines 6 and 16 documents 0/3/4; `--status` does not add a new code, so the docstring's code list stays as it is.
### Method
- Read-only: no socket is created, no store is opened, no file is written.
### Details
- The output contains only the reply fields, so no path, uid or identity is printed, which is what AC-5 requires.

### Companion test files
- `tests/audit_store/test_writer_main.py`
  - Procedure: call `run_status` (new) against a stand-in that answers and against one that does not, assert the printed JSON holds the state and the readings, and keep the existing `--check` cases unchanged.
  - Validation: `uv run pytest tests/audit_store/test_writer_main.py -q` passes.

## Compatibility considerations
- `N/A: no consumer reads the standard output of the entry point today.`

## Security considerations
- `N/A: prints the same fields the `status` reply already carries to a peer already allowed to connect.`

## Rollback considerations
- Revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_writer_main.py -q`
- `uv run ruff check`, `uv run mypy`, `uv run lint-imports` — no new finding.

## Completion criteria
- `--status` prints the reply as JSON with the state and the readings, prints nothing when no Writer answers, returns the existing not-ready exit code, and `--check` behavior is unchanged.

## Out of Scope
- The reply contents, which belong to the server row, and any alerting on the readings.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the argument, the printer and the docstring line | Completed | 20261207-233353 | 20261207-233353 | --status added to parse_args as store_true, run_status added as the printing path (probe once, json.dumps of the reply, EXIT_NOT_READY when nothing answers), dispatched in main after --check, usage line lists --status and the sentence states it prints the reply as JSON. Exit-code block unchanged. Citations corrected by Step 3b (parse_args at 48, _probe at 71). |
| 2 | Add the cases to the companion test per Validation plan | Completed | 20261207-233353 | 20261207-233353 | tests/audit_store/test_writer_main.py, class TestStatus: prints the reply as JSON through the stand-in listener (state and readings), prints nothing and returns the not-ready code when nobody answers, and keeps the existing --check cases unchanged; 26 passed, 3 new. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261207-233353 | 20261207-233353 | ruff format and check pass; mypy clean on this file; file is 6946 B, under the 32768 B gate. lint-imports runs once at the end of the batch. End of batch run: full suite 18079 passed, 6 skipped; coverage run with the section 7 filter 17962 passed, 4 skipped, diff coverage 97 percent over 248 changed lines, above the 90 gate. Two failures in that parallel run (tests/eventbus/test_eventbus_health.py, tests/audit_store/test_retention.py) did not reproduce in isolation or in a repeated parallel run and match no member's changed-file list, so they are recorded as load-dependent flaky, not as batch failures. |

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
- **Requirement ID**: `REQ-005` (the readings are visible through `--status`)
- **Source issue**: `issues/20261207-100130_auditops002_audit-capacity-health.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112511_auditops002_audit-capacity-health.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-160457
- **Related target files**: `scripts/audit_store/writer_main.py`, `tests/audit_store/test_writer_main.py`
