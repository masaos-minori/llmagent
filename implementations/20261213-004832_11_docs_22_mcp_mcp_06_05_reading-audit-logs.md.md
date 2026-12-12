## Goal
- Bring the operator-facing audit query statements in line with the implemented reply shape and filter whitelist
  (REQ-006; AC-7).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `docs/22_mcp/mcp_06_05_reading-audit-logs.md` lines 22-47: the identifying-field table note and the
  operator `query` bullets.

## Assumptions
- The whitelist, the statement templates, and the reply field contract are owned by
  `docs/41_db/db_10_audit_store.md`; this document states the operator surface only, so the change is one clause in
  the reply bullet plus the filter note, not a restated field table.
- Cross-plan overlap (`docs/22_mcp/mcp_06_05_reading-audit-logs.md`, `plans/20261212-180559_audout003_operator-resolution-audit-event.md`):
  that Plan adds the `resolve` command to the operator commands at lines 43-49. Compatible; different bullets.

## Design decisions
- Keep the "identifying fields" table as the identification view and state the two outcome fields as reply fields
  the rule reads, so the table does not become a projection list.

## Alternatives considered
- N/A: documentation-only row.

## Implementation
### Target file
`docs/22_mcp/mcp_06_05_reading-audit-logs.md`

### Procedure
- In the `query` reply bullet, add that the reply also carries `outcome` and `write_outcome`, which is what lets
  an operator tell an intent record from a completion record without `details_json`.
- In the same bullet group, state that `idempotency_key_hash` is a filter column the operator can name, and that
  it is not a returned field.
- Keep the frame-limit sentence, since the reply shape is what keeps the largest bounded reply inside the limit.

### Method
- One claim per sentence; do not restate the field contract ownership sentence.

### Details
- Do not state the reconcile outcome mapping here; the rule lives in `docs/41_db/db_10_audit_store.md`.

## Compatibility considerations
- `docs/41_db/db_10_audit_store.md` must state the same reply fields (row 10); run the consistency checker for the
  `mcp` domain.

## Security considerations
- N/A: documentation-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`
- `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_06_05_reading-audit-logs.md`
- `uv run python tools/check_docs_content_policy.py`
- `uv run python tools/check_docs_consistency.py --domain mcp`

## Completion criteria
- The reply bullet names the two outcome fields, the filter sentence names `idempotency_key_hash`, and the
  documentation gates pass.

## Out of Scope
- The `resolve` operator command text (owned by `plans/20261212-180559_audout003_operator-resolution-audit-event.md`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the reply and filter sentences | Pending | — | — | |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Pending | — | — | |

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
- **Requirement ID**: `REQ-006` (documentation of the implemented behavior)
- **Source issue**: issues/20261211-102349_audout002_audit-backed-reconciler.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-142431_audout002_audit-backed-reconciler.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-004832
- **Related target files**: `docs/22_mcp/mcp_06_05_reading-audit-logs.md`
