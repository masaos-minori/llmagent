## Goal
Reword the sentence that says the Writer is approved and not implemented while keeping the statement that no query interface exists (REQ-008, fallout). Documentation-only.

## Scope
**Release unit**: N/A: not part of a release unit
One bullet of one document.

## Assumptions
- The Plan's phases apply in order, so the documents are edited after the code and scripts they describe exist.
- Current behavior to state: the Audit Writer is a separate process (`scripts/audit_store/writer_main.py`) that is the only writer of audit.sqlite, serves a Unix domain socket at a fixed path, authenticates callers by kernel peer credentials against an allow-list, queues appends in a bounded queue and answers a typed queue-full reply when it overflows, acknowledges an event only after its commit, and refuses to start on a missing, drifted or corrupt store without migrating or recreating it; its own settings are in `config/audit_writer.toml`; it starts before the Event Bus and the Agent and stops after them; the audit query interface is still not implemented (NC-004).
- The identifier of the closed Known Issue is written as plain text in this document so a stale-reference check does not read it as a live path.
- The bullet also says the open question is owned by a plan that is now split into three issues for retention, capacity and backup and query; name the query interface as tracked by NC-004 and do not name an issue that may change.

## Design decisions
- State that the canonical audit query interface is not defined (NC-004) and that this document gives no command and no SQL for reading records, without the not-implemented Writer clause.

## Alternatives considered
N/A: the Plan prescribes documenting the running Writer in current-behavior wording.

## Implementation
### Target file
`docs/22_mcp/mcp_06_05_reading-audit-logs.md`
### Procedure
1. Reword the bullet that begins with the canonical audit query interface is not defined: drop the Writer not-implemented clause and the plan name, keep the NC-004 reference and the no command, no SQL statement.

### Method
One bullet edit.

### Details
- The bullet above it (the Writer as write owner) stays.

## Compatibility considerations
N/A: prose only; links and front matter are preserved.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_06_05_reading-audit-logs.md`.
- `rg -n -e "SHARED-009" -e "auditsql005" docs/22_mcp/mcp_06_05_reading-audit-logs.md` returns no match.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The bullet keeps the no query interface statement with NC-004 and names no closed identifier or superseded plan (REQ-008).

## Out of Scope
- The legacy audit log reading instructions later in the document (the legacy cutover work).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261207-110826 | 20261207-110826 | validated: ruff, mypy, bandit, lint-imports, targeted tests, full suite (1 inherited failure outside this plan), diff-cover 98% |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261207-110826 | 20261207-110826 |  |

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
- **Requirement ID**: REQ-008 (fallout: remove the dangling reference to the closed Known Issue)
- **Source issue**: `issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-095623_auditwriter001_audit-writer-process-ipc.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-102141
- **Related target files**: `docs/22_mcp/mcp_06_05_reading-audit-logs.md`
