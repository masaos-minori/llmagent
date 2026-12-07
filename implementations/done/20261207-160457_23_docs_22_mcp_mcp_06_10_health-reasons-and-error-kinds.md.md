## Goal
- State how the audit capacity state maps into the health vocabulary, and remove the marker that says the Audit Writer process is not implemented (REQ-007; AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`: the READ-tool availability rule paragraph (lines 235-244) and the `Needs confirmation` marker at line 246. The reason-code table and the error-kind definitions are not changed.

## Assumptions
- Verification 2026-12-07: the marker is registered in the inventory as NC-004 in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, which records its line as 231 while the marker is at line 246 of this document. The rewrite keeps a `Needs confirmation` marker for the same open question, so the inventory entry stays valid; only the stale clause about the Writer process changes, and NC-004's evidence already states the Writer is implemented.
- The `Needs confirmation` marker in this document is stale: `scripts/audit_store/writer_main.py` implements the Writer process, and the audit entry in `docs/41_db/db_08_active_databases.md` records it, so the marker is rewritten rather than left in place.
- The audit availability field reports a state name only, so no reason code is attached to it; the document already states that the closed vocabulary has one capacity reason code and it belongs to the path reported by `capability_state_for_level`.
  Verification 2026-12-07: the Plan cites this document's mapping table at line 216. The document has no mapping table; its tables are the field contract, the closed capability state, the reason-code vocabulary, and the display-reason priority order, and line 216 is the prose that names the shared mapping in `scripts/mcp_servers/health_response.py`. The mapping sentence is therefore written into the READ-tool availability rule paragraph, which is the text that already owns the audit availability mapping, rather than into a table.
- Verification 2026-12-07: the marker is kept rather than replaced. NC-004 is open for the query interface, and the inventory entry names this document as its source, so removing the inline marker would leave an open entry without its marker. Only the stale clause is changed: the marker now states the Writer process is implemented and no read interface exists for it, which matches NC-004's own evidence, and the paragraph adds that the health mapping is current behaviour and outside what NC-004 leaves open.


## Design decisions
- Add the three-way mapping for `audit_availability` in the same paragraph, and state why the critical state reports `unavailable` here: new side-effecting operations are refused, which is the state `scripts/agent/services/mcp_tool_discovery.py` `_audit_unavailable_servers()` reads to drop tools.
- Record the distinction from `capability_state_for_level` in one sentence, so a reader does not read the two mappings as a contradiction: the shared mapping describes a store that stays serviceable, while the audit mapping describes a path that refuses new records.

## Alternatives considered
- `N/A: docs-only row with two edits in one file.`

## Implementation
### Target file
`docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
### Procedure
- Extend the READ-tool availability rule with the mapping: `healthy` reports `ok`, `degraded` reports `degraded`, and `critical` reports `unavailable`, and restate that a READ tool is never denied.
- Replace the `Needs confirmation` marker with the implemented fact: consumers append through the client and the Writer process is implemented by `scripts/audit_store/writer_main.py`; the statement about no SQLite query interface stays as it is.
### Method
- Documentation change only.
### Details
- The mapping sentence names `scripts/mcp_servers/health_response.py` `audit_availability_state()` as the producer, which is the file the paragraph already cites.

## Compatibility considerations
- `N/A: no code reads this document; the docs checker compares its claims against source, so the modules named here must exist when this lands.`

## Security considerations
- `N/A: no path, identity or credential is stated.`

## Rollback considerations
- `N/A: revert the commit.`

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain mcp` — no finding, including no unregistered `Needs confirmation` marker.
- `uv run python tools/run_validation_gates.py` for the changed path.

## Completion criteria
- The document states the three-way mapping for `audit_availability`, no stale marker claims the Writer process is unimplemented, and the distinction from the shared capacity mapping is recorded.

## Out of Scope
- The health module itself (row 15), the inventory entry (row 22), and the monitoring document, which is a reference file of this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the mapping and rewrite the stale marker | Completed | 20261208-000924 | 20261208-000924 | Extended the READ-tool availability rule with the three-way mapping for audit_availability (healthy ok, degraded degraded, critical unavailable) and recorded the divergence from capability_state_for_level, the no-reason-code rule, the state-not-an-action rule, the queue code distinction, and the dispatch gate. The NC-004 marker is kept; its stale clause about the unimplemented Writer process is replaced with the implemented fact and the paragraph notes the mapping is outside what NC-004 leaves open. The mapping is stated in prose because the document has no mapping table. |
| 2 | Run the documentation checker named in Validation plan | Completed | 20261208-000924 | 20261208-000924 | uv run python tools/check_docs_consistency.py --domain mcp: No issues found. uv run python tools/check_needs_confirmation_inventory.py: No issues found, the registered marker stays in place. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The mapping stated here depends on the owner decision recorded in the Plan's Blocker Log; until the owner answers, the document records the divergence rather than a single agreed rule | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-007` (the health reasons document owns the audit availability mapping)
- **Source issue**: `issues/20261207-100130_auditops002_audit-capacity-health.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112511_auditops002_audit-capacity-health.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-160457
- **Related target files**: `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
