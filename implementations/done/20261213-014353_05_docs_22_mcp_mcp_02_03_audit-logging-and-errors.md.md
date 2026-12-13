## Goal
- Make the three restated field-table passages reference the event contract owner instead of restating its meanings,
  while keeping every consumer-specific row, value, and column (REQ-005, REQ-006; AC-5, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `write_outcome` row (line 53), the `details_json` row (line 54), and the stamping clause of the
  `service` row (line 55) in the field table of `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`.
- Out of Scope on the same file: the `outcome` and `error_code` rows, the `target_id` and `requested_target` rows, the
  correlation, privacy, and recovery constraints, the derivation rule stated below the table, the Tool-level results
  table, and the Unavailable state row.

## Assumptions
- The classification was made by comparing the field table with the event contract table of
  `docs/41_db/db_10_audit_store.md` (lines 56-100): `details_json` accepts only the per-`event_type` allow-listed keys,
  `write_outcome` is the closed enum whose spelling stays in `scripts/shared/write_outcome.py`, and `service` is the
  contract field stamped at append. These three passages restate those meanings.
- Every other row states a source or value this chapter's servers decide (the request headers, the target
  identifiers, the per-server emit conditions), so it stays.
- The consumer-specific part of the `write_outcome` row is when the value is recorded, and the consumer-specific part
  of the `service` row is that the value is the server key the process built its client with; both stay.
- The file is 31285 B and shrinks; the reference replaces the restated text rather than adding to it.
- Cross-plan overlap (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `plans/20261212-142431_audout002_audit-backed-reconciler.md`):
  compatible, different passages. That Plan adds a sentence about `not_reconcilable` and the reconciler; the write-outcome
  row and the `db_09` pointer from the audit outage evidence Plan are already in master. Re-read the file before editing
  and keep the edit to these three rows.

## Design decisions
- Reference the owner in the Source cell rather than deleting the row, so the table keeps its columns and the
  per-server facts other documents cite.
- Keep the link form the document already uses for the contract owner: a relative link to
  `../41_db/db_10_audit_store.md`.

## Alternatives considered
- Restructuring the table into contract fields and consumer fields: rejected, other documents cite this table's columns.

## Implementation
### Target file
`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`

### Procedure
- `write_outcome` row (line 53): replace the restated enum description with the contract owner reference, keeping the
  clause that the value is recorded when the call classified a write outcome and that a write outcome is never carried
  as `outcome`.
- `details_json` row (line 54): replace the allow-list restatement with the reference to the contract owner for the
  per-`event_type` keys, keeping that the field is optional, the columns, and the `{}` empty value.
- `service` row (line 55): replace "stamped at append" with the reference to the contract owner for the stamping,
  keeping that the value is the server key the process built its client with and the per-server examples.
- Do not change any other row, any column, or the derivation rule and the correlation, privacy, and recovery
  constraints.
- Re-read the file immediately before editing, since other Plans edit other passages of it.

### Method
- Each changed cell keeps one reference and one consumer-specific clause; no cell gains a restatement.

### Details
- The `related:` front matter already lists `db_10_audit_store.md`, so no front matter change is needed.

## Compatibility considerations
- `check_docs_consistency.py --domain mcp` and `check_docs_content_policy.py --strict` pass at HEAD, so any new finding
  is caused by this edit.
- `tools/generate_reference_table.py --check` must report no drift; the tool inventory is not affected.
- No document cites a line of these rows by number.

## Security considerations
- N/A: documentation-only change.

## Rollback considerations
- Revert the commit; the three rows return to restating the contract, which the content policy does not flag but AC-5
  fails.

## Validation plan
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`,
  `uv run python tools/check_docs_consistency.py --domain mcp`
- `rg -n -i "json-lines|github-mcp\.log|audit log path" docs/22_mcp` reports only the intentionally kept hits
- `uv run python tools/generate_reference_table.py --check`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The three passages reference the contract owner, every other row and every column of the field table is unchanged,
  and the documentation gates pass.

## Out of Scope
- The write-outcome table row and the `db_09` pointer, and the reconciler sentence, which other Plans own.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-read the file and edit the three restated passages | Completed | — | 20261213-133520 | Files: docs/22_mcp/mcp_02_03_audit-logging-and-errors.md; structure and stale checks clean; freshness: all cited files unchanged since the plan revision (revision ff365013181b). Re-read the file immediately before editing per Step 3; three rows edited to reference the event contract owner (../41_db/db_10_audit_store.md#event-contract), consumer-specific clauses kept: write_outcome keeps when the value is recorded and never carried as outcome, details_json keeps optional + {} and the per-event_type allow-list scope, service keeps the server key the process built its client with and the per-server examples. No other row, column, derivation rule, or constraint changed |
| 2 | Run the documentation checkers and the AC-6 search | Completed | — | 20261213-133520 | checkers pass (check_docs_content_policy --strict, check_docs_quality, check_docs_consistency --domain mcp, generate_reference_table --check no drift); the AC-6 search reports only the intentionally kept application-log line in mcp_04_01, and the other documents' stale-wording hits were cleared by procedures 01-04. Steps 3-6 N/A: this procedure is the documentation row itself |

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
- **Requirement ID**: `REQ-005` (the field-table references to the contract owner), `REQ-006` (no stale destination statement remains)
- **Source issue**: issues/20261211-103016_mcpdocs001_stale-mcp-audit-statements.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-183213_mcpdocs001_stale-mcp-audit-statements.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-014353
- **Related target files**: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
