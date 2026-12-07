## Goal
Make the shell service consume one normalized plan and fail closed: no contract entry is a denial, CWD is required, identity failure stops execution, the dry-run branch runs after the policy checks, and the audit identity is the normalized vector (REQ-001, REQ-003, REQ-007, REQ-008, REQ-010).

## Scope
**Release unit**: normalized input form
One module, the stage where the plan decision, CWD, identity, preview text, and audit identity are derived. Companions: the argument-contract test and the service test.

## Assumptions
- The normalized plan object is produced by `scripts/mcp_servers/shell/shell_models.py` (row 3) and the helpers in row 4; this row consumes it and does not re-decide normalization.
- The denial codes come from the shared vocabulary added in row 1, and the carrier on `ShellAuthorizationError` is added there.
- The `command` field is gone, so every construction of `ShellRunRequest` in the companion tests builds `argv` only (Plan Assumptions, owner decision 2026-12-07).
- `[dedup]` and `[control]` handling stays unchanged and remains fail closed; secret-key stripping is preserved (Plan Design).
- Plan-level gate recorded in the Notes cells.

## Design decisions
- Fail closed by construction: absence of a contract entry is a denial, and allowlist-contract agreement is a startup check, so runtime drift cannot exist (REQ-003, AC-2).
- Every stage reads the same normalized object, so preview text, approval, policy, audit identity, and execution cannot diverge (REQ-001, AC-1).

## Alternatives considered
- Keep the pass-through branch for uncontracted commands and log a warning: rejected, because the Plan's fail-closed policy makes a warning a failure, and the pinned behavior would still allow execution (REQ-014, AC-9).

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_service.py`
### Procedure
1. In `_validate_arg_shape`, raise the missing-contract denial instead of returning without a decision (`scripts/mcp_servers/shell/shell_service.py:198`).
2. Replace the CWD inheritance: consume the validated CWD from the normalized plan and deny when it is absent, removing the `None` return path (`scripts/mcp_servers/shell/shell_service.py:365`).
3. Replace the warn-and-continue identity block (`scripts/mcp_servers/shell/shell_service.py:294-307`) with the startup failure path defined in row 4, so an unappliable identity never reaches execution.
4. Move the dry-run branch after the policy checks and build its text from the normalized vector instead of `req.command` (`scripts/mcp_servers/shell/shell_service.py:553-557`).
5. Use the normalized vector as the audit identity at the audit sites (`scripts/mcp_servers/shell/shell_service.py:431`, `:498`, `:526`) instead of the pre-wrapper user argv and the joined `cmd` text.

### Method
Call-site changes inside one module: each stage reads the normalized plan produced by rows 3 and 4. No new public function is introduced here.

### Details
- The audit identity change affects only the recorded value, not the event shape, which `shellmcp003` owns.
- `tests/mcp_servers/shell/test_subprocess_runner.py` is not affected: `build_argv` prepends the wrapper to an already validated vector, and `create_subprocess_exec` is used, so `argv[0]` becoming an absolute path does not change `build_argv` (Plan Reference Files).
- The module is 22,165 B, below the 32,768 B gate, so no split is needed for the added denials.
- Executed 2026-12-08. The cited evidence lines match the file as it was before the change (`git show HEAD`): `_validate_arg_shape` return site 198, `_resolve_cwd` 365, the warn-and-continue block 294-307, the dry-run branch 553-557, audit sites 431, 498, 526.
- Fixed at implementation: `_validate_arg_shape` raises with `REASON_CONTRACT_ENTRY_MISSING`; `_resolve_cwd` requires the resolved directory to be readable and traversable (`os.access(resolved, os.R_OK | os.X_OK)`, owner decision for REQ-007) and has no `None` return path.
- `_build_execution_plan()` assembles the `NormalizedExecutionPlan` produced by rows 3 and 4; `run_command` spawns `plan.executable`, and `fmt_run_command` reads `argv` only, so no stage re-derives the vector.
- Audit details carry `cmd` and `argv` as the vector list (canonical JSON in `details_json`), `cwd`, `uid` from the plan, `exit`, `elapsed`, `truncated`; `op` is the tool name and `target_id` is `path_identifier(plan.cwd, cwd_allowed_dirs)`.
- Companion `tests/mcp_servers/shell/test_shell_command_arg_contract.py` (18 tests) passes with the missing-contract denial; the shell suite is 197 passed against the recorded baseline of 147.

### Companion test files
- `tests/mcp_servers/shell/test_shell_command_arg_contract.py`
  - Procedure: replace `TestUncontractedPassThrough.test_ls_passes_through` (`tests/mcp_servers/shell/test_shell_command_arg_contract.py:170`) with the missing-contract denial test, and build requests through `_req` from `argv` only (`tests/mcp_servers/shell/test_shell_command_arg_contract.py:54`).
  - Validation: `uv run pytest tests/mcp_servers/shell/test_shell_command_arg_contract.py -q`.
The plan lists a second test row for this row, `tests/mcp_servers/shell/test_shell_mcp_service.py` (row 18), which carries its own design decisions, so it is covered by its own document rather than as a companion here.

## Compatibility considerations
- `scripts/shared/protocols/shell.py` is consumed here through the typed policy result (row 2); `ShellPolicy` gains no field, which is what keeps `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` unaffected.
- `test_shell_mcp_service.py`'s `TestInitSandbox` (`tests/mcp_servers/shell/test_shell_mcp_service.py:234-250`) already asserts the `none` backend rejection, so the aligned backend set in row 2 does not change it; the Plan's step 3 cites this file for the backend-set assertions through that class.
- `tests/mcp_servers/shell/test_shell_server_auth.py` is `not affected: asserts auth behavior only`.
- The plan's step-to-row citation `rows 4, 8, 18, 19` for the startup checks includes row 18 through the backend-set assertion in `TestInitSandbox`; the CWD, identity, and `command`-string assertions of row 18 belong to step 4, where row 18 is cited again.

## Security considerations
- This row is the highest-tier authorization gate: a denial, a required CWD, and a failed identity are rejections or startup failures, never warnings (REQ-003, REQ-007, REQ-008, AC-4, AC-5).
- The preview no longer executes before the checks, so a dry-run cannot create a process (AC-1).

## Rollback considerations
- The service change cannot be rolled back without row 3 and row 4, because the normalized plan it consumes is produced there; the release unit covers the test phases that would otherwise fail.
- Otherwise N/A: revert the commit.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_service.py`, `uv run mypy scripts/mcp_servers/shell/shell_service.py`, `uv run bandit -ll scripts/mcp_servers/shell/shell_service.py` (the existing B404 at `scripts/mcp_servers/shell/shell_service.py:55` is Low and does not block the `-ll` gate).
- `uv run pytest tests/mcp_servers/shell/test_shell_command_arg_contract.py tests/mcp_servers/shell/test_shell_mcp_service.py -q`.
- `uv run pytest tests/mcp_servers/shell -q` against the recorded baseline of 147 passed.
- `uv run python tools/check_test_taxonomy.py` (the characterization markers) and `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.
- Coverage: `scripts/mcp_servers/shell/shell_service.py` baseline 91% (missing 225, 230, 235, 262, 300-305, 339, 377-378, 432-433, 437, 576); new denial paths must reach the 90% threshold.

## Completion criteria
- A command without an argument contract cannot run (REQ-003, AC-2), and no command runs in an unvalidated inherited CWD (REQ-007, AC-4).
- Preview, approval, policy, audit identity, and execution consume the same normalized vector (REQ-001, REQ-011, AC-1).
- The replaced characterization assertions now assert fail-closed behavior and the full shell suite passes (REQ-014, AC-9).

## Out of Scope
- Producing the normalized plan (rows 3 and 4) and the audit event contract (`shellmcp002`, `shellmcp003`).
- The published tool schema (row 7) and the Agent-side readers (rows 9, 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed; no overlap with that Issue for this file. Executed 2026-12-08: contract entry is mandatory, validated CWD requires R_OK and X_OK, audit carries the canonical vector and uid, run_command spawns plan.executable; companion test created and passing (18 tests); full suite and diff-cover pass. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: contract entry is mandatory, validated CWD requires R_OK and X_OK, audit carries the canonical vector and uid, run_command spawns plan.executable; companion test created and passing (18 tests); full suite and diff-cover pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: contract entry is mandatory, validated CWD requires R_OK and X_OK, audit carries the canonical vector and uid, run_command spawns plan.executable; companion test created and passing (18 tests); full suite and diff-cover pass. |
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
- **Requirement ID**: REQ-001 (single normalized plan consumed by every stage), REQ-003 (missing contract is a denial), REQ-007 (required validated CWD), REQ-008 (fail-closed identity), REQ-010 (same validation result serves every stage), REQ-014 (characterization tests replaced)
- **Source issue**: `issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151910
- **Related target files**: `scripts/mcp_servers/shell/shell_service.py`, `tests/mcp_servers/shell/test_shell_command_arg_contract.py`
