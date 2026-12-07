## Goal
Extend the published check ids and the refused-bind reason codes to the checks this Plan adds, so the health test pins the same contract the startup flow emits (REQ-010).

## Scope
**Release unit**: fail-closed posture set
Test-only row: the local check-id mirror and the bind-gate reason-code assertions.

## Assumptions
- The new ids come from `scripts/shared/security/posture_contract.py` (row 8) and are emitted by `validate_shell_security` (row 4); this row pins them, it does not define them.
- `_SHELL_CHECK_IDS` here is a local 4-id tuple (`tests/mcp_servers/shell/test_shell_health_posture.py:24`) that mirrors the contract; it must stay a subset of the published ids (`test_published_check_ids_cover_shell_s_own_rules`, `tests/mcp_servers/shell/test_shell_health_posture.py:62`, asserted at `:67`).
- The shipped configuration is read through the module-level config load, so the assertions here depend on `config/shell_mcp_server.toml` (row 11) having no deny-everything entry.
- The Plan-level gate recorded in the Notes cells.

## Design decisions
- Add the ids by name to `_SHELL_CHECK_IDS` rather than importing `REQUIRED_CHECK_IDS`, so the test keeps asserting shell's own rule set independently of the contract module.
- The bind-gate test asserts the reason codes in the log message, which is what makes a startup failure attributable (AC-5, AC-8).

## Alternatives considered
- Assert against `REQUIRED_CHECK_IDS["shell"]` directly: rejected, because that would make the test mirror the same constant it is checking, so a wrong declaration in row 8 would pass.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_health_posture.py`
### Procedure
1. Add the four new ids to `_SHELL_CHECK_IDS` (`tests/mcp_servers/shell/test_shell_health_posture.py:24`): contract coverage, CWD policy, execution identity, and the aligned backend set, using the same literals row 8 declares.
2. In `test_gate_refuses_bind_and_logs_reason_codes` (`tests/mcp_servers/shell/test_shell_health_posture.py:137`), add the reason codes for the new checks to the asserted log message, keeping the existing `server.command_allowlist:allowlist_empty` assertion.
3. Add the assertions that the shipped config produces a validated posture with the new checks present, and that the fingerprint changes when one of the new settings changes (`tests/mcp_servers/shell/test_shell_health_posture.py:104-114`).

### Method
Test-only change; the assertions read the module-level posture built at import, so no fixture is added.

### Details
- The check ids must be namespaced (`server.*`) and unique, which `tests/shared/test_security_posture_contract.py` (row 13) enforces separately.
- The log message format is `check_id:reason_code`, so the new assertions use that shape rather than a message substring.
- Executed 2026-12-08. `_SHELL_CHECK_IDS` carries the eight ids the contract declares; `test_gate_refuses_bind_and_logs_reason_codes` keeps the `server.command_allowlist:allowlist_empty` assertion and gained the new codes, and `test_gate_refuses_bind_and_logs_the_contract_coverage_code` is a separate refused-bind case for `server.allowlist_contract_coverage:contract_entry_missing`, because the refused-bind message lists the codes of the failed checks. `test_fingerprint_changes_when_a_new_setting_changes` is the added fingerprint case, and `test_shipped_config_publishes_the_new_checks_as_passed` asserts the shipped configuration produces a validated posture with the new checks present.
- The file passes as part of the shell suite (197 tests); `tools/check_test_taxonomy.py` reports no finding.

### Companion test files
N/A: this row is itself a test-only row with no companion.

## Compatibility considerations
- Ordering: `test_shipped_config_produces_a_validated_posture` (`tests/mcp_servers/shell/test_shell_health_posture.py:69`) passes today; it fails if the contract-coverage check lands while `config/shell_mcp_server.toml` still lists `pytest` (row 11). The two rows must land in the same commit sequence.
- `tests/mcp_servers/shell/test_shell_security_validation.py` (row 19) pins the same ids through its own local tuple; both mirrors must agree.

## Security considerations
- A check that is published but not emitted, or emitted but not published, hides a startup failure from the Agent, which is the divergence AC-6 removes.

## Rollback considerations
N/A: revert the commit together with rows 4 and 8, which define the ids this test pins.

## Validation plan
- `uv run pytest tests/mcp_servers/shell/test_shell_health_posture.py -q`.
- `uv run python tools/check_test_taxonomy.py` for the module classification, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The published check ids include this Plan's shell checks, and the refused-bind log reports their reason codes (REQ-010, AC-6, AC-8).

## Out of Scope
- Declaring the ids (`scripts/shared/security/posture_contract.py`, row 8) and emitting them (`scripts/mcp_servers/shell/shell_service_static_helpers.py`, row 4).
- The dispatch payloads (`tests/mcp_servers/shell/test_shell_server_endpoints.py`, row 21).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: eight ids, the two refused-bind cases and the shipped-config case; log assertions use the check_id:reason_code shape; shell suite 197 passed; full suite and diff-cover pass. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed; this row is itself a test row. Executed 2026-12-08: eight ids, the two refused-bind cases and the shipped-config case; log assertions use the check_id:reason_code shape; shell suite 197 passed; full suite and diff-cover pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: eight ids, the two refused-bind cases and the shipped-config case; log assertions use the check_id:reason_code shape; shell suite 197 passed; full suite and diff-cover pass. |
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
- **Requirement ID**: REQ-010 (published check ids and refused-bind reason codes), REQ-014 (characterization assertions replaced by fail-closed assertions)
- **Source issue**: `issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151910
- **Related target files**: `tests/mcp_servers/shell/test_shell_health_posture.py`
