## Goal
Update the ADR's statements that the Writer is not implemented, its Verification section and its Known Deviations (REQ-008). Documentation-only; the decisions themselves do not change.

## Scope
**Release unit**: N/A: not part of a release unit
The summary and assumptions sentences that say the Writer is not in code, the Verification section, the Known Deviations item and the compliance checklist line, in one document.

## Assumptions
- The Plan's phases apply in order, so the documents are edited after the code and scripts they describe exist.
- Current behavior to state: the Audit Writer is a separate process (`scripts/audit_store/writer_main.py`) that is the only writer of audit.sqlite, serves a Unix domain socket at a fixed path, authenticates callers by kernel peer credentials against an allow-list, queues appends in a bounded queue and answers a typed queue-full reply when it overflows, acknowledges an event only after its commit, and refuses to start on a missing, drifted or corrupt store without migrating or recreating it; its own settings are in `config/audit_writer.toml`; it starts before the Event Bus and the Agent and stops after them; the audit query interface is still not implemented (NC-004).
- The identifier of the closed Known Issue is written as plain text in this document so a stale-reference check does not read it as a live path.
- Decisions, invariants and the approval record are unchanged. The ADR index has no invariant-matrix row for this ADR, so no matrix change is part of this row; adding one is a follow-up.
- Automated evidence now exists: the Writer server, protocol, client and integration tests of this Plan (`tests/audit_store/test_writer_server.py`, `tests/audit_store/test_ipc_protocol.py`, `tests/audit_store/test_socket_writer.py`, `tests/integration/test_audit_writer_roundtrip.py`).

## Design decisions
- Cite the tests as evidence of INV-01 to INV-04 where they cover them (allow-list refusal, queue-full reply, refused store), and keep a manual-review statement for INV-05 and INV-06.
- Remove the Known Deviation item rather than reword it, because the deviation no longer exists.

## Alternatives considered
N/A: the Plan prescribes documenting the running Writer in current-behavior wording.

## Implementation
### Target file
`docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`
### Procedure
1. In the Summary and Assumptions, reword the sentences that say the process, its IPC surface and the client call sites do not exist in code: state they are implemented.
2. In Verification, replace the statement that no test exists with the automated tests listed above and what each covers; keep the Manual Review items that remain.
3. Remove the Known Deviations item for the closed Known Issue (state that none is open for this ADR).
4. Update the compliance checklist line that mentions discrepancies registered as Known Issues, if it names the closed item.
5. Leave Decision Details, Invariants and the Approval Record unchanged.

### Method
Targeted sentence edits; no structural changes.

### Details
- A search for the closed Known Issue identifier must return no match afterwards.

## Compatibility considerations
N/A: prose only; links and front matter are preserved.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py`, `uv run python tools/check_docs_structure.py docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_reference.py`.
- `rg -n "SHARED-009" docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` returns no match.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The ADR states the Writer is implemented, cites the automated evidence and lists no Known Deviation for it (REQ-008).
- Decisions and invariants are unchanged and the ADR checkers pass (REQ-008).

## Out of Scope
- ADR-008, the ADR index and the invariant matrix; any decision change.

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
- **Requirement ID**: REQ-008 (the ADR records evidence once the implementation lands)
- **Source issue**: `issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-095623_auditwriter001_audit-writer-process-ipc.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-102141
- **Related target files**: `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`
