## Goal
Register `termination_result` in the details-key table and state the unconfirmed-versus-ordinary-timeout distinction, so the record surface the reader sees matches the registered key (REQ-004, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Lightweight fill: a documentation-only row.
- The key registration itself is the code row of this Plan (`scripts/audit_store/events.py`, another row); this document records the registration, it does not restate the allow list contents.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — this row edits only the details-key table and the timeout distinction passage; the tests-docs-sync plan re-checks this document after this Plan, and the audit-exactly-once plan owns the emission semantics.
- The condition codes and the write-outcome table this document already owns were fixed by the completed policy-config-contract plan, so this row does not restate them.

## Design decisions
- Current-specification-only English: the document states the key as a registered entry, because the code row registers it in the same pass.
- The distinction is stated as a record-level difference (the termination result plus the mapped outcome), not as a message-text difference, consistent with the rule that message text is not a contract.

## Alternatives considered
N/A: documentation-only row.

## Implementation
### Target file
`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
### Procedure
Add the `termination_result` key to the details-key table row at `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:29` (the row is `:30` at HEAD) and to the `mcp_tool_exec` key rows at `:56-60` (`:57-60` at HEAD), and state in the outcome passage that an unconfirmed termination reads differently from an ordinary timeout: an ordinary timeout is a confirmed stop the reconciliation could not attribute, while an unconfirmed termination is a stop the bounded final wait could not confirm. Landed: the Detail keys row updated at `:30`, the new key row at `:61`, and the distinction stated in the outcome passage at `:127` as the confirmed-step form (the ordinary case carries the confirming step plus the attributed outcome; the unconfirmed case maps to `termination_unconfirmed` with `unconfirmed`), carried by record fields, not message text. The write-outcome vocabulary table itself was left untouched per Out of scope. (Completed)
### Method
Keep the table's existing column meaning: the key row names the owning module and the value shape, so the new row points at the same `scripts/audit_store/events.py` source the table already cites.
### Details
Current text: the details-key row at `:29` cites `DETAILS_ALLOW_LIST`, and the key rows at `:56-60` list `requested_target`, `canonical_target`, `pre_condition`, and `post_condition` as git-mcp entries; the outcome passage states `outcome_unknown` for a fired deadline without distinguishing an unconfirmed stop.

## Compatibility considerations
Readers reach this page through the MCP domain guide in `docs/00_index.md`; no other page cites the details-key table, so the table row is the only surface to change.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Checker | `uv run python tools/run_validation_gates.py` | Markdown, link, and generated-reference checks pass; the details-key table lists the registered key |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Repo scan | `uv run pytest tests/ -m repo_scan` | `tools/check_docs_quality.py` reports no finding for the changed lines |

## Completion criteria
The details-key table names `termination_result` for `mcp_tool_exec`, and the document states the unconfirmed-versus-timeout distinction as current behaviour.

## Out of Scope
The write-outcome vocabulary table and the condition-code registry (the completed policy-config-contract plan), and the code registration in `scripts/audit_store/events.py` (another row of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212-011554 | 20261212-011554 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`), including the `repo_scan` docs checker | Completed | 20261212-011554 | 20261212-011554 | Documentation-only row: the test step does not apply. |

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
- **Requirement ID**: `REQ-004` (the recorded termination result and the distinguishable record), AC-4
- **Source issue**: `issues/done/20261207-121307_gitreview003_git-push-timeout-reconcile.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-080921_gitreview003_git-push-timeout-reconcile.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-095110
- **Related target files**: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
