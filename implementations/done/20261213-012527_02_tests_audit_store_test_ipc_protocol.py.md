## Goal
- Move the pinned reply set to eight codes and add the persisted success case, so the new code and field are pinned as
  contract values (REQ-001; AC-1).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `TestReplies` in `tests/audit_store/test_ipc_protocol.py` — the exact-set pin at lines 139-147 and one new
  case next to `test_ok_reply_carries_fields` at line 121.
- Out of scope: the frame-grammar tests, the request-kind tests, the event payload tests.

## Assumptions
- The parametrized test at lines 124-126 already builds a reply for every member of the set, so the new code is
  covered by it once the set changes; only the exact-set literal and one field assertion are added.
- The pinned test name states no count, so it does not need renaming.

## Design decisions
- Assert the field name through the module constant rather than a literal string, which is the point of naming it in
  row 1.
- Step 3b correction (adversarial verification, 20261213): the assertion as first written,
  `mod.ok_reply(record_hash="h", mod.FIELD_PERSISTED)`, is a SyntaxError — a positional argument cannot follow a keyword
  argument, and `ok_reply` takes only `**fields`. The constant is still asserted through the module, as this section
  intends, by unpacking it: `mod.ok_reply(record_hash="h", **{mod.FIELD_PERSISTED: True})`. The capacity case is at
  lines 132-137, not 133-138.

## Alternatives considered
- N/A: pin-only change plus one added case for row 1.

## Implementation
### Target file
`tests/audit_store/test_ipc_protocol.py`

### Procedure
- Add `"append_unknown"` (new) to the literal set in `test_reply_set_is_exactly_the_typed_codes` (lines 139-147).
- Add `test_persisted_reply_carries_the_field` (new) in `TestReplies`, next to `test_ok_reply_carries_fields`:
  `assert mod.ok_reply(record_hash="h", mod.FIELD_PERSISTED) == {"ok": True, "record_hash": "h", "persisted": True}`.
- Add `test_unknown_append_code_builds_an_error_reply` (new) in the same class, in the style of the capacity case at
  lines 133-138, asserting `mod.error_reply(mod.ERR_APPEND_UNKNOWN)` equals the reply with that code.

### Method
- Keep the existing parametrized test unchanged; it covers the new code automatically.

### Details
- Do not add a code or field assertion beyond the two the requirement names.

## Compatibility considerations
- Row 1 must land in the same commit; with the module unchanged the pin fails.
- The refusal tests that parametrize over `REPLY_ERRORS` in `tests/audit_store/test_socket_writer.py` and
  `tests/audit_store/test_maintenance_cli.py` are unaffected.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_ipc_protocol.py tests/audit_store/test_store.py -v`
- `uv run ruff format --check tests/audit_store/test_ipc_protocol.py`, `uv run ruff check tests/audit_store/test_ipc_protocol.py`,
  `uv run mypy tests/audit_store`

## Completion criteria
- The pinned set contains `append_unknown` (new), the persisted reply case passes, and the parametrized code test still
  passes.

## Out of Scope
- The Writer and client behavior tests (rows 6 and 9).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the exact reply set pin | Completed | — | 20261213-122959 | Files: tests/audit_store/test_ipc_protocol.py; stale check clean; freshness re-verified test_maintenance_cli.py line 413 (parametrized refusal over REPLY_ERRORS, unaffected); pin literal gains append_unknown |
| 2 | Add the persisted reply case and the unknown-code case | Completed | — | 20261213-122959 | persisted reply case and unknown-code case added; the procedure's assertion form was a SyntaxError, corrected to **{mod.FIELD_PERSISTED: True} (Design decisions) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261213-122959 | 41 passed (test_ipc_protocol + test_store); ruff format/check pass; test taxonomy pass; mypy tests/audit_store reports 23 pre-existing findings in test_capacity/test_events/test_store/test_maintenance_cli, none in this file; full suite runs once at end of batch. Steps 5-6 N/A: no documentation row |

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
- **Requirement ID**: `REQ-001` (the pinned reply set and the persisted success reply)
- **Source issue**: issues/20261211-103015_auditack001_audit-append-uncertainty.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-182918_auditack001_audit-append-uncertainty.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-012527
- **Related target files**: `tests/audit_store/test_ipc_protocol.py`
