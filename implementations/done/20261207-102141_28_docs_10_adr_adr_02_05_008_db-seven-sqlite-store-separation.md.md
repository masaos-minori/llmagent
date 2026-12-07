## Goal
Remove the Known Issue line for the missing Writer and reword the system-of-record sentence that says the Writer is not yet implemented (REQ-008, fallout). Documentation-only; decisions unchanged.

## Scope
**Release unit**: N/A: not part of a release unit
Two sentences in the Data Ownership or System of Record text and the Known Issue list of one ADR; the approval amendment line that merely cites the item is checked.

## Assumptions
- The Plan's phases apply in order, so the documents are edited after the code and scripts they describe exist.
- Current behavior to state: the Audit Writer is a separate process (`scripts/audit_store/writer_main.py`) that is the only writer of audit.sqlite, serves a Unix domain socket at a fixed path, authenticates callers by kernel peer credentials against an allow-list, queues appends in a bounded queue and answers a typed queue-full reply when it overflows, acknowledges an event only after its commit, and refuses to start on a missing, drifted or corrupt store without migrating or recreating it; its own settings are in `config/audit_writer.toml`; it starts before the Event Bus and the Agent and stops after them; the audit query interface is still not implemented (NC-004).
- The identifier of the closed Known Issue is written as plain text in this document so a stale-reference check does not read it as a live path.
- Decisions, invariants and the approval record of ADR-008 do not change; only statements about implementation status do.

## Design decisions
- Delete the Known Issue line instead of rewording it; reword the system-of-record sentence to say the store is opened by the Audit Writer process.

## Alternatives considered
N/A: the Plan prescribes documenting the running Writer in current-behavior wording.

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
### Procedure
1. In the System of Record bullet, replace the clause that the Audit Writer process is not yet implemented with a statement that the Audit Writer process opens the store.
2. Delete the Known Issue line for the closed item from the Known Issues list.
3. Check the approval amendment line that mentions the item: keep the approval wording, and reword only a clause that states the Writer is unimplemented.

### Method
Targeted sentence edits and one line deletion.

### Details
- A search for the closed identifier in the ADR must return no match about the Writer afterwards.

## Compatibility considerations
N/A: prose only; links and front matter are preserved.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py`, `uv run python tools/check_docs_structure.py docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_reference.py`.
- `rg -n "SHARED-009" docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` returns no match.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The ADR lists no Known Issue for the Writer and states the Writer opens the store; decisions are unchanged and the ADR checkers pass (REQ-008).

## Out of Scope
- Any ADR-008 decision, invariant or matrix row.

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
- **Requirement ID**: REQ-008 (fallout: remove the Known Issue entry for the closed item)
- **Source issue**: `issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-095623_auditwriter001_audit-writer-process-ipc.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-102141
- **Related target files**: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
