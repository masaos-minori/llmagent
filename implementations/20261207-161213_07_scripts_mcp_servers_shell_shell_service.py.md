## Goal
Make the service consume the runner's typed process result through the mapping, so the audit record reports the derived outcome and code instead of `ok`, the handler returns the text-plus-outcome pair, and the duplicated kill path is gone (REQ-004, REQ-006, REQ-008, REQ-011, REQ-013).

## Scope
**Release unit**: Outcome vocabulary and mapping
One service module. It reads the mapping; it does not decide an outcome or a code on its own.

## Assumptions
- The audit writer always reports `outcome="ok"` today (`scripts/mcp_servers/shell/shell_service.py:419`, with the rule stated in its docstring at `:405`), and it passes no `error_code`; `build_event` already accepts both fields (`scripts/mcp_servers/audit.py:171-186`), so this row supplies values rather than adding parameters.
- The handler returns plain text (`scripts/mcp_servers/shell/shell_service.py:541-558`), which the dispatcher reads as "no classified outcome" (`scripts/mcp_servers/dispatch.py:287-289`); the pair form already exists, so this row uses it.
- `_kill_timed_out_process` is a wrapper that delegates to the runner's public unconditional kill method (`scripts/mcp_servers/shell/shell_service.py:435-437`); the wrapper is removed as the runner's policy-aware path becomes the only kill path (REQ-013), which is row 6.
- `_resolve_exit_code` returns `-1` when no exit code exists (`scripts/mcp_servers/shell/shell_service.py:460-462`); that value is display evidence, not the termination kind, so the record's kind is what the audit record reports.
- The audit append failure stays best-effort and is never propagated (`scripts/mcp_servers/shell/shell_service.py:430-433`); `audit_persist_failed` is the code for that state, and it does not change the response the caller receives.
- `tests/mcp_servers/shell/test_shell_mcp_service.py` is the test row shared by rows 5 and 7 and carries its own design decisions, so it is covered by its own document (Plan row 21) rather than as a companion here.

## Design decisions
- The service reads the mapping's result and forwards it; the outcome decision is not repeated here (REQ-006).
- The handler returns the text-plus-outcome pair, and the display text keeps the shape the tests pin (`tests/mcp_servers/shell/test_shell_mcp_service.py:811-827` asserts the plain-text format), so the pair is added without changing the text, and the code travels through the carrier, not through the text (REQ-004).
- The audit record's outcome comes from the shared derivation rule (REQ-011), so a completed failure no longer records `ok`; the docstring rule at `:405` is rewritten to state the derived rule rather than the fixed `ok`.
- `side_effect_applied` follows the mapping's spawn evidence (REQ-008), so a dry-run preview and a pre-spawn denial cannot report an applied write.
- The `details_json` keys the test asserts (`cmd`, `argv`, `cwd`, `uid`, `exit`, `elapsed`, `truncated`, `tests/mcp_servers/shell/test_shell_mcp_service.py:322-329`) are unchanged; the outcome and code are contract fields, not detail keys, so `DETAILS_ALLOW_LIST` does not change.

## Alternatives considered
- Keep `outcome="ok"` for the completion record and report the failure only in `error_code`: rejected, because REQ-011 defines one derivation rule used by both writers, and a completed shell failure recorded as `ok` is the wrong state the Plan's Reason for Change names.
- Derive the outcome inside the service from `timed_out` and `exit_code`: rejected, because that would create a second decision point beside row 4's mapping.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_service.py`
### Procedure
1. Consume the runner's typed process record and pass it to the mapping (row 4) (`scripts/mcp_servers/shell/shell_service.py:464-476`).
2. Replace the `_kill_timed_out_process` wrapper (`:435-437`) with the runner's policy-aware kill path (REQ-013).
3. In `_write_audit_log`, report the derived audit outcome and the stable code instead of the fixed `outcome="ok"` (`:419`), and update the docstring rule at `:405` to the derived rule.
4. Return the text-plus-outcome pair from `fmt_run_command` (`:541-558`) without changing the formatted text the tests pin.
5. Report `audit_persist_failed` as the code when the append is refused (`:430-433`), keeping the failure best-effort and unpropagated.

### Method
Call-site change plus one docstring rule statement; no new data structure, no new module.

### Details
- The blast radius of the handler return-shape change is the shell dispatch table and the pair normalization in `scripts/mcp_servers/dispatch.py:281-289`; both are in this Plan (row 10) and the same release unit.
- `tests/mcp_servers/shell/test_shell_mcp_service.py` asserts the audit record through the shared audit-client fixture (`:45-57`), so the new outcome and code assertions are added to the existing record test (`:312-329`), which asserts `details_json` keys only today.
- The service does not import the Agent layer: the derivation helper is read through the shell mapping module, keeping `mcp_servers must not import from agent` (10 kept contracts).

### Companion test files
N/A: the plan's test row 21 for `tests/mcp_servers/shell/test_shell_mcp_service.py` carries its own document, so this row has no companion.

## Compatibility considerations
- `tests/mcp_servers/shell/test_shell_mcp_service.py:811-827` pins the plain-text handler result; the pair form must keep that text identical.
- `tests/mcp_servers/shell/test_shell_server_endpoints.py` asserts the response body and `is_error` (`:108-124`, `:198-210`); those assertions stay valid, and the code assertion is added by row 22.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

## Security considerations
- The audit record is the safety evidence for a tool whose commands cannot be replayed, so a wrong outcome (`ok` for a partial write) is the failure this row closes (Reason for Change, AC-3).

## Rollback considerations
N/A: revert the commit; the service reads rows 4, 5, and 6, so the rollback is the whole release unit.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_service.py`, `uv run mypy scripts/mcp_servers/shell/shell_service.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q`.
- `uv run lint-imports` (10 contracts kept).
- `uv run python tools/check_docstrings.py`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The service consumes the typed result through the mapping, the audit record reports the derived outcome and code, the handler returns the text-plus-outcome pair with unchanged display text, and the duplicate kill wrapper is gone (REQ-004, REQ-006, REQ-008, REQ-011, REQ-013, AC-1, AC-3, AC-5, AC-6, AC-11).

## Out of Scope
- The mapping itself (row 4) and the runner that produces the record (row 6).
- The response model and the transport parser (rows 9, 14).
- The audit intent and completion event shapes, which belong to shellmcp003.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on rows 4, 5, and 6 in the same release unit. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Plan row 21 has its own procedure document. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is row 29 of the Plan. |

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
- **Requirement ID**: REQ-004, REQ-006, REQ-008, REQ-011, REQ-013
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `scripts/mcp_servers/shell/shell_service.py`
