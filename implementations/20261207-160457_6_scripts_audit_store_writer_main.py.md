## Goal
- Add a `--status` option that prints the Writer's status reply as JSON, so an operator reads the capacity readings without a new health format (REQ-005; AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/writer_main.py`: one new argument, one new read-only printer, and the module docstring line that lists the options. `--check` and the start path are not changed.

## Assumptions
- `_probe` (line 62) already answers with the status reply, so this row reads through it and adds no second socket path.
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
- Add `--status` to `parse_args` (line 45-51) with `action="store_true"`.
- Add `run_status` (new): probe once, print `json.dumps` of the reply, and return the existing not-ready exit code when nothing answers.
- Dispatch `--status` in `main` before the start path, the way `--check` is dispatched.
- Update the docstring usage line (line 3) to list `--status` and state that it prints the reply as JSON.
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
| 1 | Add the argument, the printer and the docstring line | Pending | — | — | |
| 2 | Add the cases to the companion test per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
