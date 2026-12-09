## Goal
Create the single mapping table that turns a process result into the write outcome, the stable code, and the audit outcome, calling the shared derivation rule in `scripts/shared/error_codes.py`, so no consumer decides them on its own (REQ-006, REQ-008, REQ-011).

## Scope
**Release unit**: Outcome vocabulary and mapping
One new policy module inside the shell layer. It decides the outcome and the code; it does not run I/O, log, or map transport status.

## Assumptions
- No mapping exists today: `fmt_run_command` returns plain text (`scripts/mcp_servers/shell/shell_service.py:582-599`).
- The audit record writes `outcome="ok"` unconditionally in `_write_audit_log` (`scripts/mcp_servers/shell/shell_service.py:433-480`, the value at `:466`), stated as a rule in its docstring at `:447`.
- The conservative rule is the plan's decision: a command that spawned is never `confirmed_not_applied`, because a partial write is evidence the write may have landed; a completed zero exit is `applied`; a timeout or partial output is `partially_applied`; an unconfirmed termination is `termination_unconfirmed`.
- The audit-outcome rule is one rule used by both writers (REQ-011): refusal before spawn is `rejected`, failure after spawn is `error`, a completed call is `ok`. The rule lives in `scripts/shared/error_codes.py` (Plan row 35); this module is a caller of it, and `scripts/agent/tool_audit.py` (row 15) is the other caller, so `agent` reads the rule through `shared`, not through the shell layer.
- `resource_limit_exceeded` is emitted only for an attributable signal (the CPU-time and file-size signals); an `RLIMIT_AS` death is not attributable from the parent. UNK-01 was resolved by the owner on 2026-12-08: the unattributable case reports the termination kind `signal_exit` (new) with the code `unexpected_error`, a registry member, so no code name is added and REQ-009's fifteen-code set is unchanged.
- Overlap with the frozen auditsql004 Plan on the write-outcome vocabulary is judged compatible; this module adds the mapping step that plan's procedures do not contain.
- Import direction: `shell_outcome_mapping` (new) → `shell_models`, `shell_error_codes`, `shared/write_outcome`, and `shared/error_codes` for the derivation rule. `audit_store must not import from mcp_servers` is a kept contract and the reverse direction is allowed, so `uv run lint-imports` stays at 10 kept contracts.

## Design decisions
- The mapping is a table in one module, not a chain of conditionals in the service or the Agent: the process record is the only input, and every consumer reads the same function.
- `side_effect_applied` comes from spawn evidence in the mapping (REQ-008), so a handler that returns a value without having spawned cannot report an applied write.
- The derivation rule takes the code and returns the audit outcome; it does not read `is_error`, because `is_error` is a response flag and the code is the fact (`scripts/agent/tool_audit.py:485` currently derives the outcome from `is_error`). This module calls the shared rule and does not define it.
- Display text stays outside this module: the mapping returns outcome, code, and audit outcome, and the caller formats the text.
- The mapping result is a frozen record with the four values consumers read: `write_outcome`, `code`, `audit_outcome`, `side_effect_applied`. The record field `spawned` is the evidence; the result field `side_effect_applied` is the derived flag, true only for an outcome that is evidence the write landed.
- `unexpected_error` names no stage in the shared sets, so the mapping passes `failed` for every failure kind, and only a completed zero exit is not a failure. Without that argument the rule would report `ok` for a signal exit, which is the defect REQ-011 closes.
- A code the caller recorded at a decision point is read before the table: the table cannot decide a failure that happened after the process ended, such as `audit_persist_failed`, whose write outcome is `applied_audit_failed`.
- Order note: row 5 lands before this row, because the mapping reads the record type and the termination-kind names.

## Alternatives considered
- Keep the outcome decision in `ShellService` and let the Agent derive it from `is_error`: rejected, because the same process result would then be classified twice with different inputs, which is the defect REQ-011 closes.
- Map a signal exit to `unexpected_error`: rejected for an attributable signal exit, because REQ-009 names a per-condition code. It is the value the plan's resolved rule (UNK-01, owner 2026-12-08) uses for the unattributable resource-limit death, reported as the evidence the parent actually has rather than as a guessed limit breach.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_outcome_mapping.py` (new)
### Procedure
1. Create the module with the policy-only docstring shape used by `scripts/mcp_servers/mdq/mdq_error_codes.py:1-16`: closed vocabulary, no I/O, dependency direction, and the import line consumers use.
2. Add `map_process_result(result)` returning the write outcome, the stable code, and the audit outcome for each terminal result: zero exit, non-zero exit, signal exit, timeout, attributable resource-limit kill, spawn failure, unconfirmed termination.
3. Call `derive_audit_outcome()` from `scripts/shared/error_codes.py` (Plan row 35); the rule itself is not defined here: pre-spawn refusal codes map to `rejected`, post-spawn failure codes map to `error`, a completed call maps to `ok`.
4. Add the spawn-evidence flag the mapping reports, so `side_effect_applied` is taken from execution evidence (REQ-008).
5. Keep the attribution rule as one documented condition: `resource_limit_exceeded` only for the CPU-time and file-size signals; the unattributable case reports the termination kind `signal_exit` (new) with the code `unexpected_error`, per the resolved UNK-01 decision.

### Method
New policy-only module: one mapping table, no state, no I/O; the audit-outcome derivation is read from the shared rule in `scripts/shared/error_codes.py`.

### Details
- The process record this mapping reads is the typed record created by row 5; the mapping does not accept a bare tuple, so the runner's return shape must land in the same phase.
- `audit_persist_failed` is decided by the service at the append-failure decision point, so the mapping exposes it as a code only when the caller supplies the persistence failure as the terminal fact.
- The decision point is inside `_write_audit_log` (`scripts/mcp_servers/shell/shell_service.py:433-480`); the docstring states the rule at `:447`.
- `retry_policy` stays `"never"` at `scripts/mcp_servers/shell/shell_tools.py:61`; the no-auto-retry behavior comes from the vocabulary set, not from a change here.

### Companion test files
N/A: Plan row 19 creates `tests/mcp_servers/shell/test_shell_outcome_mapping.py` (new) and carries its own document (the conservative rule, the audit derivation, and the leak check), so this row writes no test.

## Compatibility considerations
- The module is new, so no existing test pins it; `tests/mcp_servers/shell` currently passes 197 tests and must keep passing until the new mapping test lands. The Plan recorded 147, which is stale as of 2026-12-08.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` builds the shell dispatch table and the registry key set; neither changes here.

## Security considerations
- The conservative rule is a safety rule: a result that may have been partially applied must never be treated as proof that nothing happened, because a replay of a partially applied command is the incident the plan is preventing (Reason for Change).

## Rollback considerations
N/A: delete the new module; rows 4, 7, 8, and 15 read it, so the rollback is the whole release unit.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_outcome_mapping.py`, `uv run mypy scripts/mcp_servers/shell/shell_outcome_mapping.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_outcome_mapping.py -q`.
- `uv run lint-imports` for the new module (10 contracts kept).
- `uv run python tools/check_docstrings.py`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- One table maps every terminal process result to the outcome, code, and audit outcome, the conservative rule holds, and the mapping is the only place those values are decided (REQ-006, REQ-008, REQ-011, AC-1, AC-3, AC-6).

## Out of Scope
- The process record itself (row 5) and the runner that produces it (row 6).
- The response envelope and the transport parser (rows 8, 9, 14).
- The dedup ledger column semantics (row 11).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-162000 | 20261208-163000 | Step 3b: derive_audit_outcome is read as a caller of the shared rule in scripts/shared/error_codes.py, not defined here. Implemented: TERMINATION_RESULT with one row per terminal kind, the conservative rule (a spawned command is never confirmed_not_applied; a completed non-zero exit is partially_applied; only an unspawned command can be proven not applied), CODE_OUTCOME for a caller-recorded code read before the table, APPLIED_EVIDENCE_OUTCOMES for the side_effect_applied flag, and MappedProcessResult as the typed result. Two additions the procedure did not name are recorded in Design decisions: FAILED_TERMINATION_KINDS, because unexpected_error names no stage in the shared sets and the rule would otherwise report ok for a signal exit, and the frozen result record. The signal-exit row carries unexpected_error for the unattributable death (UNK-01, owner 2026-12-08). Behavior checked by hand for all seven kinds plus the caller-code case. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Plan row 19 (tests/mcp_servers/shell/test_shell_outcome_mapping.py) carries its own procedure document, including the conservative rule, the audit derivation, and the leak check, so no test is written here. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-163116 | 20261208-163000 | ruff format --check and ruff check pass; mypy with the CI invocation reports 721 source files clean; lint-imports 10 kept 0 broken (shell -> shared is the allowed direction); bandit 0 findings; check_docstrings, check_module_size, check_test_taxonomy, and run_validation_gates pass. The existing shell suite passes at 197 tests. The stale check reports new_target_exists for the file this row created, which is the expected post-execution state. Full suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is rows 29 and 32 of the Plan, not this row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Plan UNK-01's proposed rule reported an unattributable resource-limit death as a signal-exit code that is not a member of `ERROR_CODES`. Resolved by the owner on 2026-12-08: the unattributable case reports the termination kind `signal_exit` (new) with the code `unexpected_error`, so no code name was added and REQ-009's fifteen-code set is unchanged. | Yes | 2026-12-08 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-006, REQ-008, REQ-011
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `scripts/mcp_servers/shell/shell_outcome_mapping.py`, `tests/mcp_servers/shell/test_shell_outcome_mapping.py`
