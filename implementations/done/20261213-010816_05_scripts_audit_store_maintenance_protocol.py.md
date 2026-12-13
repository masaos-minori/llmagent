## Goal
- Add the `resolve` kind to the closed maintenance vocabulary: its required argument `operation_id` and the `resolved`
  reply field, with every other argument still refused (REQ-002; AC-5).

## Scope
**Release unit**: kind-dispatch

- In scope: `KIND_RESOLVE` (new), `MAINTENANCE_KINDS`, `MAINTENANCE_ARGS`, `_REQUIRED_ARGS`, `REPLY_FIELDS` in
  `scripts/audit_store/maintenance_protocol.py`, and the comments above the argument and reply sets.
- Out of scope: the projection field set (`QUERY_ROW_FIELDS`, owned by the audit-backed reconciler Plan), the frame
  limit, the scope grammar, `maintenance_reply` itself.

## Assumptions
- The module is the single rule that knows the kind set, the argument names, and the required arguments, so adding a
  kind here is enough for the Writer and the CLI; neither needs its own kind list (Explicit in the CLI docstring).
- `resolved` is a count, matching the existing count fields (`created`, `released`); one request resolves one
  operation, so the value is 1 for a successful run.
- Cross-plan overlap (`scripts/audit_store/maintenance_protocol.py`, `plans/20261212-142431_audout002_audit-backed-reconciler.md`):
  that Plan grows `QUERY_ROW_FIELDS` in the same module, a different set from the kind, argument, and reply sets.
  Compatible; no ordering requirement, only line drift in the shared test module.

## Design decisions
- A new kind on the maintenance socket rather than a new event type on the runtime socket, so the append stays behind
  the maintenance uid allow-list (Plan D-2).
- `operation_id` is a required argument for `resolve`, not an optional filter: a resolution without the identifier it
  links to has no meaning.

## Alternatives considered
- Reusing `hold_id` as the link argument: rejected, `hold_id` is the release identifier and the reply line prints it
  as the hold being released.

## Implementation
### Target file
`scripts/audit_store/maintenance_protocol.py`

### Procedure
- Add `KIND_RESOLVE = "resolve"` with the other kind constants (lines 20-29) and add it to `MAINTENANCE_KINDS`
  (lines 30-39).
- Add `KIND_RESOLVE: frozenset({"operation_id"})` to `MAINTENANCE_ARGS` (lines 50-69) and the same entry to
  `_REQUIRED_ARGS` (lines 71-79).
- Add `"resolved"` to `REPLY_FIELDS` (lines 86-98) and update the comment above it so the count fields include the
  resolution count.
- Update the comment at lines 42-49 that describes the argument sets so the resolve row names its required argument.

### Method
- `parse_maintenance_request` reads the sets, so no parsing branch is needed: an argument outside `operation_id` is
  refused by the existing rule, and a missing `operation_id` is refused by `_REQUIRED_ARGS`.
- `maintenance_reply` validates the field name against `REPLY_FIELDS`, so the Writer can build the reply with the
  existing function.

### Details
- Keep the sets as literal `frozenset` entries in the same order style as the existing entries, so the pins in row 6
  read as contract checks.
- Module size 8449 B plus a few lines: no size-gate risk.

## Compatibility considerations
- The release unit: a kind without its Writer branch falls through to the backup default, so this row and row 7 land
  together; row 7 is the branch.
- Consumers that iterate `MAINTENANCE_ARGS` (the CLI's argument map, row 9) gain `operation_id` through the same
  change; the CLI test pins are in row 10.
- `tests/audit_store/test_maintenance_protocol.py` pins each set exactly (row 6).

## Security considerations
- No new boundary: the kind stays on the maintenance socket, and `operation_id` remains a typed named field, so a
  value cannot be read as statement text.

## Rollback considerations
- Revert the commit; the vocabulary is not persisted, so no stored record is affected by the rollback itself.

## Validation plan
- `uv run pytest tests/audit_store/test_maintenance_protocol.py -v` with the pins updated by row 6.
- `uv run pytest tests/audit_store/test_writer_server.py -v` (the branch, row 7).
- `uv run ruff format --check scripts/audit_store/maintenance_protocol.py`, `uv run ruff check scripts/audit_store/maintenance_protocol.py`,
  `uv run mypy --no-namespace-packages scripts/`, `PYTHONPATH=scripts uv run lint-imports`

## Completion criteria
- `resolve` is in the kind set, its argument set is exactly `operation_id` and required, `resolved` is in the reply
  field set, and an unknown argument for `resolve` is refused.

## Out of Scope
- The reply printing for `resolve` (row 9 owns the CLI line).
- The query reply field set owned by the audit-backed reconciler Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `KIND_RESOLVE` (new), its argument and required-argument entries, and `resolved` | Completed | — | 20261213-105936 | Files: scripts/audit_store/maintenance_protocol.py; stale check clean |
| 2 | Update the comments above the argument and reply sets | Completed | — | 20261213-113211 | argument-set comment names the resolve argument; reply-fields comment names resolved (REQ-002) |
| 3 | Add or update tests per Validation plan (row 6 owns the pins) | Completed | 20261213-105936 | 20261213-113211 | pins moved by sibling procedure 06 in cycle 06; 5 failed (pre-existing at HEAD, tests/tools/test_legacy_memory_surface_inventory.py, legacy memory fence enumerations, unrelated to this batch), 19630 passed, 10 skipped; diff-cover 100% on the batch diff (threshold 90) |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261213-113354 | 5 failed, all baselined in tools/known_test_failures_baseline.txt (tests/tools/test_legacy_memory_surface_inventory.py, owned by issues/done/20261127-085936_amem008_legacy-memory-removal.md, unrelated to this batch), 19630 passed, 10 skipped; diff-cover 100% on the batch diff (threshold 90) |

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
- **Requirement ID**: `REQ-002` (the `resolve` kind, its required argument, and the reply field)
- **Source issue**: issues/20261211-102350_audout003_operator-resolution-audit-event.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-180559_audout003_operator-resolution-audit-event.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-010816
- **Related target files**: `scripts/audit_store/maintenance_protocol.py`
