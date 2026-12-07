## Goal
Derive the audit record's `outcome` from the code through the shared rule, so a completed run that failed in its own terms records `error` instead of `ok` (REQ-011).

## Scope
**Release unit**: Code carrier and audit derivation
One Agent-side audit writer. It reads the derivation rule; it does not decide a code or an outcome on its own.

## Assumptions
- The writer builds `outcome` from the wire flag today (`scripts/agent/tool_audit.py:485`, `"error" if is_error else "ok"`) and stores the code as `error_code=error_type` at `:488`; the plan's owner decision keeps `is_error` with its current meaning, so the flag stays an input to the response and stops being the input to the record.
- `ok`, `error`, and `rejected` are already `OUTCOMES` members (`scripts/audit_store/events.py:53`), and `validate_event()` refuses a value outside the set (`:264-265`), so the derivation rule produces names the contract already accepts; no vocabulary change is needed here.
- Finding (pending owner confirmation): the rule is stated in the shell mapping module (`scripts/mcp_servers/shell/shell_outcome_mapping.py`, row 4), and the plan records one rule called by both writers. Reading it from `scripts/agent/` is an `agent → mcp_servers` import, which `rules/env.md` Architecture documents as installer-only use, and `agent must not import mcp_servers.shell.shell_models` is an enforced contract (`.importlinter`, contract `agent-mcp-config-models`). Countermeasure: place `derive_audit_outcome()` in `scripts/shared/write_outcome.py`, the leaf layer both writers already read, and keep the shell mapping as a caller of it; `uv run lint-imports` (10 kept contracts) must be re-run after the owner confirms the placement. This is the same placement question rows 13 and 14 record for the code vocabulary.
- `build_event()` already accepts `outcome` as its third argument (`scripts/agent/tool_audit.py:161-175`), so this row supplies a value rather than adding a parameter.
- Plan row 28 is the test row shared by rows 15 and 16, so it is covered by its own document rather than as a companion here.

## Design decisions
- The record's outcome comes from the code, not from `is_error` (REQ-011): the code is the fact about what happened, and the wire flag is a response shape.
- When no code is reported (`error_type == ""`), the writer keeps the current `ok`/`error` behavior through the rule's completed-call branch, so a non-shell consumer that reports no code is unaffected.
- The derivation call is one function call at the point the event is built, so the writer does not hold its own mapping table.

## Alternatives considered
- Keep `is_error` as the source and add the derived outcome as a second field: rejected, because the plan's owner decision names one rule and one outcome field, and a second field would let the two disagree.
- Derive the outcome inside the Agent from `write_outcome`: rejected, because `write_outcome` records what the write did and cannot express a pre-spawn refusal, which is the `rejected` case.

## Implementation
### Target file
`scripts/agent/tool_audit.py`
### Procedure
1. Build `outcome` from the code through the shared derivation rule instead of `"error" if is_error else "ok"` (`scripts/agent/tool_audit.py:485`), reading the rule from the placement recorded in Assumptions.
2. Keep `error_code=error_type` as the stored code (`:488`).
3. Keep the identity, context, and details handling unchanged (`:161-185`), so only the outcome source changes.

### Method
One value substitution at the event-build point; no signature change, no new module beyond the placement decision recorded in Assumptions.

### Details
- `audit_tool_exec` is the entry point the consumer calls (`scripts/agent/tool_result_audit.py:101`), so rows 15 and 16 land in the same release unit.
- The rule is a pure function: the writer passes the code and receives `rejected`, `error`, or `ok`; no `is_error` input is read inside the rule.

### Companion test files
N/A: Plan row 28 (`tests/agent/test_tool_audit.py`) carries its own document, so this row has no companion.

## Compatibility considerations
- `tests/agent/test_tool_audit.py:735-744` asserts `outcome == "error"` for `is_error=True` with `error_code == "denied"`; under the rule `denied` is a refusal before the tool's work, so the asserted value at `:742` becomes `rejected` — that assertion is the one this row changes, and Plan row 28 restates it from the code. `:218-224` asserts `outcome == "ok"` for a completed call and stays valid through the rule's completed-call branch.
- `tests/agent/test_tool_audit.py:746-756` parametrizes `error_type` over `""` and `"tool"`; both must keep producing the current outcome through the rule's completed-call branch.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

## Security considerations
- The audit record is the safety evidence for an execution that cannot be replayed; an outcome derived from the code is what prevents a partially applied run from being recorded as a clean success (`docs/91_security/security_01_architecture-and-trust-boundaries.md`, AC-3).

## Rollback considerations
N/A: revert the commit; the writer reads the rule written by row 4 and the code carried by rows 9, 10, and 14, so the rollback is the whole release unit.

## Validation plan
- `uv run ruff check scripts/agent/tool_audit.py`, `uv run mypy scripts/agent/tool_audit.py`.
- `uv run pytest tests/agent/test_tool_audit.py -q`.
- `uv run lint-imports` (10 kept contracts; re-run after the placement decision recorded in Assumptions).
- `uv run python tools/check_docstrings.py`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The record's `outcome` comes from the code through one rule, the three rule branches are asserted, and the existing `ok` case for a completed call keeps passing (REQ-011, AC-3, AC-5).

## Out of Scope
- The derivation rule itself and the mapping table (row 4).
- The consumer that forwards the code (row 16).
- The documented rule statement, which is row 30.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Pending owner confirmation: the derivation rule cannot be read from `scripts/agent/` through `mcp_servers/shell/shell_outcome_mapping.py` under the installer-only `agent → mcp_servers` rule; countermeasure recorded in Assumptions. Not blocking. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Plan row 28 has its own procedure document. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is row 30 of the Plan. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Derivation-rule placement: reading the shell module from `scripts/agent/` conflicts with `rules/env.md` Architecture (agent → mcp_servers, installer only). Countermeasure recorded in Assumptions. | Unresolved | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-011
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `scripts/agent/tool_audit.py`
