## Goal
- Move the reply contract pins for the query row shape from 17 fields to 19, and measure the largest bounded
  reply with the two added fields inside the maintenance frame limit (REQ-001; AC-4; UNK-01).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the pinned field set and count, its comment, and the full-cap reply size test in
  `tests/audit_store/test_maintenance_protocol.py`.
- Out of scope: every other pinned set in this module (`REPLY_FIELDS`, `FINDING_FIELDS`, `MAINTENANCE_ARGS`).

## Assumptions
- The pins are the only place a hard-coded field count exists in this module; consumers that build rows from
  `QUERY_ROW_FIELDS` need no change (Plan Consumer scan).
- Cross-plan overlap (`tests/audit_store/test_maintenance_protocol.py`, `plans/20261212-180559_audout003_operator-resolution-audit-event.md`):
  that Plan pins the kind set and the per-kind arguments in the same module. Compatible, additive; only line
  numbers move.

## Design decisions
- Keep the count assertion as a separate check (`len(...) == 19`) so a single added name is visible as a
  failure of the contract rather than a set diff.

## Alternatives considered
- N/A: this row only moves pinned values; no design choice is introduced.

## Implementation
### Target file
`tests/audit_store/test_maintenance_protocol.py`

### Procedure
- Add `"outcome"` and `"write_outcome"` to the pinned `QUERY_ROW_FIELDS` literal at lines 247-266, in the same
  order as the module, and change the count at line 267 from 17 to 19.
- Reword the comment at lines 246-247 so it states the reply shape as the contract fields with the two outcome
  fields included, without citing the decision date.
- Update the full-cap reply test at line 328 so the fixture row carries the 19 fields and the assertion still
  compares the encoded frame against 1048576 B.

### Method
- If the 1000-row reply with 19 fields exceeds the configured frame, report the measurement before changing any
  limit (UNK-01); do not lower `query_row_cap` or the frame limit inside this test.

### Details
- The comment above the pins and the test docstring at line 328 both say "17 fields"; both must read 19.

## Compatibility considerations
- `tests/audit_store/test_maintenance_query.py` compares `ROW_FIELDS` with `QUERY_ROW_FIELDS`, so this row and
  row 4 must land in the same commit as row 2.

## Security considerations
- N/A: test-only change inside the existing test fixtures.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_maintenance_protocol.py -q`
- `uv run ruff format --check tests/audit_store/test_maintenance_protocol.py`, `uv run ruff check tests/audit_store/test_maintenance_protocol.py`, `uv run mypy tests/audit_store`

## Completion criteria
- The pinned set has 19 names including `outcome` and `write_outcome`; the count assertion matches; the full-cap
  test passes and records whether the 19-field reply fits 1048576 B.

## Out of Scope
- Changing the frame limit, `query_row_cap`, or the projection.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the pinned set, the count, and the size test | Completed | 20261213-090025 | 20261213-090025 | Files: tests/audit_store/test_maintenance_protocol.py. UNK-01 answered by the measurement: the 1000-row 19-field reply encodes to 714056 B, inside the 1048576 B maintenance frame limit and outside 524288 B; no limit was changed. The fixture row uses the longest vocabulary values, outcome rejected and write_outcome termination_unconfirmed. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-101111 | 20261213-101111 | Verification at revision 9346491e3a82: structure and stale-reference checks clean, evidence freshness unchanged 4 changed 0. Targeted run 37 passed. ruff format and check Pass; mypy on the changed file Pass, and the 23 mypy findings under tests/audit_store are in modules this row did not change. End-of-batch full suite with coverage and diff-cover still pending, so the row stays In Progress per Batch mode plan batch. |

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
- **Requirement ID**: `REQ-001` (reply row field set pins)
- **Source issue**: issues/20261211-102349_audout002_audit-backed-reconciler.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-142431_audout002_audit-backed-reconciler.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-004832
- **Related target files**: `tests/audit_store/test_maintenance_protocol.py`
