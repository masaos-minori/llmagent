## Goal
- Add the `resolve` command to the operator commands list, with its required option and what its run appends (REQ-006;
  AC-7).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the Operator commands section (lines 43-49) of `docs/22_mcp/mcp_06_05_reading-audit-logs.md`.
- Out of Scope: the query projection paragraph, the export paragraph, the Application logs section.

## Assumptions
- The section lists one bullet per command with its arguments, so `resolve` is added as a bullet in the same form
  rather than as a new section.
- The existing closing bullet says each completed read or copy run appends one record; a resolution run appends one
  record too, so that bullet must include it or the new bullet contradicts it.

## Design decisions
- State the failure behavior the same way the other commands do: a request without `--operation-id` is refused before
  the connection, and an unknown operation is refused with no append.

## Alternatives considered
- Documenting the command only in the audit store document: rejected, REQ-006 names both documents, and the operator
  surface is the reading document's scope.

## Implementation
### Target file
`docs/22_mcp/mcp_06_05_reading-audit-logs.md`

### Procedure
- Add a bullet after the `restore` bullet: `resolve` requires `--operation-id`, names no other argument, and appends
  one `maintenance_op` record for the run; the record keeps `operation_id` empty and carries the identifier it links
  to as the `resolved_operation` (new) details key, so it is a link to the operation, not a completion for it. A request
  without the option is refused before connecting, and an operation that the store does not have is refused with no
  record appended.
- Extend the closing bullet so the run it describes includes a resolution, and keep the statement that a refused
  request appends nothing.

### Method
- Keep the sentence style of the surrounding bullets; do not restate the runbook steps, which the audit store document
  owns.

### Details
- Do not record the maintainer decision or its date in the document (`rules/skill-runtime.md` Output language and the
  Plan's documentation rule).

## Compatibility considerations
- `docs/41_db/db_10_audit_store.md` (row 11) states the same behavior in the runbook step; the two documents describe
  one contract, so both must name the same details key.

## Security considerations
- No boundary change: the command stays on the maintenance socket behind its uid allow-list.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_06_05_reading-audit-logs.md`
- `uv run python tools/check_docs_quality.py`

## Completion criteria
- The operator commands list contains `resolve` with `--operation-id`, the closing bullet covers a resolution run, and
  the details key name matches `scripts/audit_store/events.py`.

## Out of Scope
- The query projection and filter columns owned by the audit-backed reconciler Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `resolve` bullet and extend the closing bullet | Completed | — | 20261213-111008 | Files: docs/22_mcp/mcp_06_05_reading-audit-logs.md; stale check clean; resolve bullet added after restore in Operator commands, closing bullet extended to cover a resolution run |
| 2 | Run the documentation gates (`rules/tool-gates.md`) | Completed | — | 20261213-111008 | check_docs_structure and check_docs_quality pass; domain mcp consistency check pass; link key matches scripts/audit_store/events.py |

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
- **Requirement ID**: `REQ-006` (the operator command is documented)
- **Source issue**: issues/20261211-102350_audout003_operator-resolution-audit-event.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-180559_audout003_operator-resolution-audit-event.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-010816
- **Related target files**: `docs/22_mcp/mcp_06_05_reading-audit-logs.md`
