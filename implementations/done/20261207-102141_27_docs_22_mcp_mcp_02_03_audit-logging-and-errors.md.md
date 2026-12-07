## Goal
Reword the Unavailable state row so it no longer says the Writer is approved and not implemented (REQ-008, fallout). Documentation-only.

## Scope
**Release unit**: N/A: not part of a release unit
One table row of one document (the Unavailable state row of the Audit Log Format table).

## Assumptions
- The Plan's phases apply in order, so the documents are edited after the code and scripts they describe exist.
- Current behavior to state: the Audit Writer is a separate process (`scripts/audit_store/writer_main.py`) that is the only writer of audit.sqlite, serves a Unix domain socket at a fixed path, authenticates callers by kernel peer credentials against an allow-list, queues appends in a bounded queue and answers a typed queue-full reply when it overflows, acknowledges an event only after its commit, and refuses to start on a missing, drifted or corrupt store without migrating or recreating it; its own settings are in `config/audit_writer.toml`; it starts before the Event Bus and the Agent and stops after them; the audit query interface is still not implemented (NC-004).
- The identifier of the closed Known Issue is written as plain text in this document so a stale-reference check does not read it as a live path.
- Other plans and procedures also edited this document (the intent-before-dispatch Plan with id `auditsql004` and the follow-up procedures of the Plan with id `adrfu003`); all are Completed or edit other paragraphs. Re-read the file before editing and change only this row.

## Design decisions
- Keep the caller-visible failure state text; replace only the clause about the Writer process.

## Alternatives considered
N/A: the Plan prescribes documenting the running Writer in current-behavior wording.

## Implementation
### Target file
`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
### Procedure
1. In the Unavailable state row, replace the clause that the Writer process itself is approved and not implemented with the current fact: the Writer is a separate process, and an unreachable Writer refuses an audit-required append before the operation runs.

### Method
One table cell edit.

### Details
- The other table rows and the consumer paragraph below are unchanged.

## Compatibility considerations
N/A: prose only; links and front matter are preserved.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`.
- `rg -n "SHARED-009" docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` returns no match.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`; `git diff` shows only the one row changed.

## Completion criteria
- The row states the running Writer and the refusal behavior without the closed identifier, and nothing else changed (REQ-008).

## Out of Scope
- Any other paragraph, including the consumer inventory and the failure policy text.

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
- **Related target files**: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
