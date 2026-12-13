## Goal
- State in the MCP audit and error document that `not_reconcilable` also covers a tool that declares no
  reconciliation, and point to the code that applies the Writer-outage rule (REQ-006; AC-7).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the write-outcomes section of `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` from line 127.

## Assumptions
- The document does not mention `not_reconcilable` today, so the sentence is an addition, not a correction.
- Cross-plan overlap (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `plans/20261212-183213_mcpdocs001_stale-mcp-audit-statements.md`):
  that Plan points the field-table passages at lines 53-55 to the contract owner. Different passages, compatible.
- The reconcile vocabulary itself is owned by `docs/41_db/db_10_audit_store.md` "Writer outage evidence"; this
  document points there and does not restate the mapping table.

## Design decisions
- Keep the statement at the level of declared policy and reported code, per the docs content policy; no symbol
  names beyond the canonical pointer.

## Alternatives considered
- N/A: documentation-only row.

## Implementation
### Target file
`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`

### Procedure
- In the write-outcomes section, add that a call whose tool declares `reconciliation_policy` `not_required` reports
  `not_reconcilable` even when a reconciler is registered for it, because there is nothing to resolve.
- Add one sentence that the audit-side result for a lost response is produced by the audit reconciler, pointing to
  [the per-call step](../41_db/db_10_audit_store.md#per-call-resolution-after-a-writer-outage), which the section
  already links for `applied_audit_failed`.

### Method
- Two sentences total; do not restate the outcome-to-result mapping table.

### Details
- Keep the existing "never automatic" column values unchanged.

## Compatibility considerations
- The wording must agree with `docs/41_db/db_10_audit_store.md` line 242, which already says a tool that declares
  no reconciliation reports `not_reconcilable`; this row makes the code behavior explicit, not a new rule.

## Security considerations
- N/A: documentation-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`
- `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
- `uv run python tools/check_docs_content_policy.py`
- `uv run python tools/check_docs_consistency.py --domain mcp`

## Completion criteria
- The section states the declared-policy condition for `not_reconcilable`, points to the reconciler, and the
  documentation gates pass.

## Out of Scope
- The field-table passages owned by `plans/20261212-183213_mcpdocs001_stale-mcp-audit-statements.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two sentences in the write-outcomes section | Completed | 20261213-095759 | 20261213-095759 | Files: docs/22_mcp/mcp_02_03_audit-logging-and-errors.md. Two sentences added in the write-outcomes section after the outcome table: a tool declaring reconciliation_policy not_required reports not_reconcilable even when a reconciler is registered because there is nothing to resolve, and the audit-side result for a lost response is produced by the audit reconciler, pointing to the per-call resolution step already linked for applied_audit_failed. The outcome-to-result mapping table is not restated and the never automatic column values are unchanged. |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261213-095759 | 20261213-095759 | Files: docs/22_mcp/mcp_02_03_audit-logging-and-errors.md. All four documentation checkers Pass: check_docs_quality, check_docs_structure for this file, check_docs_content_policy, check_docs_consistency --domain mcp. Documentation-only row, so the end-of-batch code suite and diff-cover do not apply; the wording agrees with the db_10 statement read by the consistency checker. |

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
- **Related target files**: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
