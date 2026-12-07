## Goal
Declare this Plan's shell check ids in the required check set, so the startup flow, the published posture, and the Agent validator compare against the same contract (REQ-009, REQ-010).

## Scope
**Release unit**: fail-closed posture set
One shared constant, the contract every server's posture flow and the Agent validator read. Companion: the mirrored check-id test.

## Assumptions
- The check ids this Plan adds are the four startup checks named in row 4: contract coverage, CWD policy, execution identity, and the aligned backend set. The ids must match the strings the startup flow emits, so both are written in the same phase.
- Order matters: `REQUIRED_CHECK_IDS` is documented as the order the startup flow emits (`scripts/shared/security/posture_contract.py:35-42`), so new ids are appended after the existing four shell ids.
- Extra checks are allowed by the contract, so this row does not remove anything.
- The Plan-level gate recorded in the Notes cells.

## Design decisions
- The ids are added to `REQUIRED_CHECK_IDS["shell"]` only; the common set is untouched, which keeps the other servers' required sets unchanged.

## Alternatives considered
- Declare the new checks as optional extra checks: rejected, because AC-8 requires startup to fail on allowlist-contract drift, and a check that is not required can be skipped by the validator.

## Implementation
### Target file
`scripts/shared/security/posture_contract.py`
### Procedure
1. Append the four new shell ids to `REQUIRED_CHECK_IDS["shell"]` after `server.command_allowlist` (`scripts/shared/security/posture_contract.py:35-42`).
2. Use the same id literals the startup flow emits in `scripts/mcp_servers/shell/shell_service_static_helpers.py` (row 4); do not introduce a second naming path.

### Method
Constant extension only; no logic in this module changes.

### Details
- The module publishes the authoritative contract version through `scripts/shared/security/result_dto.py` (`scripts/shared/security/posture_contract.py:19`), and `assert_non_secret` guards the result values; the new ids carry no secret.
- The pinned mirror is `tests/shared/test_security_posture_contract.py:351`.
- Executed 2026-12-08: the four ids are appended after the existing four shell ids, using the literals row 4 declares (`server.path_composition`, `server.cwd_policy`, `server.allowlist_contract_coverage`, `server.execution_identity`), and the mirror assertion passes; `tests/shared/test_security_posture_contract.py` (60 tests) and `tests/shared/test_security_startup_flow.py` pass.
- `registry/manifests/health_contracts.yaml` is generated output, so it was reconciled through `uv run python tools/generate_reference_table.py --manifests` rather than hand-edited; `--check` reports no drift.

### Companion test files
- `tests/shared/test_security_posture_contract.py`
  - Procedure: add the new ids to the mirrored `SERVER_CHECK_IDS` for shell so `assert REQUIRED_CHECK_IDS[server_key] == COMMON_CHECK_IDS + SERVER_CHECK_IDS[server_key]` (`tests/shared/test_security_posture_contract.py:351`) still holds, and assert the emitted order.
  - Validation: `uv run pytest tests/shared/test_security_posture_contract.py -q`.

## Compatibility considerations
- Consumers of `REQUIRED_CHECK_IDS` are `scripts/mcp_servers/shell/shell_server.py` (row 6), `tests/shared/test_security_posture_contract.py` (row 13), `tests/shared/test_security_startup_flow.py`, `tests/agent/test_mcp_health_posture.py`, `tests/agent/services/test_posture_validator.py`, and `tests/mcp_servers/shell/test_shell_security_validation.py` (row 19). The last three are `not affected`: the startup-flow test asserts only the first three ids, and the two Agent tests iterate the mapping without pinning its contents (Plan Design, consumer scan).
- The shared module is 8,806 B, below the size gate; the change is read by every server's posture flow, which is why the blast radius is High.

## Security considerations
- A check that is not declared cannot be enforced by the Agent validator, so the declaration is what makes the startup failure observable (REQ-010, AC-6, AC-8).

## Rollback considerations
- The ids cannot be rolled back without the startup checks that emit them (row 4) and the pins in rows 13, 19, 20; the release unit covers them.
- Otherwise N/A: revert the commit.

## Validation plan
- `uv run ruff check scripts/shared/security/posture_contract.py`, `uv run mypy scripts/shared/security/posture_contract.py`.
- `uv run pytest tests/shared/test_security_posture_contract.py tests/shared/test_security_startup_flow.py -q`.
- `uv run python tools/generate_reference_table.py --check` (the module is under a generated-reference domain), then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `REQUIRED_CHECK_IDS["shell"]` contains the checks this Plan introduces, in the order the startup flow emits them (REQ-010, AC-6).
- The mirrored test and the startup-flow validation pass with the new ids (AC-8).

## Out of Scope
- Emitting the checks in the shell startup flow (row 4) and the health-reason documentation (row 29).
- Other servers' required check sets.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: four ids appended in the emission order and the pinned mirror passes; health_contracts.yaml reconciled through generate_reference_table.py --manifests; full suite and diff-cover pass. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: four ids appended in the emission order and the pinned mirror passes; health_contracts.yaml reconciled through generate_reference_table.py --manifests; full suite and diff-cover pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: four ids appended in the emission order and the pinned mirror passes; health_contracts.yaml reconciled through generate_reference_table.py --manifests; full suite and diff-cover pass. |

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
- **Requirement ID**: REQ-010 (the required check set is the contract the startup flow emits and the Agent validator compares), REQ-009 (the aligned value contracts behind the new checks)
- **Source issue**: `issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151910
- **Related target files**: `scripts/shared/security/posture_contract.py`, `tests/shared/test_security_posture_contract.py`
