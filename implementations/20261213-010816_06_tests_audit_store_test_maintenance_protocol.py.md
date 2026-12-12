## Goal
- Move the pinned maintenance vocabulary to include `resolve`, and add the request cases for the new kind (REQ-002;
  AC-5).

## Scope
**Release unit**: kind-dispatch

- In scope: `tests/audit_store/test_maintenance_protocol.py` — the kind pin, the argument pins, the reply field pin,
  and two new request tests.
- Out of scope: the reply-row field pins elsewhere in the module (`QUERY_ROW_FIELDS` at lines 247-267), the
  frame-limit test.

## Assumptions
- The kind pin's test name states the count ("the seven maintenance commands"), so the name and the set change
  together; a set-only change would leave the name stating a false count.
- Cross-plan overlap (`tests/audit_store/test_maintenance_protocol.py`, `plans/20261212-142431_audout002_audit-backed-reconciler.md`):
  that Plan moves the reply-row pin to 19 fields in the same module. Compatible, additive; only line numbers move.

## Design decisions
- Keep each pin as an exact-value assertion, which is what makes a vocabulary addition visible as a contract change.

## Alternatives considered
- N/A: pin-only change plus two added cases for row 5.

## Implementation
### Target file
`tests/audit_store/test_maintenance_protocol.py`

### Procedure
- Add `mod.KIND_RESOLVE` to the pinned kind set at line 26 and rename its test to
  `test_kind_set_is_the_eight_maintenance_commands` (new) (new name).
- Add the resolve argument pin in the argument test group: `assert mod.MAINTENANCE_ARGS[mod.KIND_RESOLVE] ==
  frozenset({"operation_id"})` and a parse case that a request with `operation_id` parses and a request with another
  argument is refused, placed with the per-kind argument tests (around line 124).
- Keep the typed-identifier loop at line 209 unchanged: `operation_id` is already a typed argument name.
- Add `"resolved"` to the pinned `REPLY_FIELDS` literal at lines 234-244.
- Add `test_resolve_requires_the_operation_identifier` (new): a request with only `operation_id` parses; a request
  with `operation_id` plus `filter_column` is refused; a request without `operation_id` is refused.
- Add `test_reply_with_the_resolution_count_passes` (new): `maintenance_reply(mod.KIND_RESOLVE, resolved=1)` builds a
  reply whose fields are inside the pinned set.

### Method
- Assert refusal through the existing `ProtocolError` pattern used by `TestRefusals`.

### Details
- Do not change the reply-row pins or the count tests owned by the other Plan.

## Compatibility considerations
- Row 5 must land in the same commit; with the module unchanged these pins fail.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_maintenance_protocol.py -v`
- `uv run pytest tests/audit_store -q` (the modules that import the protocol without pinning these sets)
- `uv run ruff format --check tests/audit_store/test_maintenance_protocol.py`, `uv run ruff check tests/audit_store/test_maintenance_protocol.py`,
  `uv run mypy tests/audit_store`

## Completion criteria
- The kind pin has eight kinds including `resolve`, the argument pin names `operation_id`, the reply pin includes
  `resolved`, and the three new cases pass.

## Out of Scope
- The reply-row field pins owned by `plans/20261212-142431_audout002_audit-backed-reconciler.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the kind, argument, and reply pins and the kind test name | Pending | — | — | |
| 2 | Add the request and reply cases for `resolve` | Pending | — | — | |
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
- **Requirement ID**: `REQ-002` (the pinned kind, argument, and reply sets)
- **Source issue**: issues/20261211-102350_audout003_operator-resolution-audit-event.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-180559_audout003_operator-resolution-audit-event.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-010816
- **Related target files**: `tests/audit_store/test_maintenance_protocol.py`
