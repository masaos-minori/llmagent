## Goal
Validate the installed backend against the contract at startup and return the prerequisite results the single derivation reads, so a contract violation refuses the bind as a posture failure instead of appearing later as a runtime degradation (REQ-002, REQ-005, REQ-013, REQ-015, AC-3, AC-4).

## Scope
**Release unit**: readiness derivation

The startup gate today proves only that the binary is on `PATH`. This row adds the contract comparison — required option support, compile-time support, and the version policy — and emits the check ids plan row 3 publishes. No policy rule is decided here.

Names this row defines: `validate_sandbox_contract` (new), `_option_support_error` (new), `_version_policy_error` (new).

## Assumptions
- The fixed check order in `validate_shell_security` (`scripts/mcp_servers/shell/shell_service_static_helpers.py`) is preserved; the new results are appended at the end of the emission list, after `server.execution_identity` at the current revision (the plan pinned a four-id entry before shellmcp001's ids landed; same correction as plan row 3).
- The id literals are the strings plan row 3 publishes, so the emitter and the required inventory cannot disagree.
- The reason codes are the constants plan row 1 declares, read through `scripts/shared/security/result_dto.py`, which this module already imports (`scripts/mcp_servers/shell/shell_service_static_helpers.py`).
- Dedup readiness and Audit Writer readiness are read through their existing interfaces — `scripts/shared/mcp_dedup.py` `start_state` and `scripts/mcp_servers/health_response.py` `audit_availability_state()` — as values passed to the derivation, so this module performs no store or audit action (`REQ-013`, AC-12).
- The version-policy value is `UNK-01` Needs-Confirmation; the capability mechanism is `UNK-04`/`UNK-06`. The checks report the state, and the policy value itself is not asserted here.
- `sh` is not a readiness input: this module never referenced it, and the `sh` reference is removed by plan row 7 (REQ-003, AC-4).

## Design decisions
- Startup validation is a posture check, not an execution behavior: the comparison runs once at startup through the existing `scripts/shared/security/startup_flow` gate, and runtime degradation is reported through the capability block (plan Design, `REQ-007`).
- The existing `_sandbox_backend_error` (`scripts/mcp_servers/shell/shell_service_static_helpers.py`) stays the classification point for backend identity; the new functions extend it with option support and version policy rather than replacing it, so `init_sandbox` (line 122) keeps its fail-closed raise behavior.
- Messages name the backend value and the state, never a path, a user name, or a version value copied from the host, consistent with the message rule already in `_SANDBOX_BACKEND_MESSAGES` (lines 61-66).
- Step 3a, confirmed by the owner on 2026-12-09: a prerequisite the module cannot prove — a version policy with no value, or an option or support set it does not observe — is reported as `not_applicable`, which is neither counted as proven nor emitted as a degraded code by `derive_readiness()`. Only a real observation that fails the required set emits the state code, as a posture failure. `REASON_NOT_APPLICABLE` is the only closed-vocabulary member that names this state and has precedent in other server security modules.
- Step 3a, confirmed by the owner on 2026-12-09: the `server.sandbox_contract` predicate is the declared contract itself — the element and option sets are non-empty and the contract arguments implement the required options — with `contract_version_unsupported` as the violation code, which is the state plan row 1's table row names for this check. No host predicate is invented for it.
- Observed option, support, and version values arrive as keyword arguments from the service, because the contract module reads no configuration and no host binary; the default `None` means unobserved, so the existing call site in `scripts/mcp_servers/shell/shell_service.py` is unchanged by this row.

## Alternatives considered
- Validate the contract inside `init_sandbox()`: rejected, because `init_sandbox` raises for a policy violation, while AC-3 requires a reportable posture failure, and the module's rule is that every rule becomes a `SecurityCheckResult` (lines 135-142).
- Report a contract violation as a runtime degradation in the capability block: rejected, because `REQ-007` keeps the bind refusal and the degraded state distinct, and plan row 19 pins that distinction.
- Add a new check id for the contract in this module only: rejected, because the required inventory is owned by `scripts/shared/security/posture_contract.py` (plan row 3).

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_service_static_helpers.py`
### Procedure
1. Define `_option_support_error` (new) returning the code for a required option or support-set element the installed backend does not provide (`scripts/shared/security/result_dto.py` constants from plan row 1).
2. Define `_version_policy_error` (new) returning the code when the installed version is below the declared policy, reading the version value from the service as an argument rather than looking it up here (`UNK-01`).
3. Define `validate_sandbox_contract` (new) taking the backend, the contract constants from plan row 4, and the observed option and support set, and returning the results for `server.sandbox_contract`, `server.sandbox_option_support`, `server.sandbox_version_policy`, and `server.capability_support`.
4. Append those results to the list `validate_shell_security` returns (`scripts/mcp_servers/shell/shell_service_static_helpers.py`) without reordering the existing four.
5. Pass the dedup and Audit Writer readiness values through to `derive_readiness()` (plan row 2) unchanged, so the prerequisite set the derivation reads includes them (`REQ-013`).

### Method
Constant reads and one comparison per state; no process creation, no `setrlimit`, no audit append, no dedup acquisition, no configuration read, no host-binary lookup beyond the existing `shutil.which` at line 74.

### Details
- The existing `_resource_limits_error` (lines 100-107) continues to prove the limit constants; the code for a limit that cannot be applied at runtime is plan row 2's `limits_not_appliable` and is reported by the runtime path, not by this constant check.
- `tests/mcp_servers/shell/test_shell_security_validation.py:69` patches `mcp_servers.shell.shell_service_static_helpers.shutil.which`; the present and absent pins must keep passing (AC-3).
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: the startup option-support and version-policy cases are plan row 17 and carry their own document; this row writes no test.

## Compatibility considerations
- Consumers of the check results: `scripts/shared/security/startup_flow` gate and the plan row 2 derivation; the pinned inventory tests are plan rows 19 and 22.
- `scripts/shared/protocols/shell.py` `ShellPolicy` is the typed result the startup validation consumes; its accepted backend set is owned by shellmcp001 and is not re-decided (REQ-015).
- `scripts/mcp_servers/shell/shell_service.py` calls this module at service init; the row adds no new call site for a store or an audit client.

## Security considerations
- A backend that cannot be proven safe must not bind: `init_sandbox` returns no backend value without being proven safe (lines 116-122), and the new checks extend that proof to the contract rather than weakening it.
- Check messages carry the backend name and the state only, so a posture report cannot expose a path or a username (AC-5).

## Rollback considerations
N/A: revert the commit; the new checks have no consumer outside plan rows 3, 8, and the pinned tests.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_service_static_helpers.py`, `uv run mypy scripts/mcp_servers/shell/shell_service_static_helpers.py`, `uv run bandit -r scripts/mcp_servers/shell/shell_service_static_helpers.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_security_validation.py -q` (plan Validation plan).
- `uv run lint-imports`, `uv run python tools/check_module_size.py`, `uv run radon cc scripts/mcp_servers/shell -s -n C`.

## Completion criteria
- Startup refuses to bind when the installed backend does not satisfy the required option and support set, and the refusal is reported as a posture failure, not as a runtime degradation (AC-3).
- The prerequisite results the derivation reads include CWD policy, execution identity, contract coverage, executable resolution, resource limits, dedup readiness, and Audit Writer readiness, with `sh` absent (AC-4).
- No policy rule owned by shellmcp001 is re-decided (AC-13).

## Out of Scope
- The contract constants themselves (plan row 4) and the published check ids (plan row 3).
- The readiness derivation and its consumers (plan rows 2, 8, 9, 10, 11, 12, 13).
- The CWD, identity, environment, and allowlist policy owned by the frozen shellmcp001 Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Version-policy comparison cannot return a value until `UNK-01` is confirmed. Files: scripts/mcp_servers/shell/shell_service_static_helpers.py. Owner decisions recorded in Design decisions: unprovable prerequisite states report not_applicable (never counted proven), sandbox_contract predicate is contract self-consistency with contract_version_unsupported. Version comparison cannot decide while MIN_SUPPORTED_VERSION has no value. Append point corrected to the end of the emission order. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Tests are plan row 17; this row writes no test. N/A: no test change; the startup cases are plan row 17, which also updates the local inventory mirror per the recorded decision. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Readiness-derivation unit; validation runs with plan rows 17 and 19. ; allowed red state: 4 pins in tests/mcp_servers/shell/test_shell_security_validation.py (inventory mirror x2, length pin, all-checks-ok pin updated by plan row 17). Targeted run: 35 passed, 4 failed. Validators: ruff format/check pass, mypy pass, bandit 0, lint-imports 10 kept/0 broken, check_module_size pass, radon max C (resolve_executable, pre-existing), run_validation_gates pass except detect_stale_references on plan row 4's document (new_target_exists, resolved at batch close where archived procedures are not checked). End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Option set and version policy are stated by plan row 29. N/A: no documentation row matched this procedure's scope; the option set and version policy are stated by plan row 29. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | `UNK-01` Needs-Confirmation: no minimum version value exists in the repository, so `_version_policy_error` (new) can report only the state, and the startup comparison cannot be validated until the owner confirms the policy. | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-002, REQ-005, REQ-013, REQ-015
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `scripts/mcp_servers/shell/shell_service_static_helpers.py`
