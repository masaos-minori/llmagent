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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Must land with rows 29, 32 |
| 3 | Run the documentation checkers (`rules/tool-gates.md`) | Pending | — | — | `check_docs_consistency.py --domain governance` |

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
