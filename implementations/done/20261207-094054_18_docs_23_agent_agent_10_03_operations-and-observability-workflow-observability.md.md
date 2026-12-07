## Goal
Reword the workflow observability statements that name JSON-lines audit events and an audit.log troubleshooting step to the contract-record model (REQ-001). Documentation-only.

## Scope
**Release unit**: N/A: not part of a release unit
Three places in one document: the audit events layer description, the troubleshooting step and the closing note on the audit log.

## Assumptions
- The contract-record model: every audit record is a contract event appended through the single client entry point to one store, owned by the Audit Writer (ADR-018); the Writer process is not implemented yet (SHARED-009) and the audit query interface is tracked by NC-004.
- No tool reads the store yet, so the troubleshooting step names the events to look for and the interface that will read them, and MUST NOT give a file command.
- Names of retired files are written without backticks in this document so the stale-reference checker does not read them as live path references.

## Design decisions
- Keep the three-layer description and the use cases; change only how audit events are described.

## Alternatives considered
N/A: the Plan prescribes rewording to the contract-record model.

## Implementation
### Target file
`docs/23_agent/agent_10_03_operations-and-observability-workflow-observability.md`
### Procedure
1. The Audit Events layer item: replace Outputs turn_start/turn_end and workflow-specific events in JSON-lines format with appended as contract audit records through the client, naming the same events.
2. The troubleshooting step that checks the audit log file for the workflow_start and stage_completed events: reword to look for those audit records, with the note that the reading interface is tracked by NC-004 and not available yet.
3. The closing note that workflow information is recorded in audit events and in workflow state: replace the audit log is not the source of task status with the audit store is not the source of task status.

### Method
Three sentence edits; the layer count and the use cases stay.

### Details
- The three layers are observability layers of this document, not the retired three-layer audit writer model; do not change that count.
- Finding (adversarial verification, not changed): the bullet above the closing note says the workflow events "should be distinguished from them when analyzing logs". It names no audit file, so it stays inside the log layer of this document; the wording is retired-model flavored and is left to the log-layer scope, which this row does not cover.
- Correction: `check_docs_consistency.py` requires `--domain`; it was run with `--domain agent`.

## Compatibility considerations
N/A: prose only; no front matter, link target or contract changes.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py`, `uv run python tools/check_docs_structure.py docs/23_agent/agent_10_03_operations-and-observability-workflow-observability.md`.
- `rg -n -i -e "json-lines" -e "audit\.log" docs/23_agent/agent_10_03_operations-and-observability-workflow-observability.md` returns no match for audit events.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The document describes audit events as contract records and names no audit log file (REQ-001).
- Only the three places changed and the docs checkers pass (REQ-001).

## Out of Scope
- The log and metrics layers of the same document and the workflow state description.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261207-105300 | Stale check clean; freshness: source issue archived in issues/done/ (archival move only, unrecorded=0). Verified before editing: turn_start, turn_end, workflow_start and stage_completed are contract event types in scripts/audit_store/events.py, and the client has no read path, so the troubleshooting step names the records and NC-004 with no command. All three procedure steps applied; findings recorded in Details. |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | — | 20261207-105300 | check_docs_quality: no findings; check_docs_content_policy: no issues; check_docs_consistency --domain agent: no issues; check_docs_structure: all checks passed. rg for json-lines and audit.log: no match. git diff shows only the three places. Gates pass except generate_reference_table_check pending drift (Plan row 20). |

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
- **Requirement ID**: REQ-001 (reword the workflow audit event statements to the contract-record model)
- **Source issue**: `issues/20261206-103411_auditsql003followup_recorded-follow-up-findings.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-093229_auditsql003followup_recorded-follow-up-findings.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-094054
- **Related target files**: `docs/23_agent/agent_10_03_operations-and-observability-workflow-observability.md`
