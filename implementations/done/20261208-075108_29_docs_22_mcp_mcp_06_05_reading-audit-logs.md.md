## Goal
- Rewrite the reading document as the canonical audit query runbook, in the form the health document delegates to, so the operator path for reading records is stated rather than declared absent (REQ-010; AC-8).

## Scope
**Release unit**: N/A: not part of a release unit

- `docs/22_mcp/mcp_06_05_reading-audit-logs.md`: the Source section statement at `docs/22_mcp/mcp_06_05_reading-audit-logs.md:22` and the runbook content. The field table at `docs/22_mcp/mcp_06_05_reading-audit-logs.md:26-38` and the hashing statement after it are not changed.

## Assumptions
- Current-behavior wording, no implementation narrative (`docs/00_governance/governance_01_documentation-policy.md` rule 4).
- The statement at line 22 is falsified by this Plan, so the runbook must state the query, export and backup commands as the operator path; the `NC-004` reference is removed in the same change as row 32 closes the entry.
- The projection fields the runbook names must be the confirmed set recorded in row 3's Assumptions; the runbook cannot list a field set that differs from the projection the query module implements.
- Cross-plan overlap: this document is also a docs target of the executed retention Plan (id `auditops001`); re-read before writing.

## Design decisions
- The runbook states the operator surface (the CLI commands and what each reply carries) and does not restate the SQL or the whitelist rules, which `docs/41_db/db_10_audit_store.md` (row 26) owns, so the delegation from `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md:229-231` stays one-directional.

## Alternatives considered
- N/A: the delegation already names this document as the owner, so the placement is fixed.

## Implementation
### Target file
`docs/22_mcp/mcp_06_05_reading-audit-logs.md`

### Procedure
- Replace the "not defined" sentence at line 22 with the query interface as it exists: the bounded period, the filter columns, the row cap, and where the reply stops.
- Add the operator commands with the required arguments, the export formats and the file permissions, and the backup and restore commands.

### Method
- N/A: documentation change.

### Details
- Only what a reader cannot infer from the requirement text: that `details_json` is not in the query reply but is in the export output, and that the period bound and the row cap are configuration.

## Compatibility considerations
- `docs checkers for the mcp domain` (`rules/tool-gates.md`); `tools/generate_reference_table.py --check` cross-checks the named fields against `scripts/`.

## Security considerations
- N/A: documentation only; the hashing statement it keeps is the one that already refuses an absolute path or a URL.

## Rollback considerations
- N/A: revert the commit; row 32 must be reverted with it, otherwise the document cites a closed entry.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | Static | `uv run python tools/check_docs_consistency.py --domain mcp` | Pass |
| Docs gates | Static | `uv run python tools/run_validation_gates.py` | Pass |

## Completion criteria
- The document states the query interface as present, names the operator commands and the reply fields, keeps the delegation from the health document valid, and no longer points at an open question.

## Out of Scope
- The `NC-004` entry itself (row 32), the audit store's own section (row 26).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-063500 | 20261208-064500 | The Source section now states the bounded read path as the canonical interface, and the new Operator commands section states the command surface: `query` with the required period arguments, the filter column and the row cap, `export` with the closed format set and the owner-only file permissions, `backup` with the generation identifier and the retained count, `restore` as the offline command, and the exit codes. The field table and the hashing statement are unchanged. |
| 3 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261208-064500 | 20261208-065000 | check_docs_quality, check_docs_structure, check_docs_content_policy, check_docs_consistency --domain mcp all pass. Full suite deferred to the end of the batch. |

### Findings

- Assumption confirmed: the reply projection is the 17 fields recorded in row 3 (`QUERY_ROW_FIELDS`), which excludes `details_json` and the hash-chain fields. The field table this document keeps lists `idempotency_key_hash` and `record_hash`, and those two are not in the reply, so the runbook states the reply set as the listed fields except those two rather than restating a field list that could drift.
- The delegation from `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` stays one-directional: this document names the command surface and the reply contents, and states no SQL and no whitelist rule, which `docs/41_db/db_10_audit_store.md` owns.
- The export manifest reports the file as its hashed path, which is what keeps the "no record carries an absolute path" rule the hashing statement in this document states.
- Two documents outside this plan's target rows still state the query interface as absent and cite `NC-004` as open: `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` (step 1) and the inline marker in `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, which is the entry's Source File. The inventory checker reports an inline marker with no matching entry once the entry is removed, so those two, and the `NC-004` citation in `docs/41_db/db_08_active_databases.md`, are updated in the same change as row 32 closes the entry.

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
- **Requirement ID**: `REQ-010` (the runbook states the query interface as the canonical reading path)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `docs/22_mcp/mcp_06_05_reading-audit-logs.md`
