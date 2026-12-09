## Goal
Register the shell execution codes in the single code vocabulary and make the audit registry derive from it, so the shell subset module and the transport parser validate against the same source (REQ-009, REQ-010).

## Scope
**Release unit**: Outcome vocabulary and mapping
One shared code vocabulary plus one shared registry. The vocabulary source is the new `scripts/shared/error_codes.py` (Plan amendment row 35, covered by this procedure); `scripts/audit_store/events.py` derives `ERROR_CODES` from it. Only the missing codes are added; the codes the shell reuses are already members. The companion test `tests/shared/test_error_codes.py` (amendment row 36) is this row's test.

## Assumptions
- Four of the Plan's fifteen shell codes are already registry members: `idempotency_key_required` (`scripts/audit_store/events.py:81`), `dedup_store_error` (`:71`), `timeout` (`:92`), `unexpected_error` (`:96`). The eleven that must be added are `command_not_allowed` (new), `argument_shape_not_allowed` (new), `cwd_not_allowed` (new), `environment_not_allowed` (new), `sandbox_unavailable` (new), `execution_user_unavailable` (new), `termination_unconfirmed`, `resource_limit_exceeded` (new), `spawn_failed` (new), `nonzero_exit` (new), `audit_persist_failed` (new). The added values land in the shared source created by this row, because `ERROR_CODES` becomes a derived reference.
- `validate_event()` refuses a code outside the registry (`scripts/audit_store/events.py:263`, check at `:272`), so a server set must stay a subset; that is the architectural reason the registry is edited before the shell module is created.
- `shared` is the lowest layer, so it cannot import `audit_store` (`skills/DESIGN.md` Import layer contract); contract `audit-store-is-leaf` in `.importlinter:72-81` also forbids `audit_store → mcp_servers`, so the registry cannot derive from a shell module. Both facts are why the source is a new `shared` module and the registry derives from it (Plan UNK-05, amendment row 35).
- `CONTROL_ERROR_CODES` (`scripts/shared/mcp_call_state_contract.py:34`) is closed to the control API and does not carry domain codes, so nothing changes there (Plan Reference Files).
- Overlap with `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md` on this file is judged compatible: that Plan established the registry read points, and this row adds values only.

## Design decisions
- Codes are added as plain members in the alphabetical block that the closed set now lives in (`scripts/shared/error_codes.py`, plan amendment row 35), with no new comment block: the shell's own membership is stated once, in the subset module created by row 3. `scripts/audit_store/events.py` keeps only the derived reference, so the eleven names are not written there.
- The comment that records which consumers registered `timeout` (`scripts/audit_store/events.py:89-90` before the amendment) travels with the set to `scripts/shared/error_codes.py` (row 35 step 6), so no origin comment remains in `scripts/audit_store/events.py`. It names the code's origin, not a server set.

## Alternatives considered
- Keep the shell codes only in the shell module: rejected, because the transport parser and the audit validator read the registry, and a shell code outside it becomes a protocol error (`scripts/shared/http_transport.py:153-156` style refusal).
- Reuse `denied` (`scripts/audit_store/events.py:72`) for every shell refusal: rejected, because REQ-009 names the per-condition codes, and the reason-code vocabulary in `scripts/shared/security/result_dto.py` stays a separate posture vocabulary that is not merged with the execution codes (Plan Assumptions).

## Implementation
### Target file
`scripts/audit_store/events.py`
### Procedure
1. Add the eleven missing codes to the closed set in the order the set already uses, in `scripts/shared/error_codes.py` (the source `ERROR_CODES` at `scripts/audit_store/events.py:63-101` is derived from, per plan amendment row 35). `scripts/audit_store/events.py` imports the set and keeps the derived reference plus a comment naming the source.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-150500 | 20261208-152000 | Step 3b: ERROR_CODES at scripts/audit_store/events.py:64-102 is derived from scripts/shared/error_codes.py (plan amendment row 35), so this row imports the shared source instead of defining the set; OUTCOMES at scripts/audit_store/events.py:54, validate_event() at scripts/audit_store/events.py:263 with the outcome check at scripts/audit_store/events.py:270-271 and the error_code check at scripts/audit_store/events.py:272, and WRITE_OUTCOME_VALUES at scripts/audit_store/events.py:32 and scripts/audit_store/events.py:58. Runs after row 35. Citation check: the three names cited at scripts/audit_store/events.py:29 (DETAILS_ALLOW_LIST, error_code, details_json) are terms in that line's prose, not definitions on it, so the drift findings are false positives and the citation names the paragraph. Source plan keeps the pre-archive path convention. Step 3b corrections written into this document: Procedure step 1 and Design decisions were rewritten, because under amendment row 35 the eleven names are added in scripts/shared/error_codes.py and events.py keeps only the derived reference, and the timeout origin comment moves with the set, so no origin comment remains in events.py. Implemented: events.py imports ERROR_CODES from shared as SHARED_ERROR_CODES and binds ERROR_CODES to it with a comment naming the shared source; the four reused codes are unchanged; no value changed for any existing member, so no consumer is affected. The module docstring now names the shared source for error_code values, so the single-source statement is visible at the registry. |
| 2 | Add or update tests per Validation plan | Completed | 20261208-160532 | 20261208-152000 | No test edit for this row: tests/audit_store/test_events.py iterates the live set (lines 49-51), which now covers the eleven codes, and the derivation pin lives in tests/shared/test_error_codes.py (amendment row 36, written by procedure 35). 25 tests pass unchanged. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-160532 | 20261208-152000 | ruff format --check and ruff check pass on events.py; mypy with the CI invocation reports 719 source files clean; lint-imports 10 kept 0 broken (audit_store -> shared is the direction contract audit-store-is-leaf allows); bandit reports 0 findings; check_module_size, check_docstrings, check_test_taxonomy, and run_validation_gates pass. Full suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is row 30 of the Plan; the event contract itself is unchanged, so docs/41_db/db_10_audit_store.md is not edited. |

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
