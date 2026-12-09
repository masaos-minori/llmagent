## Goal
Give the call-boundary refusal code a row in the outcome table, so the write outcome an audit-failure response carries is decided by the table instead of by the handler (REQ-006, REQ-008, AC-8).

## Scope
**Release unit**: single shell emission

One entry in an existing closed mapping table, plus the assertion that the entry resolves. No signature change, no I/O, no logging, no transport status mapping.

Plan rows 15 and 16, added to the frozen table on 2026-12-09 by the owner decision recorded in the Plan's Blocker Log; this document is the procedure for row 15 and row 16 is its companion. It is the prerequisite of procedure 03, which reports the code at the call boundary.

## Assumptions
- `CODE_OUTCOME` (`scripts/mcp_servers/shell/shell_outcome_mapping.py:69`) is read at `:124` before the termination-kind fallback, so a code the caller records at a decision point wins over the kind row; adding an entry needs no change to `map_process_result()`.
- The code names no stage, so `derive_audit_outcome()` reads it through its `failed` argument (`scripts/shared/error_codes.py:160-176`). This row does not add the name to `PRE_SPAWN_REFUSAL_CODES` or `POST_SPAWN_FAILURE_CODES` (procedure 01 Assumptions); the record's `outcome` is decided at the boundary by `failed=True`, and no record exists when the append is refused.
- `APPLIED_EVIDENCE_OUTCOMES` (`scripts/mcp_servers/shell/shell_outcome_mapping.py:71-73`) already contains `APPLIED_AUDIT_FAILED`, so `side_effect_applied` keeps reporting spawn evidence for this code unchanged.
- The module already imports the shell code vocabulary (`scripts/mcp_servers/shell/shell_error_codes.py`), so the entry reads the constant procedure 13 registered; no import direction changes.

## Design decisions
- The entry maps `AUDIT_UNAVAILABLE` to `APPLIED_AUDIT_FAILED`, the same outcome the `audit_persist_failed` entry states: a command that ran and then had its audit record refused is still a write that ran (owner decision of 2026-12-09, recorded in the Plan's Blocker Log).
- The comment above the table states both conditions in one sentence: a write that ran and then failed to persist its record, whether the Writer was unreachable at append time or refused the persist.

## Alternatives considered
- Let the handler decide the outcome for a refusal at the boundary: rejected, because this module is the single table the plan names for the terminal state, and a boundary that decides it would reintroduce a second authority (REQ-006).
- Add the code to `POST_SPAWN_FAILURE_CODES` so the derived outcome reads `error` without the `failed` argument: rejected, because the code names the persistence stage rather than a spawn stage, and procedure 01 recorded the `failed` argument as its rule.
- Leave `CODE_OUTCOME` unchanged and let the refusal fall through to the kind row: rejected, because a completed run would then report `applied`, which AC-8 forbids for a refused append.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_outcome_mapping.py` (Plan row 15)
### Procedure
1. Import `AUDIT_UNAVAILABLE` from `scripts/mcp_servers/shell/shell_error_codes.py` with the codes the module already reads (REQ-008, REQ-009).
2. Add the entry `AUDIT_UNAVAILABLE: APPLIED_AUDIT_FAILED` to `CODE_OUTCOME` (`scripts/mcp_servers/shell/shell_outcome_mapping.py:69`) and state in the comment above the table which two conditions the outcome answers (REQ-006, AC-8).
3. Do not change `map_process_result()`, the fallback, or `APPLIED_EVIDENCE_OUTCOMES` (Assumptions).
### Method
One table entry; no new function, no signature change, no new vocabulary.
### Details
- The entry is read only when the caller records the code, which is the call boundary (plan row 3), so this row alone changes no behavior until procedure 03 reports the code.
- The existing assertion that a code outside the table falls back to the kind row keeps passing: it uses `timeout`, which is not a `CODE_OUTCOME` entry.
### Companion test files
- `tests/mcp_servers/shell/test_shell_outcome_mapping.py` (Plan row 16)
  - Procedure: add `test_the_refusal_code_resolves_through_the_table` (new) next to `test_the_caller_recorded_code_is_read_before_the_table` (`tests/mcp_servers/shell/test_shell_outcome_mapping.py:108-118`), asserting that a caller-recorded `AUDIT_UNAVAILABLE` on a `confirmed_exit` record reports `APPLIED_AUDIT_FAILED`: the kind row would report `applied`, so the assertion shows the table entry wins (REQ-006, AC-8). Assert the code through the constant, not a literal spelling (REQ-009).
  - Validation: `uv run pytest tests/mcp_servers/shell/test_shell_outcome_mapping.py -q`.

## Compatibility considerations
- `test_the_code_a_caller_records_outside_the_table_falls_back_to_the_kind` (`tests/mcp_servers/shell/test_shell_outcome_mapping.py:119-131`) must keep passing unchanged: its code is outside the table.
- The endpoint and emission tests that assert the audit-failure response (plan rows 3 and 5) read the value this entry decides, so this row runs before them.
- No assertion pins the number of `CODE_OUTCOME` entries, so the entry is additive.

## Security considerations
- The table decides the terminal state from a code name, never from message text, so no exception text or secret enters the outcome (AC-5, REQ-011).

## Rollback considerations
N/A: remove the table entry and the assertion case; the refusal response then carries the kind row's outcome, which is the state before the owner decision.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_outcome_mapping.py tests/mcp_servers/shell/test_shell_outcome_mapping.py`, `uv run mypy --no-namespace-packages scripts/` (the CI invocation).
- `uv run pytest tests/mcp_servers/shell/test_shell_outcome_mapping.py -q`.
- `uv run lint-imports` (10 kept contracts): no new import direction.
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `AUDIT_UNAVAILABLE` is a `CODE_OUTCOME` entry that resolves to `APPLIED_AUDIT_FAILED` through the table, the new assertion names the requirement ID, and the fallback assertion still passes (REQ-006, REQ-008, AC-8).

## Out of Scope
- The call boundary that records the code (plan row 3, procedure 03).
- The vocabulary membership in the shared union and the shell subset (plan rows 1 and 13).
- The documentation statement of the failure outcome (plan row 11).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 2026-12-09 | CODE_OUTCOME gained the AUDIT_UNAVAILABLE entry and the constant import, and the comment names both conditions. Rows 15 and 16 were added to the frozen table on 2026-12-09 by the owner decision recorded in the Plan Blocker Log, so the refusal response carries the outcome the table decides rather than a value the handler decides. |
| 2 | Add or update tests per Validation plan | Completed | — | 2026-12-09 | Companion row 16: test_the_refusal_code_resolves_through_the_table added next to the caller-recorded-code case; the file reports 20 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 2026-12-09 | ruff format, ruff check, mypy, bandit -ll, radon grade A, lint-imports (10 kept) and the validation gates pass, and detect_stale_references reports the document not stale. The coverage gate runs once at batch close per the plan-batch rule. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | 2026-12-09 | N/A - no docs/00_index.md task-scope row for the outcome mapping module; the statement of the failure outcome is plan row 11, which runs as its own procedure. |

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
- **Source issue**: `issues/20261202-145117_shellmcp003_shell-audit-writer-events.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-091718_shellmcp003_shell-audit-writer-events.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-101901
- **Related target files**: `scripts/mcp_servers/shell/shell_outcome_mapping.py`, `tests/mcp_servers/shell/test_shell_outcome_mapping.py`
