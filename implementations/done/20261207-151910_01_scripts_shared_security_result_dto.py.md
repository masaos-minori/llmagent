## Goal
Add the reason codes this Plan's shell denials emit to the closed `SECURITY_REASON_CODES` vocabulary (REQ-004), so each denial has a machine-readable code from the single authoritative set.

## Scope
**Release unit**: fail-closed posture set
Constant additions only; no existing constant, value, or order changes.

## Assumptions
- The codes correspond to the denials this Plan defines: empty or oversized vector, NUL and control characters, unsupported token form, missing argument-contract entry, unvalidated CWD, unappliable execution identity, unknown configuration key (REQ-002, REQ-003, REQ-007, REQ-008, REQ-009). The Plan does not fix the names, so the implementing step names them in this file's convention.
- Naming convention taken from `scripts/shared/security/result_dto.py:16-45`: `REASON_<NAME>` constant with a lowercase snake-case value.
- Names fixed at implementation (verified 2026-12-07 against the source, 30 codes present, none of these emitted yet): `REASON_VECTOR_INVALID` (empty or oversized vector), `REASON_NULL_OR_CONTROL_CHARACTER`, `REASON_TOKEN_FORM_UNSUPPORTED`, `REASON_CONTRACT_ENTRY_MISSING`, `REASON_CWD_NOT_VALIDATED`, `REASON_IDENTITY_NOT_APPLIED`, `REASON_UNKNOWN_KEY`. `REASON_UNKNOWN_KEY` matches `RULE_UNKNOWN_KEY.name` in `scripts/shared/config_field_types.py:54`.
- The response field that carries a per-request code belongs to `shellmcp002` (Plan Unknown `UNK-01`); this row adds codes only, not a carrier.
- Plan-level gate recorded in the Notes cells: this Plan proceeds by owner decision although `tools/compute_plan_dependency_order.py` reports it gated behind `issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md`.

## Design decisions
- Extend the shared set instead of creating a shell-private vocabulary: the closed set is the only place a server may emit a code (REQ-004).
- Existing codes keep their values and order; additions are appended inside `SECURITY_REASON_CODES` (`scripts/shared/security/result_dto.py:47-80`), grouped after the existing shell-related codes.

## Alternatives considered
N/A: a shell-local code list would break `tests/shared/test_security_result_dto.py` and the Agent posture validator that reads the shared set.

## Implementation
### Target file
`scripts/shared/security/result_dto.py`
### Procedure
1. Confirm the current set size before editing (`rg -c "^REASON_" scripts/shared/security/result_dto.py` = 30) so the companion test's pinned count is updated to the new total.
2. Add one `REASON_*` constant per denial this Plan emits, grouped after the existing shell-related codes (`REASON_SANDBOX_BACKEND_UNSUPPORTED`, `REASON_ALLOWED_DIR_INVALID`).
3. Do not change `REASON_OK` or any existing constant.

### Method
Constant additions only; the module has no logic to change. Run `uv run ruff check` and `uv run mypy` on the file afterwards.

### Details
- The existing block is a flat list of module-level constants (`scripts/shared/security/result_dto.py:16-45`); `assert_non_secret` and `SecurityCheckResult` consume the values, so a new value must not contain a command, path, or secret-shaped text.
- `scripts/mcp_servers/shell/shell_service_static_helpers.py` already maps codes to failure text through `_SANDBOX_BACKEND_MESSAGES` (`scripts/mcp_servers/shell/shell_service_static_helpers.py:60-65`); the new codes are emitted by the rows that implement the denials, not by this file.

### Companion test files
- `tests/shared/test_security_result_dto.py`
  - Procedure: update the pinned size assertion at `tests/shared/test_security_result_dto.py:80` to the new total and add the new codes to the parametrized vocabulary check.
  - Validation: `uv run pytest tests/shared/test_security_result_dto.py -q`.

## Compatibility considerations
- The pinned count `assert len(SECURITY_REASON_CODES) == 30` is the guard on the vocabulary; every consumer of the set (`tests/shared/test_security_posture_contract.py`, `tests/mcp_servers/shell/test_shell_security_validation.py`) reads it by name, so additions are additive.
- `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` enumerates the codes in a separate row of this Plan (row 29).

## Security considerations
- Code values are non-secret identifiers; the failure text is built by the emitting module and must not name an allowlist entry, matching the existing comment at `scripts/mcp_servers/shell/shell_service_static_helpers.py:58-60`.

## Rollback considerations
N/A: revert the commit (constant additions only).

## Validation plan
- `uv run ruff check scripts/shared/security/result_dto.py`, `uv run mypy scripts/shared/security/result_dto.py`, `uv run bandit -ll scripts/shared/security/result_dto.py`.
- `uv run pytest tests/shared/test_security_result_dto.py -q`.
- `uv run python tools/check_test_taxonomy.py` for the companion test change, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The set contains the codes for every denial this Plan emits and no existing code changed (REQ-004, AC-10).
- The pinned vocabulary test passes with the new count.

## Out of Scope
- Defining the response field that carries a per-request code (`shellmcp002`, Plan Assumptions).
- Enumerating the codes in `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` (row 29 of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed; this file is not in that Plan's inventory. Verified against current source; codes added, pinned count updated, targeted tests and gates pass; full suite and diff-cover run at batch end. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Verified against current source; codes added, pinned count updated, targeted tests and gates pass; full suite and diff-cover run at batch end. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Verified against current source; codes added, pinned count updated, targeted tests and gates pass; full suite and diff-cover run at batch end. |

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
- **Requirement ID**: REQ-004 (denials carry a code from the shared closed vocabulary)
- **Source issue**: `issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151910
- **Related target files**: `scripts/shared/security/result_dto.py`, `tests/shared/test_security_result_dto.py`
