## Goal
- State the audit query interface as present in the process-boundary document and remove the `NC-004` dependency from the query-interface statements (REQ-010; AC-8).

## Scope
**Release unit**: N/A: not part of a release unit

- `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`: the query-interface statement at `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md:76-78`, Known Deviations at `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md:298`, and the checklist line at `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md:354`.

## Assumptions
- Current-behavior wording, no implementation narrative (`docs/00_governance/governance_01_documentation-policy.md` rule 4).
- The boundary itself does not change: the query, export, backup and restore paths run on the maintenance socket inside the same Writer process, so the document's invariants and the process boundary stay as written; only the statements that say the interface has no code path are rewritten.
- Closing `NC-004` is row 32's change; this document must not cite it as open in the same commit.
- Cross-plan overlap: this ADR is the boundary record the executed retention Plan (id `auditops001`) already amended; re-read before writing.

## Design decisions
- The query interface is stated as the read path on the maintenance connection, which is the same process boundary the document already describes, so no new decision item is needed — the change is the removal of a false absence statement.

## Alternatives considered
- N/A: a false statement cannot be kept as a decision; the alternative is only the wording.

## Implementation
### Target file
`docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`

### Procedure
- Rewrite lines 76-78 to state the query interface as the read path the maintenance connection serves, and drop the `NC-004` reference from that sentence.
- Update Known Deviations at line 298 and the checklist line at 354 so neither points at an open question.

### Method
- N/A: documentation change.

### Details
- Only what a reader cannot infer from the requirement text: that the client still has no SQL access, which is the invariant the document already states.

## Compatibility considerations
- `docs checkers for the governance domain` (`rules/tool-gates.md`); `docs/22_mcp/mcp_06_05_reading-audit-logs.md` (row 29) cites this ADR, so the reference must still resolve.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit; row 32 must be reverted with it.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Static | `uv run python tools/check_docs_consistency.py --domain governance` | Pass |
| Docs gates | Static | `uv run python tools/run_validation_gates.py` | Pass |

## Completion criteria
- No statement in the document says the query interface has no code path, no statement depends on an open `NC-004`, and the invariants that name the process boundary are unchanged.

## Out of Scope
- The `NC-004` entry itself (row 32), the field-level runbook (row 29).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-073000 | 20261208-074000 | Assumptions: the `NC-004` sentence is gone and the second bullet states the read path as current behavior, with the client's lack of SQL access kept. Known Deviations now reads none open for the Writer process and its IPC contract, including the read path it serves. The checklist line reads no open discrepancy for the Writer. |
| 3 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261208-074000 | 20261208-074500 | check_docs_quality, check_docs_structure, check_docs_content_policy, check_needs_confirmation_inventory, check_known_deviation_sync, check_adr_structure and `run_validation_gates.py` pass; check_docs_consistency for `mcp`, `agent` and `db` pass. Full suite deferred to the end of the batch. |

### Findings

- Assumption confirmed by re-reading: the boundary is unchanged. Query, export and backup are served on the maintenance connection inside the same Writer process; `restore` is the offline command that runs with the Writer stopped, so the rewrite records it as outside the socket kind set rather than as a client connection. Decision item 2 (no SQL access, no direct connection) is untouched, and the added sentence repeats exactly that.
- Cross-plan overlap checked: this ADR holds one retention statement, the Out of Scope line at `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md:132`, which excludes audit query interfaces and retention thresholds from the decision. The executed retention plan (auditops001) left that exclusion as an exclusion, so no decision text needed re-reading; the changed lines are the Assumptions bullets, Known Deviations and the checklist line.
- Validation plan correction: `check_docs_consistency.py` has no `governance` domain, so the ADR checkers and the docs gates are the applicable checks for this file. The reference from `docs/22_mcp/mcp_06_05_reading-audit-logs.md` (row 29) still resolves.
- Closing `NC-004` (row 32) makes six citations elsewhere state an open question that no longer exists, and the inventory checker reports the inline marker in the entry's Source File once the entry is removed. With the owner's confirmation on 2026-12-08, all of them land in the same commit as rows 31 and 32: `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` (the marker, rewritten as the delegation to the runbook), `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` step 1, `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`, `docs/23_agent/agent_10_03_operations-and-observability-workflow-observability.md` step 1, the `NC-011` Evidence in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, and the Permissions line of `docs/41_db/db_08_active_databases.md`. `NC-011` stays open: its question is the evidence rule for a Writer outage, not the interface, and only its Evidence needed rewriting. `docs/41_db/db_10_audit_store.md`'s `NC-004` sentence was rewritten to name itself as the canonical source, since a reference to a removed entry reads as an open item. No `NC-004` reference remains in `docs/`.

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
- **Requirement ID**: `REQ-010` (the boundary document states the query interface as present)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`
