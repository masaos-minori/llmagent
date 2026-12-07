## Goal
Extend the pinned shell check set and the emitted-result count so this Plan's new startup checks are asserted, including the failure cases they report (REQ-003, REQ-005, REQ-007, REQ-008, REQ-009, REQ-010).

## Scope
**Release unit**: fail-closed posture set
One test file, reached through row 4's helpers. This row was generated as its own document because the plan lists two test rows for row 4, and this one carries its own design decisions (the mirror of the check set and the failure-case coverage).

## Assumptions
- The ids asserted here are the literals `scripts/shared/security/posture_contract.py` declares (row 8) and `validate_shell_security` emits (row 4); the test does not name them independently of that source.
- `SHELL_SERVER_CHECK_IDS` is a local tuple (`tests/mcp_servers/shell/test_shell_security_validation.py:29-32`) and `len(results) == len(SHELL_SERVER_CHECK_IDS)` is asserted at `:107`; both change together, so the count assertion must be updated in the same edit.
- The fixed emission order is the order `REQUIRED_CHECK_IDS["shell"]` documents, so new ids are appended, not inserted.
- The Plan-level gate recorded in the Notes cells.

## Design decisions
- Keep the local mirror rather than importing `REQUIRED_CHECK_IDS`, so a wrong declaration in row 8 is caught by this test instead of being mirrored by it.
- Assert the failure status and reason code for each new check, not only the id presence, since AC-8 requires startup to fail on allowlist-contract drift.

## Alternatives considered
- Assert only that the emitted ids are a superset: rejected, because the pinned count is what detects a check that is declared but not emitted.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_security_validation.py`
### Procedure
1. Append the four new ids to `SHELL_SERVER_CHECK_IDS` (`tests/mcp_servers/shell/test_shell_security_validation.py:29-32`) in the order the startup flow emits them.
2. Add cases for the three failure conditions this Plan adds: an allowlist entry with no contract entry, an invalid or absent CWD policy, and an execution identity that cannot be applied or is root.
3. Assert the aligned backend set through the policy construction, so `ShellPolicy` and the service report the same accepted set (REQ-009, AC-6).
4. Keep `len(results) == len(SHELL_SERVER_CHECK_IDS)` in sync with the appended ids (`tests/mcp_servers/shell/test_shell_security_validation.py:107`).

### Method
Test-only change in one file; the existing fixture and helper style are reused, no new fixture.

### Details
- The messages the checks carry must not name an allowlist entry, which the existing assertion style already covers (`tests/mcp_servers/shell/test_shell_security_validation.py` asserts message text against the reason-code mapping).
- If a `patch()` is added for the new identity or CWD checks, `tools/check_mock_patch_targets.py` must pass for it.
- Executed 2026-12-08. `SHELL_SERVER_CHECK_IDS` carries eight ids in the declared emission order and the pinned count assertion is in sync with it; new cases cover the non-positive resource-limit constant, an empty search path, a CWD policy with no allowed directory, an allowlist entry with no contract entry, a root identity, and an unresolvable identity, and the aligned backend set is asserted through the policy construction.
- The messages the new checks carry count entries and name none, which the existing message-style assertion covers. The file passes as part of the shell suite (197 tests); `tools/check_mock_patch_targets.py` reports no finding.

### Companion test files
N/A: this row is itself a test-only row with no companion.

## Compatibility considerations
- `tests/shared/test_security_posture_contract.py` (row 13) pins the same ids as the contract plus common set; the two mirrors must agree.
- `tests/mcp_servers/shell/test_shell_health_posture.py` (row 20) pins the published ids; it is a separate row with its own document.

## Security considerations
- The pinned count is what turns a declared-but-not-emitted check into a test failure, so the count assertion is the guard for AC-8.

## Rollback considerations
N/A: revert the commit together with rows 4 and 8, which define the checks this test asserts.

## Validation plan
- `uv run pytest tests/mcp_servers/shell/test_shell_security_validation.py -q`.
- `uv run python tools/check_mock_patch_targets.py` for any new patch, `uv run python tools/check_test_taxonomy.py`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The pinned check set includes this Plan's shell checks in the emitted order, and each new failure condition is asserted with its reason code (REQ-003, REQ-005, REQ-007, REQ-008, REQ-009, REQ-010, AC-6, AC-8).

## Out of Scope
- Declaring the ids (row 8) and emitting them (row 4).
- The published check ids in the health test (row 20).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: eight ids in the declared emission order with the pinned count in sync, new cases for the non-positive constant, empty search path, missing boundary, uncovered entry, root identity, and unresolvable identity; shell suite 197 passed; full suite and diff-cover pass. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed; this row is itself a test row. Executed 2026-12-08: eight ids in the declared emission order with the pinned count in sync, new cases for the non-positive constant, empty search path, missing boundary, uncovered entry, root identity, and unresolvable identity; shell suite 197 passed; full suite and diff-cover pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: eight ids in the declared emission order with the pinned count in sync, new cases for the non-positive constant, empty search path, missing boundary, uncovered entry, root identity, and unresolvable identity; shell suite 197 passed; full suite and diff-cover pass. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - documentation is out of scope for this row (rows 25-29 own it). |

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
- **Requirement ID**: REQ-003, REQ-005, REQ-007, REQ-008, REQ-009, REQ-010 (the startup checks and the aligned backend set pinned here)
- **Source issue**: `issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151910
- **Related target files**: `tests/mcp_servers/shell/test_shell_security_validation.py`
