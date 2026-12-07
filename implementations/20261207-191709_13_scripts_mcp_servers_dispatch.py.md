## Goal
Gate the executed call on the same derivation and report the same codes for the static prerequisite states, so dispatch, `/health`, `/v1/tools`, and the status display state one result for one state (REQ-006, REQ-008, AC-6, AC-8).

## Scope
**Release unit**: readiness derivation

Dispatch is the fourth reader. The change is what the gate reads and which code it reports; no new gate semantics and no new outcome are introduced, because this module serves all ten servers.

## Assumptions
- The existing typed gate points are `audit_client_available()` (`scripts/mcp_servers/dispatch.py:120`) and the dedup refusal path (lines 320-345), which capture a store refusal as a typed start state for the audit.
- Codes for the prerequisite states are the constants plan row 1 declares; codes for the dedup and audit states are the ones already in the registry `scripts/audit_store/events.py:63-101` (`dedup_store_error`, `database_unavailable`, `dependency_unreachable`). This row adds no code to either registry.
- The audit-failure code naming is owned by the frozen shellmcp002 and shellmcp003 Plans; this row reports what those Plans define, and the open naming condition recorded in their Blocker Logs is not resolved here.
- The outcome mapping and the intent semantics stay as the frozen Plans define them (plan Assumptions), so no dispatch outcome changes for a non-shell server.

## Design decisions
- The gate reads the derivation instead of its own comparison, because a gate that recomputes readiness is the disagreement AC-8 tests for.
- Reporting stays on the existing typed path: the refusal is still a typed decision captured for the audit, so the audit shape does not change.

## Alternatives considered
- Add a shell-specific gate branch in dispatch: rejected, because the module is shared by all ten servers and a branch would create a second decision path, which the plan Risk names as the hazard.
- Map prerequisite states onto existing error kinds: rejected, because AC-8 requires the same code per state, and a mapping would make dispatch report a different value from health for the same state.

## Implementation
### Target file
`scripts/mcp_servers/dispatch.py`
### Procedure
1. Read `derive_readiness()` (plan row 2) for the static prerequisite states at the existing gate points (`scripts/mcp_servers/dispatch.py:120`, lines 320-345).
2. Report the derivation's code for each prerequisite state on the typed refusal, keeping the existing dedup and audit codes unchanged.
3. Keep the audited asymmetry and the typed start state behavior, so no new outcome appears for any server.

### Method
Read-through change at the gate; no new branch, no new state, no I/O.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- Fan-in is the reason the pin matters: `tests/mcp_servers/test_mcp_dispatch.py` is the pin for the dispatch boundary (plan row 27).

### Companion test files
N/A: the dispatch refusal codes are plan row 27 and carry their own document; this row writes no test.

## Compatibility considerations
- `tests/mcp_servers/test_mcp_dispatch.py` is outside the classified test areas and has no baseline entry; this row adds no taxonomy marker, so `tools/check_test_taxonomy.py` reports nothing for it.
- `scripts/mcp_servers/dedup_gate.py` and `scripts/shared/mcp_dedup.py` are read through their existing interfaces (`scripts/shared/mcp_dedup.py:351` `start_state`), read-only (`REQ-013`, AC-12).

## Security considerations
- Codes and counts only, so a dispatch report cannot carry a path or a username (AC-5).
- A prerequisite that cannot be proven still refuses the call; the gate does not become permissive for the other servers.

## Rollback considerations
N/A: revert the commit; the gate has no state beyond the injected store and client.

## Validation plan
- `uv run ruff check scripts/mcp_servers/dispatch.py`, `uv run mypy scripts/mcp_servers/dispatch.py`, `uv run bandit -r scripts/mcp_servers/dispatch.py`.
- `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q` (plan Validation plan).
- Cross-reader agreement: `uv run pytest tests/mcp_servers/shell/test_readiness_agreement.py -q` (plan row 28).

## Completion criteria
- Dispatch reports the shared codes for each prerequisite state and agrees with the other three readers (AC-6, AC-8).
- No dispatch outcome changes for a non-shell server (plan Risk).

## Out of Scope
- The derivation and the vocabulary (plan rows 1, 2).
- The outcome mapping and intent semantics owned by the frozen shellmcp002 Plan.
- The audit event content owned by the frozen shellmcp003 Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Consumes `derive_readiness()` from plan row 2; reports codes from plan row 1. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Refusal codes are plan row 27; agreement is plan row 28. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Readiness-derivation unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Codes are enumerated by plan row 31. |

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
- **Requirement ID**: REQ-006, REQ-008
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `scripts/mcp_servers/dispatch.py`
