## Goal
Register the shell execution codes in the single code registry so the shell's subset module can be validated against it (REQ-009).

## Scope
**Release unit**: Outcome vocabulary and mapping
One shared registry. Only the missing codes are added; the codes the shell reuses are already members.

## Assumptions
- Four of the Plan's fifteen shell codes are already registry members: `idempotency_key_required` (`scripts/audit_store/events.py:80`), `dedup_store_error` (`:70`), `timeout` (`:91`), `unexpected_error` (`:95`). The eleven that must be added are `command_not_allowed` (new), `argument_shape_not_allowed` (new), `cwd_not_allowed` (new), `environment_not_allowed` (new), `sandbox_unavailable` (new), `execution_user_unavailable` (new), `termination_unconfirmed`, `resource_limit_exceeded` (new), `spawn_failed` (new), `nonzero_exit` (new), `audit_persist_failed` (new).
- `validate_event()` refuses a code outside the registry (`scripts/audit_store/events.py:266-267`), so a server set must stay a subset; that is the architectural reason the registry is edited before the shell module is created.
- `CONTROL_ERROR_CODES` (`scripts/shared/mcp_call_state_contract.py:34`) is closed to the control API and does not carry domain codes, so nothing changes there (Plan Reference Files).
- Overlap with `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md` on this file is judged compatible: that Plan established the registry read points, and this row adds values only.

## Design decisions
- Codes are added as plain registry members in the existing alphabetical block (`scripts/audit_store/events.py:64-99`), with no new comment block: the shell's own membership is stated once, in the subset module created by row 3.
- The comment at `scripts/audit_store/events.py:89-90` that records which consumers registered `timeout` stays; it names the code's origin, not a server set.

## Alternatives considered
- Keep the shell codes only in the shell module: rejected, because the transport parser and the audit validator read the registry, and a shell code outside it becomes a protocol error (`scripts/shared/http_transport.py:153-156` style refusal).
- Reuse `denied` (`scripts/audit_store/events.py:72`) for every shell refusal: rejected, because REQ-009 names the per-condition codes, and the reason-code vocabulary in `scripts/shared/security/result_dto.py` stays a separate posture vocabulary that is not merged with the execution codes (Plan Assumptions).

## Implementation
### Target file
`scripts/audit_store/events.py`
### Procedure
1. Add the eleven missing codes to `ERROR_CODES` (`scripts/audit_store/events.py:63-101`) in the existing order of the set.
2. Keep the four reused codes unchanged; the shell subset module references them without re-declaring them.

### Method
Closed-set extension in the registry module; no validation logic change, since `validate_event()` already accepts every member.

### Details
- No `DETAILS_ALLOW_LIST` change: the codes travel on `error_code`, not in `details_json` (`scripts/audit_store/events.py:29`).
- The event contract itself is unchanged, so `docs/41_db/db_10_audit_store.md` is not edited (Plan Documentation Impact); the vocabulary statement is row 30.

### Companion test files
N/A: `tests/audit_store/test_events.py` is not a row of the Plan's Implementation Target Files, so it has no companion block here. The Plan records that no test edit is needed for this row because the existing test iterates the live set (tests/audit_store/test_events.py lines 49-51), which covers the eleven new codes.

## Compatibility considerations
- `tests/audit_store/test_events.py:56` pins `WRITE_OUTCOME_VALUES` against the live `WriteOutcome`, so row 1's new members are asserted by the same file without a change here.
- Every audit consumer reads the set as data; no consumer pins the member count.

## Security considerations
- A code must never carry raw exception text or secrets (`docs/91_security/security_01_architecture-and-trust-boundaries.md`); adding stable names to the registry is what keeps the reported value inside the closed vocabulary (REQ-009, AC-5).

## Rollback considerations
N/A: revert the commit; a code that is no longer a registry member is refused by `validate_event()`, so no stored record is affected.

## Validation plan
- `uv run ruff check scripts/audit_store/events.py`, `uv run mypy scripts/audit_store/events.py`.
- `uv run pytest tests/audit_store/test_events.py -q`.
- `uv run python tools/check_docstrings.py`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The eleven shell codes are registry members, the four reused codes are unchanged, and the existing iteration test passes (REQ-009, AC-5).

## Out of Scope
- The shell subset module and the exception-to-code mapping (row 3).
- The reason-code vocabulary in `scripts/shared/security/result_dto.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Four codes are already members; eleven are added. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Companion test needs no edit; validation only. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is row 30 of the Plan. |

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
- **Requirement ID**: REQ-009
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `scripts/audit_store/events.py`, `tests/audit_store/test_events.py`
