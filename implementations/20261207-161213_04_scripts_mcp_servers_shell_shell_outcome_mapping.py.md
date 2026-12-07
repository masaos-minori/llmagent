## Goal
Create the single mapping table that turns a process result into the write outcome, the stable code, and the audit outcome, plus the derivation helper both audit writers call, so no consumer decides them on its own (REQ-006, REQ-008, REQ-011).

## Scope
**Release unit**: Outcome vocabulary and mapping
One new policy module inside the shell layer. It decides the outcome and the code; it does not run I/O, log, or map transport status.

## Assumptions
- No mapping exists today: `fmt_run_command` returns plain text (`scripts/mcp_servers/shell/shell_service.py:541-558`) and the audit record writes `outcome="ok"` unconditionally (`scripts/mcp_servers/shell/shell_service.py:419`, stated as a rule in the docstring at `:405`).
- The conservative rule is the plan's decision: a command that spawned is never `confirmed_not_applied`, because a partial write is evidence the write may have landed; a completed zero exit is `applied`; a timeout or partial output is `partially_applied`; an unconfirmed termination is `termination_unconfirmed`.
- The audit-outcome rule is one rule used by both writers (REQ-011): refusal before spawn is `rejected`, failure after spawn is `error`, a completed call is `ok`. The existing shell writer already reports `rejected` for a pre-spawn denial, so the rule is expressed here and read by `scripts/agent/tool_audit.py` (row 15).
- `resource_limit_exceeded` is emitted only for an attributable signal (the CPU-time and file-size signals); an `RLIMIT_AS` death is not attributable from the parent, so the plan's proposed rule for that case reports a signal-exit code (UNK-01). That name is not a member of `ERROR_CODES` and is not one of the fifteen codes REQ-009 lists, so `validate_event()` would refuse it; the rule needs owner confirmation before implementation (Blocker Log).
- Overlap with the frozen auditsql004 Plan on the write-outcome vocabulary is judged compatible; this module adds the mapping step that plan's procedures do not contain.
- Import direction: `shell_outcome_mapping` (new) → `shell_models`, `shell_error_codes`, `audit_store/events`, `shared/write_outcome`. `audit_store must not import from mcp_servers` is a kept contract and the reverse direction is allowed, so `uv run lint-imports` stays at 10 kept contracts.

## Design decisions
- The mapping is a table in one module, not a chain of conditionals in the service or the Agent: the process record is the only input, and every consumer reads the same function.
- `side_effect_applied` comes from spawn evidence in the mapping (REQ-008), so a handler that returns a value without having spawned cannot report an applied write.
- The derivation helper takes the code and returns the audit outcome; it does not read `is_error`, because `is_error` is a response flag and the code is the fact (`scripts/agent/tool_audit.py:485` currently derives `outcome` from `is_error`).
- Display text stays outside this module: the mapping returns outcome, code, and audit outcome, and the caller formats the text.

## Alternatives considered
- Keep the outcome decision in `ShellService` and let the Agent derive it from `is_error`: rejected, because the same process result would then be classified twice with different inputs, which is the defect REQ-011 closes.
- Map a signal exit to `unexpected_error`: rejected, because REQ-009 names a per-condition code, and an unattributable resource-limit death must be reported as the evidence the parent actually has, not as a guessed limit breach; the plan's proposed signal-exit name for that case is outside the closed set (Blocker Log).

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_outcome_mapping.py` (new)
### Procedure
1. Create the module with the policy-only docstring shape used by `scripts/mcp_servers/mdq/mdq_error_codes.py:1-16`: closed vocabulary, no I/O, dependency direction, and the import line consumers use.
2. Add `map_process_result(result)` returning the write outcome, the stable code, and the audit outcome for each terminal result: zero exit, non-zero exit, signal exit, timeout, attributable resource-limit kill, spawn failure, unconfirmed termination.
3. Add `derive_audit_outcome(code)`: pre-spawn refusal codes map to `rejected`, post-spawn failure codes map to `error`, a completed call maps to `ok`.
4. Add the spawn-evidence flag the mapping reports, so `side_effect_applied` is taken from execution evidence (REQ-008).
5. Keep the attribution rule as one documented condition: `resource_limit_exceeded` only for the CPU-time and file-size signals; the unattributable case emits no code until the owner decides the name, because the plan's proposed signal-exit name is not a registry member.

### Method
New policy-only module: one mapping table, one pure derivation function, no state, no I/O.

### Details
- The process record this mapping reads is the typed record created by row 5; the mapping does not accept a bare tuple, so the runner's return shape must land in the same phase.
- `audit_persist_failed` is decided by the service when the audit append is refused (`scripts/mcp_servers/shell/shell_service.py:432-433`), so the mapping exposes it as a code only when the caller supplies the persistence failure as the terminal fact.
- `retry_policy="never"` stays at `scripts/mcp_servers/shell/shell_tools.py:61`; the no-auto-retry behavior comes from the vocabulary set, not from a change here.

### Companion test files
N/A: Plan row 19 creates `tests/mcp_servers/shell/test_shell_outcome_mapping.py` (new) and carries its own document (the conservative rule, the audit derivation, and the leak check), so this row writes no test.

## Compatibility considerations
- The module is new, so no existing test pins it; `tests/mcp_servers/shell` currently passes 147 tests and must keep passing until the new mapping test lands.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | UNK-01 (resource-limit attribution) needs owner confirmation before the mapping is implemented; not blocking. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Row 19 has its own procedure document. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is rows 29 and 32 of the Plan. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Plan UNK-01's proposed rule reports an unattributable resource-limit death as a signal-exit code, but that name is not a member of `ERROR_CODES` and is not one of the fifteen codes REQ-009 lists, so `validate_event()` refuses it and row 2's registry additions do not include it. Needs owner confirmation before the mapping emits any value for that case. | No | — |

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
