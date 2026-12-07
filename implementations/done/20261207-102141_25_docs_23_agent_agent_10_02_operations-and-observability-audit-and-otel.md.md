## Goal
Reword the sentence that says the Writer is approved and not implemented so it matches the running Writer (REQ-008, fallout). Documentation-only.

## Scope
**Release unit**: N/A: not part of a release unit
One sentence of one document (the one near the statement about a process with no Writer).

## Assumptions
- The Plan's phases apply in order, so the documents are edited after the code and scripts they describe exist.
- Current behavior to state: the Audit Writer is a separate process (`scripts/audit_store/writer_main.py`) that is the only writer of audit.sqlite, serves a Unix domain socket at a fixed path, authenticates callers by kernel peer credentials against an allow-list, queues appends in a bounded queue and answers a typed queue-full reply when it overflows, acknowledges an event only after its commit, and refuses to start on a missing, drifted or corrupt store without migrating or recreating it; its own settings are in `config/audit_writer.toml`; it starts before the Event Bus and the Agent and stops after them; the audit query interface is still not implemented (NC-004).
- The identifier of the closed Known Issue is written as plain text in this document so a stale-reference check does not read it as a live path.

## Design decisions
- Keep the statement that a process whose Writer is unreachable refuses audit-required appends; replace the not-implemented clause with the current Writer fact.

## Alternatives considered
N/A: the Plan prescribes documenting the running Writer in current-behavior wording.

## Implementation
### Target file
`docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`
### Procedure
1. Reword the sentence that names the closed Known Issue: the Writer is a separate process the client reaches over the socket; a process with no reachable Writer refuses audit-required appends with the typed error.

### Method
One sentence edit.

### Details
- The surrounding bullets (owners, failure policy) are unchanged.

## Compatibility considerations
N/A: prose only; links and front matter are preserved.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py`, `uv run python tools/check_docs_structure.py docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`.
- `rg -n "SHARED-009" docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` returns no match.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The sentence states the running Writer and the refusal behavior without the closed identifier (REQ-008).

## Out of Scope
- Any other statement in the document.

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
- **Related target files**: `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`
