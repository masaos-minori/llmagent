## Goal
Change the audit.sqlite inventory entry from an unavailable database to an active one and name its configuration file (REQ-008). Documentation-only.

## Scope
**Release unit**: N/A: not part of a release unit
The audit.sqlite section of one document: Status, Config source and Lifecycle lines.

## Assumptions
- The Plan's phases apply in order, so the documents are edited after the code and scripts they describe exist.
- Current behavior to state: the Audit Writer is a separate process (`scripts/audit_store/writer_main.py`) that is the only writer of audit.sqlite, serves a Unix domain socket at a fixed path, authenticates callers by kernel peer credentials against an allow-list, queues appends in a bounded queue and answers a typed queue-full reply when it overflows, acknowledges an event only after its commit, and refuses to start on a missing, drifted or corrupt store without migrating or recreating it; its own settings are in `config/audit_writer.toml`; it starts before the Event Bus and the Agent and stops after them; the audit query interface is still not implemented (NC-004).
- The identifier of the closed Known Issue is written as plain text in this document so a stale-reference check does not read it as a live path.
- The Permissions line already says file-permission separation is a convention plus the enforced no-SQL API; it stays.

## Design decisions
- Status becomes active database with the Writer as the process that opens it; the Config source line names `config/audit_writer.toml` as the Writer's own file and keeps that audit.sqlite has no `DbConfig` path key.

## Alternatives considered
N/A: the Plan prescribes documenting the running Writer in current-behavior wording.

## Implementation
### Target file
`docs/41_db/db_08_active_databases.md`
### Procedure
1. Replace the Status line (unavailable database, no implementation exists) with an active-database statement that the Audit Writer opens the store.
2. Extend the Config source line to name `config/audit_writer.toml` (link to the Writer description in `docs/41_db/db_10_audit_store.md`), keeping the no `DbConfig` path key statement.
3. Check the Lifecycle line against the Writer behavior (created by the Writer on first open, no automatic empty recreation) and keep it if accurate.

### Method
Edit the three lines; other stores' sections are untouched.

### Details
- The statement that the platform database scope covers only the four path-key stores stays true.

## Compatibility considerations
N/A: prose only; links and front matter are preserved.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain db`, `uv run python tools/check_docs_structure.py docs/41_db/db_08_active_databases.md`.
- `rg -n -i -e "unavailable database" -e "SHARED-009" docs/41_db/db_08_active_databases.md` returns no match for the audit store.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The audit.sqlite entry is an active database with its configuration source named (REQ-008).
- Only that section changed and the docs checkers pass (REQ-008).

## Out of Scope
- Any other store's entry, and the recovery matrix.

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
- **Requirement ID**: REQ-008 (inventory status and configuration source of the audit store)
- **Source issue**: `issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-095623_auditwriter001_audit-writer-process-ipc.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-102141
- **Related target files**: `docs/41_db/db_08_active_databases.md`
