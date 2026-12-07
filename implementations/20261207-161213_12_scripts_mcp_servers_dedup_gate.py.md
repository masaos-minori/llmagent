## Goal
Make the outcome-based refusal read the extended no-auto-retry set through the persisted outcome, and report that persisted outcome on a served terminal state, so a partially applied or unconfirmed result is refused for every retry class (REQ-007, REQ-012).

## Scope
**Release unit**: Code carrier and audit derivation
One gate module. The retry classification rules and the acquisition-status vocabulary are not changed.

## Assumptions
- The refusal branch already reads the set (`scripts/mcp_servers/dedup_gate.py:270`, `if acq.status in NO_AUTO_RETRY_OUTCOMES`), so the rule itself does not change; what has to change is the value it compares.
- `acq.status` is an acquisition status from `ACQUISITION_STATES` (`scripts/shared/mcp_dedup_schema.py:25-35`), and among the outcome names it contains `outcome_unknown` only, so `partially_applied` and `termination_unconfirmed` cannot be reached through `status` without a schema change (Plan Reference Files). The persisted outcome is the value the gate can read: `StoredResult.result_code` (`scripts/shared/mcp_dedup_rows.py:66`, read at `:104`).
- The served terminal state today reports no outcome: the `replay_completed` branch builds `DispatchResult(output=str(acq.result), is_error=False, dedup_state="duplicate_hit")` (`scripts/mcp_servers/dedup_gate.py:227-234`), so a replay of a partially applied row would look like a plain duplicate hit.
- The refusal keeps routing to reconciliation and does not mutate the stored row (`scripts/mcp_servers/dedup_gate.py:271-274`, REQ-003 AC-3, AC-4 in the existing docstring at `:44-46`).
- Plan row 23 lists `tests/mcp_servers/test_mcp_dispatch.py`, the test row shared by rows 9, 10, and 12, so it is covered by its own document rather than as a companion here.

## Design decisions
- The comparison uses the persisted outcome when the row's status is a state name, so the same set governs both the state-shaped and the outcome-shaped values; no new status value is invented, because that would need a schema change.
- The served result carries the persisted outcome on `write_outcome`, so the Agent sees the outcome the ledger recorded rather than an empty value, and `docs/22_mcp/mcp_03_01_dispatch-and-routing.md:74` (row 32) states the rule.
- The gate keeps reporting `error_type="dedup_unreplayable"` for the refusal (`scripts/mcp_servers/dedup_gate.py:292`), because the refusal is the dispatcher's own decision, not the shell's code.

## Alternatives considered
- Add `partially_applied` and `termination_unconfirmed` to `ACQUISITION_STATES`: rejected, because the plan records that no new value can become an acquisition status without a schema change, and the stored row's status is the lease state, not the execution outcome.
- Compare only `acq.status` against the extended set: rejected, because the completed row stores the outcome in `result_code` and the status stays `completed`, so the new members would never be seen and the safety rule would not apply to the case it exists for.

## Implementation
### Target file
`scripts/mcp_servers/dedup_gate.py`
### Procedure
1. Read the persisted outcome from the stored row and compare it with `NO_AUTO_RETRY_OUTCOMES` at the existing refusal point (`scripts/mcp_servers/dedup_gate.py:270`), keeping the status comparison for the state-shaped member.
2. Report the persisted outcome on the served terminal state in the `replay_completed` branch (`:227-234`).
3. Keep the routing to reconciliation, the attempt-cap message, and the `dedup_unreplayable` code unchanged (`:284-293`).
4. Update the `DispatchResult` docstring statement at `:44-46` to name the persisted outcome as the value the rule reads.

### Method
Read-path change at one decision point plus the docstring statement; no schema, no routing change.

### Details
- `tests/mcp_servers/test_mcp_dispatch.py` is the test row for this row; the refusal cases for the new members are asserted there (row 23).
- The gate does not import the shell module: the outcome arrives as data from the ledger row, so the import-layer contract is unchanged (`mcp_servers must not import from agent`, `audit_store must not import from mcp_servers`, 10 kept contracts).

### Companion test files
N/A: Plan row 23 (`tests/mcp_servers/test_mcp_dispatch.py`) carries its own document, so this row has no companion.

## Compatibility considerations
- The refusal branch is covered by existing tests that pin `outcome_unknown` behavior; they must keep passing, since `outcome_unknown` stays a member of both the state set and the outcome set.
- `tests/shared/test_workflow_state_store.py:1288,1322,1329` computes the representable no-auto-retry states from the live set and must keep passing unchanged (Plan Reference Files).
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

## Security considerations
- The refusal is the fail-closed rule for a tool whose commands cannot be replayed safely; honoring the extended set is what prevents an automatic replay of a partially applied command (Reason for Change, AC-9).

## Rollback considerations
N/A: revert the commit; the gate reads the value written by row 11, so the rollback is the whole release unit.

## Validation plan
- `uv run ruff check scripts/mcp_servers/dedup_gate.py`, `uv run mypy scripts/mcp_servers/dedup_gate.py`.
- `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q`.
- `uv run pytest tests/shared/test_workflow_state_store.py -q` for the intersection consumer.
- `uv run lint-imports` (10 contracts kept).
- `uv run python tools/check_docstrings.py`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- A row whose persisted outcome is a new member is refused for every retry class, the served terminal state reports the persisted outcome, and `retry_policy="never"` is preserved through `scripts/mcp_servers/shell/shell_tools.py:61` (REQ-007, REQ-012, AC-4, AC-9).

## Out of Scope
- The extended set itself (row 1).
- The ledger write (row 11) and the documented routing rule (row 32).
- Dedup fail-open behavior for retryable non-shell tools (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Overlap with the frozen auditsql004 Plan on this file is judged compatible; that Plan established the read point this row extends. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Plan row 23 has its own procedure document. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is row 32 of the Plan. |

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
- **Requirement ID**: REQ-007, REQ-012
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `scripts/mcp_servers/dedup_gate.py`
