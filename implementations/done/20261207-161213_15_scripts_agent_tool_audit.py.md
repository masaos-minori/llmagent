## Goal
Derive the audit record's `outcome` from the code through the shared rule, so a completed run that failed in its own terms records `error` instead of `ok` (REQ-011).

## Scope
**Release unit**: Code carrier and audit derivation
One Agent-side audit writer. It reads the derivation rule; it does not decide a code or an outcome on its own.

## Assumptions
- The writer builds `outcome` from the wire flag today (`scripts/agent/tool_audit.py:485`, `"error" if is_error else "ok"`) and stores the code as `error_code=error_type` at `:488`; the plan's owner decision keeps `is_error` with its current meaning, so the flag stays an input to the response and stops being the input to the record.
- `ok`, `error`, and `rejected` are already `OUTCOMES` members (`scripts/audit_store/events.py:57`), and `validate_event()` (`:227`) refuses a value outside the set (`:234-235`), so the derivation rule produces names the contract already accepts; no vocabulary change is needed here.
- Placement (plan UNK-05, resolved by the owner 2026-12-08 as amendment row 35): `derive_audit_outcome()` is in `scripts/shared/error_codes.py`, the leaf layer both writers already read, and the shell mapping (`scripts/mcp_servers/shell/shell_outcome_mapping.py`, row 4) is a caller of it. Reading the rule from `scripts/agent/` therefore crosses no layer: `agent → shared` already exists (`scripts/agent/tool_loop_guard.py:26`), and `shared` is the lowest layer, so no `shared → audit_store` import is created. `uv run lint-imports` (10 kept contracts) is re-run as usual.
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
1. Build `outcome` from the code through the shared derivation rule instead of `"error" if is_error else "ok"` (`scripts/agent/tool_audit.py:485`), reading the rule from the placement recorded in Assumptions and passing `is_error` as the rule's `failed` keyword.
2. Keep `error_code=error_type` as the stored code (`:488`).
3. Keep the identity, context, and details handling unchanged (`:161-185`), so only the outcome source changes.

### Method
One value substitution at the event-build point; no signature change, no new module beyond the placement decision recorded in Assumptions.

### Details
- `audit_tool_exec` is the entry point the consumer calls (`scripts/agent/tool_result_audit.py:101`), so rows 15 and 16 land in the same release unit.
- The rule is a pure function: the writer passes the code and receives `rejected`, `error`, or `ok`. The rule's second input is the `failed` keyword, which it consults only when the code is empty, so the writer passes `is_error` as `failed` to keep the completed-call behavior for a consumer that reports no code; the flag is not read as an outcome source by itself.

### Companion test files
N/A: Plan row 28 (`tests/agent/test_tool_audit.py`) carries its own document, so this row has no companion.

## Compatibility considerations
- `tests/agent/test_tool_audit.py:734-742` asserts `outcome == "error"` for `is_error=True` with `error_code == "denied"` (`error_code` at `:741`, `outcome` at `:742`); under the rule `denied` is a pre-spawn refusal (`PRE_SPAWN_REFUSAL_CODES`), so the asserted value at `:742` becomes `rejected` — that assertion is the one this row changes, and Plan row 28 restates it from the code. `:218-224` asserts `outcome == "ok"` for a completed call (the pin at `:223`) and stays valid through the rule's completed-call branch.
- `tests/agent/test_tool_audit.py:746-757` parametrizes `error_type` over `""` and `"tool"`; both must keep producing the current outcome through the rule's completed-call branch. That test asserts no event is appended (`:757`) and asserts no outcome, so it is unaffected by the derivation as long as the empty and `tool` cases keep the completed-call behavior.
- `tests/agent/test_repository_gateway.py:268` asserts `outcome == "error"` for the same `denied` code on the gateway policy-denial path (`error_code` at `:267`). The plan's Predictable fallout list named only the `tests/agent/test_tool_audit.py` pin; the release-unit suite run found this one. Under the rule the denial happens before the tool's work, so the asserted value becomes `rejected`, and the assertion is aligned with the rule in the same change.
- `tests/agent/test_tool_audit.py` is a baseline unclassified entry (`tools/test_taxonomy_baseline.txt`, reason `issues/done/20261119-145310_cliplc012_characterization-test-split.md`). This row changes one existing assertion, so it claims no marker change; the module's mixed-kind handling (the baseline entry removal and the `contract` markers on the cases row 28 adds) is recorded in Plan row 28, per the owner's taxonomy decision of 2026-12-08.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-223000 | 20261208-223500 | Step 3b recorded before implementation. Citations corrected: OUTCOMES is at scripts/audit_store/events.py:57, validate_event() at :227 and the refusal at :234-235, and the pin range is tests/agent/test_tool_audit.py:734-742. Verified: the outcome expression at scripts/agent/tool_audit.py:485, error_code=error_type at :488, build_event() at :161-185, the consumer entry at scripts/agent/tool_result_audit.py:101. One wording correction: the rule takes the failed keyword and reads it only when the code is empty, so the writer passes is_error as failed; the flag stops being the outcome source. Implemented: the event-build point calls derive_audit_outcome(error_type, failed=is_error), so the writer holds no mapping table. |
| 2 | Add or update tests per Validation plan | Completed | 20261208-223500 | 20261208-224000 | Plan row 28 has its own procedure document and owns the markers and the new cases. This row aligned the two pins the rule changes: tests/agent/test_tool_audit.py:742 asserts rejected for the denied code, and tests/agent/test_repository_gateway.py:268 asserts rejected for the same code on the gateway policy-denial path, a pin the plan's Predictable fallout bullet did not name and the release-unit suite run found, recorded in this document's Compatibility section and in the plan's Release-unit pin findings. No new case is added here. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-224000 | 20261208-230000 | ruff format and check, mypy on the module and on the whole source set, lint-imports (10 kept, 0 broken), check_docstrings, check_test_taxonomy, check_mock_patch_targets and run_validation_gates pass. tests/agent/test_tool_audit.py passes 65. The impact-selected run first reported six failures, of which one is this row's pin (tests/agent/test_repository_gateway.py) and five are the response key-set pins the plan did not name, fixed with the pins listed in the plan's Release-unit pin findings; after the fix the affected areas tests/agent, tests/mcp_servers and tests/shared pass 11900 with 5 skipped. Full suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is row 30 of the Plan, which has its own procedure document. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Derivation-rule placement: reading the shell module from `scripts/agent/` conflicts with `skills/DESIGN.md` Import layer contract (agent → mcp_servers, installer only). Countermeasure recorded in Assumptions. | Yes (2026-12-08) | Resolved by plan UNK-05 / amendment row 35: the rule is read from `scripts/shared/error_codes.py`, which `agent` already reads; the shell mapping is a caller. |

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
