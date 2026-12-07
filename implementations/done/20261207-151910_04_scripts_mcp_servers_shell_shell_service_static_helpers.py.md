## Goal
Make the shell execution helpers fail closed: `PATH` stays server-owned, loader and interpreter injection variables are removed, identity application is ordered and complete, the executable is resolved to a validated absolute path, and the startup checks this Plan requires are declared (REQ-003, REQ-005, REQ-006, REQ-008).

## Scope
**Release unit**: fail-closed posture set
One module: environment construction, pre-exec identity application, executable resolution, and the startup-check builder. Companions: the environment test and the startup-validation test.

## Assumptions
- The symlink rule and the duplicate-basename rule are Plan Unknown `UNK-04`; this row implements whichever rule the canonical contract document (row 25) states, so the two must be written in the same cycle and no rule is invented here.
- The reason codes for the denials this row emits come from row 1.
- `make_preexec` keeps its current responsibility boundary (resource limits and identity), and no `ShellPolicy` field is added.
- Plan-level gate recorded in the Notes cells.

## Design decisions
- Resolution happens once, at the helper boundary, and returns the validated absolute path that the service spawns, so the authorized binary equals the spawned binary (REQ-005, AC-3).
- Identity failure is a startup failure, not a warning, and root is prohibited as the execution identity (REQ-008, AC-5).
- Loader-variable protection is source-independent: the variables are removed whatever their source, including a request environment (REQ-006).

## Alternatives considered
- Keep `env.update(req_env)` after setting `PATH` and validate the override instead: rejected, because a request-controlled `PATH` changes which binary the resolver picks (REQ-006, AC-3).
- Add a separate resolver module: rejected, because `rules/coding.md`'s module-addition convention and the existing helper boundary keep resolution in this module, and the file is 10,677 B, well under the 32,768 B gate.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_service_static_helpers.py`
### Procedure
1. In `build_command_env`, set `PATH` from the server value and keep it server-owned: merge the caller environment first, then apply the server `PATH`, or reject a caller `PATH` key outright (`scripts/mcp_servers/shell/shell_service_static_helpers.py:281-282`).
2. Extend the secret-segment protection to the loader and interpreter variables named by REQ-006 (`LD_PRELOAD`, `LD_LIBRARY_PATH`, `PYTHONPATH`, and the platform equivalents), so removal does not depend on the source of the key (the existing `_SECRET_ENV_SEGMENTS` at `scripts/mcp_servers/shell/shell_service_static_helpers.py:52-54` is the pattern to extend, not a list to parse).
3. Define the group and GID/UID application order in `make_preexec`: supplementary groups first, then GID, then UID, at `scripts/mcp_servers/shell/shell_service_static_helpers.py:240-242`.
4. Add the executable resolver: search only the server-controlled `shell_path`, require an executable regular file, apply the declared symlink, relative, absolute, and duplicate-basename rules, and return the validated absolute path.
5. Add the startup checks for contract coverage (allowlist entry without a contract entry), CWD policy, execution identity, and the aligned backend set to `validate_shell_security` (`scripts/mcp_servers/shell/shell_service_static_helpers.py:135-175`), keeping the fixed check order, and set `LD_*` and `LC_*` child variables consistently with the final identity.

### Method
Helper-level changes inside the existing function boundaries; the check ids are declared by row 8, and the service consumes the result (row 5). No new module.

### Details
- New symbols this document creates: `resolve_executable` (new) and `validate_execution_identity` (new); the startup-check builder appends results for the ids declared in `scripts/shared/security/posture_contract.py` (row 8), and the emitted count is pinned by the companion test.
- The check order in `validate_shell_security` is fixed today (`scripts/mcp_servers/shell/shell_service_static_helpers.py:135-175`), so new checks are appended at the end and the order documented in `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` (row 27) must match.
- The deny-all posture already fails on an empty allowlist (`scripts/mcp_servers/shell/shell_service_static_helpers.py:160-164`); the new contract-coverage check is added next to it, not merged into it.
- `set_resource_limits` and `make_preexec` keep their existing behavior for resource limits and identity, which the companion test asserts; no module split is needed for the added checks (10,677 B against the 32,768 B gate).
- Executed 2026-12-08. The cited evidence lines match the file as it was before the change (`git show HEAD`): `_SECRET_ENV_SEGMENTS` 52-54, `make_preexec` 240-242, `build_command_env` 281-282, `validate_shell_security` 135-175.
- Fixed at implementation: the loader set is `_LOADER_ENV_KEYS` (`LD_PRELOAD`, `LD_LIBRARY_PATH`, `LD_AUDIT`, `PYTHONPATH`, `PYTHONSTARTUP`, `DYLD_PRELOAD`, `DYLD_LIBRARY_PATH`) matched by name through `is_loader_env_key()`; `build_command_env` takes a keyword-only `identity_vars` applied before `PATH`; `make_preexec` takes `groups`, applied before GID then UID.
- New symbols as named here: `resolve_executable()` and `validate_execution_identity()`. The four check ids are module constants appended after the existing four: `CHECK_ID_PATH_COMPOSITION`, `CHECK_ID_CWD_POLICY`, `CHECK_ID_ALLOWLIST_CONTRACT`, `CHECK_ID_EXECUTION_IDENTITY`. The two names this document first wrote as constants are not check ids: the cwd check reports the reason code cwd_not_validated and the identity check reports identity_not_applied.
- `UNK-04` resolved as row 25 states: a symlinked candidate is refused with `symlink_escape`, and a base name found in more than one search directory is refused with `duplicate_basename`.
- Supplementary groups (owner decision 2026-12-07): a switched identity starts with no groups, an inherited identity keeps the server's groups. `scripts/mcp_servers/shell/subprocess_runner.py` carries the resolved groups to `make_preexec`, so it is a derived change outside the Plan's Target Files; the Plan Reference File's "no change is required" reading held only before group application was defined.
- Companion `tests/mcp_servers/shell/test_shell_command_env.py` (31 tests) passes, including the `PATH` immutability assertion and the loader-variable cases for each source; `tools/check_mock_patch_targets.py` reports no finding.

### Companion test files
- `tests/mcp_servers/shell/test_shell_command_env.py`
  - Procedure: replace `TestBuildCommandEnv.test_req_env_can_still_override_path` (`tests/mcp_servers/shell/test_shell_command_env.py:101`) with an immutability assertion, and add loader-variable cases for each source (request environment, base environment, and the server-set value).
  - Validation: `uv run pytest tests/mcp_servers/shell/test_shell_command_env.py -q`.
The plan lists a second test row for this row, `tests/mcp_servers/shell/test_shell_security_validation.py` (row 19), which carries its own design decisions (the pinned count must change with the pinned ids), so it is covered by its own document rather than as a companion here.

## Compatibility considerations
- Consumers of `build_command_env` are `scripts/mcp_servers/shell/shell_service.py` and `tests/mcp_servers/shell/test_shell_command_env.py`; consumers of `make_preexec` are this module, `scripts/mcp_servers/shell/shell_service.py`, and the same test — all rows of this Plan (Plan Design, consumer scan).
- `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` is not affected: it constructs every `ShellPolicy` field but asserts no field value, which holds only because no field is added.
- The module-size gate has headroom (10,677 B against 32,768 B), so the added checks do not require a split.

## Security considerations
- This row closes three authorization weaknesses: request-controlled resolution, an undefined supplementary-group set, and an identity that can be silently ignored (REQ-005, REQ-006, REQ-008).
- Startup failure is attributable to configuration through a reason code rather than a runtime warning, so an operator can see which rule failed before bind.

## Rollback considerations
- The resolver, the environment order, and the new check ids cannot be rolled back independently: the pinned check-set tests (`tests/shared/test_security_posture_contract.py`, `tests/mcp_servers/shell/test_shell_security_validation.py`, `tests/mcp_servers/shell/test_shell_health_posture.py`) fail if only part of the set lands, which is why this row sits in the fail-closed posture set release unit.
- Otherwise N/A: revert the commit.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_service_static_helpers.py`, `uv run mypy scripts/mcp_servers/shell/shell_service_static_helpers.py`, `uv run bandit -ll scripts/mcp_servers/shell/shell_service_static_helpers.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_command_env.py tests/mcp_servers/shell/test_shell_security_validation.py -q`.
- `uv run python tools/check_mock_patch_targets.py` for the test changes, `uv run python tools/check_docstrings.py`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.
- Coverage: `scripts/mcp_servers/shell/shell_service_static_helpers.py` is at 100% in the recorded baseline; new lines must reach the 90% `rules/toolchain.md` section 7 threshold.

## Completion criteria
- A request environment cannot change executable resolution and cannot override `PATH` (REQ-006, AC-3).
- The spawned binary is the validated absolute path produced by the resolver (REQ-005, AC-3).
- A configured identity that cannot be applied fails startup, and group application follows the declared order (REQ-008, AC-5).
- The startup checks report allowlist-contract drift before bind (REQ-003, AC-8).

## Out of Scope
- Declaring the check ids in `scripts/shared/security/posture_contract.py` (row 8) and the service consuming the normalized plan (row 5).
- The symlink and duplicate-basename policy decision (`UNK-04`, row 25).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed; no overlap with that Issue for this file. Executed 2026-12-08: loader variables matched by name, resolve_executable, validate_execution_identity, build_command_env identity_vars, make_preexec groups, four startup checks; companion test created and passing (31 tests); subprocess_runner is the derived change outside the Plan; full suite and diff-cover pass. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: loader variables matched by name, resolve_executable, validate_execution_identity, build_command_env identity_vars, make_preexec groups, four startup checks; companion test created and passing (31 tests); subprocess_runner is the derived change outside the Plan; full suite and diff-cover pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: loader variables matched by name, resolve_executable, validate_execution_identity, build_command_env identity_vars, make_preexec groups, four startup checks; companion test created and passing (31 tests); subprocess_runner is the derived change outside the Plan; full suite and diff-cover pass. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - documentation is out of scope for this row (rows 25, 27 own it). |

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
- **Requirement ID**: REQ-005 (executable resolution), REQ-006 (server-owned `PATH` and loader variables), REQ-008 (execution identity), REQ-003 (startup contract-coverage check)
- **Source issue**: `issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151910
- **Related target files**: `scripts/mcp_servers/shell/shell_service_static_helpers.py`, `tests/mcp_servers/shell/test_shell_command_env.py`
