## Goal
Make the outcome-based refusal read the extended no-auto-retry set through the persisted outcome, and report that persisted outcome on a served terminal state, so a partially applied or unconfirmed result is refused for every retry class (REQ-007, REQ-012).

## Scope
**Release unit**: Code carrier and audit derivation
One gate module. The retry classification rules and the acquisition-status vocabulary are not changed.

## Assumptions
- The refusal branch already reads the set (`scripts/mcp_servers/dedup_gate.py:270`, `if acq.status in NO_AUTO_RETRY_OUTCOMES`), so the rule itself does not change; what has to change is the value it compares.
- `acq.status` is an acquisition status from `ACQUISITION_STATES` (`scripts/shared/mcp_dedup_schema.py:25-35`, the column CHECK at `:53`), and among the outcome names it contains `outcome_unknown` only, so `partially_applied` and `termination_unconfirmed` cannot be reached through `status` without a schema change (Plan Reference Files). The persisted outcome is the value the gate can read: `StoredResult.result_code` (`scripts/shared/mcp_dedup_rows.py:66`, read at `:104`).
- The served terminal state today reports no outcome: the `replay_completed` branch builds `DispatchResult(output=str(acq.result), is_error=False, dedup_state="duplicate_hit")` (`scripts/mcp_servers/dedup_gate.py:227-234`), so a replay of a partially applied row would look like a plain duplicate hit.
- The refusal keeps routing to reconciliation and does not mutate the stored row (`scripts/mcp_servers/dedup_gate.py:271-274`, REQ-003 AC-3, AC-4 in the existing docstring at `:44-46`).
- Plan row 23 lists `tests/mcp_servers/test_mcp_dispatch.py`, the test row shared by rows 9, 10, and 12, so it is covered by its own document rather than as a companion here.

## Design decisions
- The comparison uses the persisted outcome when the row's status is a state name, so the same set governs both the state-shaped and the outcome-shaped values; no new status value is invented, because that would need a schema change.
- The served result carries the persisted outcome on `write_outcome`, so the Agent sees the outcome the ledger recorded rather than an empty value; `docs/22_mcp/mcp_03_01_dispatch-and-routing.md:74` states the outcome-based routing rule and the response-field section at `:99` is where the served value is read, so the rule is stated there by row 32 without restating the vocabulary, which `:74` already defers to `mcp_02_03`.
- The gate keeps reporting `error_type="dedup_unreplayable"` (`scripts/mcp_servers/dedup_gate.py:292`), because the refusal is the dispatcher's own decision, not the shell's code, and that value is a member of the closed set in `scripts/shared/error_codes.py`.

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
- `tests/agent/workflow/test_workflow_state_store.py:1288,1322,1329-1330` computes the representable no-auto-retry states from the live set and must keep passing unchanged (Plan Reference Files; the plan cites the file as `tests/shared/test_workflow_state_store.py`, which does not exist — the file is the one named here).
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

## Security considerations
- The refusal is the fail-closed rule for a tool whose commands cannot be replayed safely; honoring the extended set is what prevents an automatic replay of a partially applied command (Reason for Change, AC-9).

## Rollback considerations
N/A: revert the commit; the gate reads the value written by row 11, so the rollback is the whole release unit.

## Validation plan
- `uv run ruff check scripts/mcp_servers/dedup_gate.py`, `uv run mypy scripts/mcp_servers/dedup_gate.py`.
- `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q`.
- `uv run pytest tests/agent/workflow/test_workflow_state_store.py -q` for the intersection consumer.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-235500 | 20261208-235700 | Executed in the amended order. Step 3b recorded before implementation: AcquisitionResult (scripts/shared/mcp_dedup_rows.py:178-194) carries no result_code, so the gate cannot read the outcome from the acquisition and reads the stored row through store.get_execution(key). The read is placed before the replay branch because the store never consults result_code (scripts/shared/mcp_dedup_claim.py:215-228 returns replay_completed for a completed row whatever it recorded), so the recorded outcome takes precedence over the state transition (Plan D-4). New symbols: WRITE_OUTCOME_MEMBERS derived from get_args(WriteOutcome) because the gate cannot import audit_store for WRITE_OUTCOME_VALUES; _persisted_outcome; _no_auto_retry_refusal, shared by the state-shaped and the outcome-shaped refusal so the attempt-cap message and the dedup_unreplayable code are unchanged. The module docstring statement names the persisted outcome as the value the rule reads. No test pins the refusal output text and no test asserts a get_execution call count, so no pin was replaced. |
| 2 | Add or update tests per Validation plan | Completed | 20261208-235700 | 20261208-235800 | Four contract cases added to tests/mcp_servers/test_mcp_dispatch.py, the test row shared by rows 9, 10 and 12: a completed row that recorded partially_applied or termination_unconfirmed is refused as reconciliation_required with no handler re-execution and no row mutation, asserted for both the retryable policy and a non-retryable one; the served duplicate_hit carries the recorded outcome, asserted with applied, which is not a member of the set so the row is still served. The refusal matrix pins at tests/mcp_servers/test_mcp_dispatch.py:1008-1070 and the duplicate_hit pins at :757, :777 and :832 are unchanged. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-235800 | 20261208-235900 | ruff format --check, ruff check, mypy on the module, lint-imports (10 kept, 0 broken), check_docstrings, check_module_size, check_test_taxonomy, check_mock_patch_targets and run_validation_gates pass. tests/mcp_servers/test_mcp_dispatch.py passes 191 and tests/agent/workflow/test_workflow_state_store.py passes 59, three consecutive runs with the same result. Full suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is row 32 of the Plan, which has its own procedure document. |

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
