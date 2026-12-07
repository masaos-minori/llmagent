## Goal
Make request parsing the single place the normalized input form is decided: `argv` only, unknown keys rejected, defaults applied only when a key is absent, and a denial carrying its reason code (REQ-001, REQ-002, REQ-004, REQ-009).

## Scope
**Release unit**: normalized input form
One module: the request model, the config value handling, and the authorization error's code carrier. Companion: the new shell configuration baseline test.

## Assumptions
- The single public input form is `argv` only (owner decision recorded in the Plan's Design); `command` is removed from the model and the published schema.
- The response envelope that carries a per-request code is defined by `shellmcp002` (Plan Unknown `UNK-01`), so this row carries the code on the error object only and does not invent an envelope.
- `reject_unknown_keys` and `RULE_UNKNOWN_KEY` are reused from `scripts/shared/config_field_types.py:262`, not reimplemented; the declared shell key set is new.
- `audit_log_path` on this file is removed by `issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md`, which has no Plan of its own; the overlap is judged compatible in the Plan's Assumptions (different lines). This row does not decide that field.
- The Plan is gated by that Issue (prose dependency in Scope); the owner chose to proceed, so every pending step carries the gated marker.

## Design decisions
- Parsing produces one normalized plan object (vector, resolved executable, validated CWD, environment, identity) with a reason code per rejection, so no later stage re-derives from request fields (REQ-001, REQ-010).
- Defaults apply only to an absent key; an explicit falsy value is a contract violation, which removes the `_or_default` behavior at `scripts/mcp_servers/shell/shell_models.py:34`.

## Alternatives considered
- Keep `command` as an accepted alias: rejected, because an alias keeps two input forms and the Agent readers would still see a raw string (REQ-001, REQ-011).
- Reject unknown keys only at the shared `_MCP_SERVER_KEYS` boundary: rejected, because the shell section has no declared key set today (`scripts/shared/mcp_config.py:410`) and AC-7 requires rejection for the shell section.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_models.py`
### Procedure
1. Remove `command` from `ShellRunRequest` and make `argv` required (`scripts/mcp_servers/shell/shell_models.py:131-147`).
2. Add the REQ-002 normalization rejections at parse time: empty vector, NUL and control characters, oversized input, unsupported token forms; raise `ShellValidationError` with the reason code.
3. Replace the `_or_default` call sites (line 73 and the other truthy-value uses) with absent-key-only defaults, and reject explicit `0`, empty, negative, and `None` values per each field's contract (REQ-009).
4. Declare the shell key set and call `reject_unknown_keys` from `scripts/shared/config_field_types.py` for the shell section.
5. Add the reason-code attribute to `ShellAuthorizationError` (`scripts/mcp_servers/shell/shell_models.py:21-22`) so the denials in rows 3, 4 and 5 can carry one.
6. Change the registered `shell_run` validator to accept `argv` only (`scripts/mcp_servers/tool_validators.py:138-146`): the file is not in the Plan's Target Files and has no procedure document, but it is the dispatch-layer parser for this tool, so its `command` read must move to `argv`. The leaf registry cannot import the model layer, so it enforces the input form only; `normalize_vector` decides the shape.

### Method
Model-level change in one module: the request model, the config value handling, and the error type. No call-site changes here; the consumers are separate rows of this Plan.

### Details
- Every rejection returns a code from `SECURITY_REASON_CODES` (row 1); the code names the violation, not the input text, so no secret value is echoed.
- The normalization is performed once; the object it produces is the input to preview, approval, authorization, environment, CWD, identity, audit identity, and execution (REQ-001).
- The token-shape rules that `scripts/mcp_servers/shell/shell_service.py:105-198` already accepts must not be widened by this row (Plan Unknown `UNK-03`).
- Fixed at implementation (verified 2026-12-07, owner decision for `UNK-03`): `normalize_vector` is the single normalizer and returns a tuple; it rejects an empty vector with `REASON_VECTOR_INVALID`, an oversized vector above 128 tokens or 8192 total bytes with `REASON_VECTOR_INVALID`, a token carrying NUL or a control character with `REASON_NULL_OR_CONTROL_CHARACTER`, and an unsupported token form (non-string token, empty token, or a token containing shell control syntax `; | & < > ( ) $ \` \ ' "`) with `REASON_TOKEN_FORM_UNSUPPORTED`. The accepted set is narrowed, never widened.
- The normalization runs outside the pydantic validator, because pydantic wraps a `ValueError` subclass into `ValidationError` and would drop the reason code; the model type-checks `argv`, and the parse entry calls `normalize_vector` once.
- `ShellAuthorizationError.code` and `ShellValidationError.code` are optional keyword attributes, so the existing raise sites keep their messages; rows 4 and 5 supply the code at the denial sites.
- `NormalizedExecutionPlan` (frozen dataclass, `scripts/mcp_servers/shell/shell_models.py`) is the normalized plan object named by Design decisions: vector, resolved executable, validated CWD, environment, and identity. It is defined here and assembled by row 5 from row 4's helpers.
- Executed 2026-12-08. The companion `tests/mcp_servers/shell/test_shell_config_baseline.py` (16 tests) passes, covering the absent-key defaults, the positive-number and empty-contract parametrizations listed below, and `test_unknown_key_is_rejected`. Procedure step 6's derived change is asserted by `tests/mcp_servers/test_mcp_tool_validators.py` (25 tests), whose four shell cases moved from `command` payloads to `argv` payloads.
- The config field contracts are: positive numeric contracts for `max_timeout_sec`, `max_output_kb`, `max_memory_mb`, `kill_grace_sec`; non-empty contracts for `command_allowlist`, `shell_cwd_allowed_dirs`, `shell_path`, `kill_policy`; emptiness allowed for `default_cwd`, `execution_user`, `audit_log_path`, `env_allowlist`, `env_denylist`, `auth_token` (an empty value is a valid state for those, which is what `config/shell_mcp_server.toml` declares today).

### Companion test files
- `tests/mcp_servers/shell/test_shell_config_baseline.py` (created by this procedure, 2026-12-08)
  - Procedure: assert that an explicit invalid value is not silently defaulted, that a declared key set rejects an unknown key with `RULE_UNKNOWN_KEY`, and that defaults apply only when the key is absent (REQ-009, AC-7).
  - Validation: `uv run pytest tests/mcp_servers/shell/test_shell_config_baseline.py -q`.

## Compatibility considerations
- The 15 test files that construct `ShellRunRequest` are affected; 10 of them are rows of this Plan, and `tests/mcp_servers/shell/test_shell_server_auth.py` is `not affected: asserts auth behavior only` (Plan Design, consumer scan).
- `tests/agent/test_security_audit_config_isolation.py` is `not affected: it asserts that the audit DTOs carry no secret fields`, which the normalized vector does not change.
- The published schema change is row 7; the wire payloads are row 21.

## Security considerations
- Removing `command` removes the `shlex` re-derivation path, so the vector that is authorized is the vector that executes (REQ-001, AC-1).
- Unknown-key rejection closes the silent-default path at `scripts/mcp_servers/shell/shell_models.py:34`, which is a policy bypass, not a formatting issue.

## Rollback considerations
N/A: revert the commit; the model has no persisted state, and the removal of `command` is a breaking public-input change that must roll back together with rows 7, 21 and the Agent consumers (release unit).

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_models.py`, `uv run mypy scripts/mcp_servers/shell/shell_models.py`, `uv run bandit -ll scripts/mcp_servers/shell/shell_models.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_config_baseline.py -q` (the file this procedure creates; run after `git add -N`). Executed 2026-12-08: 16 tests pass.
- Full sequence per `rules/toolchain.md`, including `diff-cover` against the recorded baseline (`scripts/mcp_servers/shell/shell_models.py` is at 100% coverage).

## Completion criteria
- `ShellRunRequest` accepts `argv` only and rejects every REQ-002 shape before any decision or subprocess (REQ-001, REQ-002, AC-13).
- An unknown key in the shell section is rejected, and an explicit invalid value is never defaulted (REQ-009, AC-7).
- A denial raised by this module carries a code from the closed vocabulary (REQ-004, AC-10).

## Out of Scope
- The response envelope and the typed outcome vocabulary (`shellmcp002`).
- `audit_log_path` removal (`issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md`).
- The executable-resolution rules and the startup checks (row 4); the service-side denial (row 5).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - `audit_log_path` on this file is that Issue's scope; overlap judged compatible, owner chose to proceed. Executed 2026-12-08: argv-only model, normalize_vector returns a tuple, defaults apply only to an absent key, unknown key rejected; companion test created and passing (16 tests); full suite 17929 passed and diff-cover passes the 90% gate. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - owner chose to proceed. Executed 2026-12-08: argv-only model, normalize_vector returns a tuple, defaults apply only to an absent key, unknown key rejected; companion test created and passing (16 tests); full suite 17929 passed and diff-cover passes the 90% gate. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - owner chose to proceed. Executed 2026-12-08: argv-only model, normalize_vector returns a tuple, defaults apply only to an absent key, unknown key rejected; companion test created and passing (16 tests); full suite 17929 passed and diff-cover passes the 90% gate. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - documentation is out of scope for this row (row 25 owns it). |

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
- **Requirement ID**: REQ-001 (argv-only public input form), REQ-002 (normalization rejections), REQ-004 (denial carries a reason code), REQ-009 (defaults and unknown keys)
- **Source issue**: `issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151910
- **Related target files**: `scripts/mcp_servers/shell/shell_models.py`, `tests/mcp_servers/shell/test_shell_config_baseline.py`
