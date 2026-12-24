## Goal
Replace the stale 'no Unix domain socket' constraint (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit
- The Constraints bullet at lines 70-71 only.

## Assumptions
- `scripts/audit_store/socket_writer.py`, `client.py`, and `ipc_protocol.py` implement the Unix socket transport (checked at procedure time).

- Cross-plan: the store-count Plan edits the docstring of `tools/check_db_separation.py` and other lines of the ADR-018 file and the ADR index (all compatible, different lines).
- The agent-reported items in the Plan's Out-of-Scope (UNK-01) are not verified here and are not implemented.

## Design decisions
- State the current fact without a verification date; keep the second half of the bullet's meaning (the transport is purpose-built).

## Alternatives considered
- A table-driven alias list derived from the Recovery Policy Matrix: rejected in the Plan Design (a larger change for two aliases).

## Implementation
### Target file
`docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`

### Procedure
- Replace 'The repository has no Unix domain socket server or client (verified 2026-12-02), so the transport is a new design rather than an existing pattern to reuse.' by 'The Audit Writer transport is a Unix domain socket (`scripts/audit_store/socket_writer.py`, `client.py`, `ipc_protocol.py`), a purpose-built transport and not a pattern reused from another component.'

### Method
- Use Edit across the two wrapped lines; keep the line wrapping of the neighbors.

### Details
- The store-count Plan edits line 56 of this file; keep that edit intact.

## Compatibility considerations
- The checker gains two aliases in one finding type; the message and exit behavior are unchanged. The documents change one sentence and one summary line.

## Security considerations
N/A: a static checker and documentation; no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py` and `uv run python tools/check_adr_reference.py` (the cited paths resolve)
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The bullet matches the implementation and contains no dated verification claim.

## Out of Scope
- Other constraints.

- The refuted ADR-004 INV-07/INV-10 and ADR-013 citation findings, and the unverified agent-reported items.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 2026-12-24 | 2026-12-24 |  |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261224-095257_adrrev009_adr-matrix-consistency.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-101116_adrrev009_adr-matrix-consistency.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-103417
- **Related target files**: `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`
