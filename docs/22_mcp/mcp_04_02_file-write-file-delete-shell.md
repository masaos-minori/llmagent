---
title: "MCP Server Catalog: file-write-mcp / file-delete-mcp / shell-mcp"
area: mcp
tags:
  - mcp
  - server-catalog
  - file-operations
related:
  - mcp_00_document-guide.md
  - mcp_03_06_tool-runtime-availability-metadata.md
---
# MCP Server Catalog: file-write-mcp / file-delete-mcp / shell-mcp

Tool membership and risk tiers: [mcp_01_tool_ownership_matrix.md](mcp_01_tool_ownership_matrix.md). Health response semantics common to all servers: [mcp_02_02](mcp_02_02_startup-modes-and-health.md). Availability metadata: [mcp_03_06_tool-runtime-availability-metadata.md](mcp_03_06_tool-runtime-availability-metadata.md). Each server is a high-risk category tool; the cross-cutting policy is [security_02_high-risk-tool-common-policy.md](../91_security/security_02_high-risk-tool-common-policy.md) (Layered protection model). Agent-side approval confirms user intent only; it is not a bypass for any check below, and none of these servers performs an approval check itself.

## file-write-mcp

**Purpose:** Write operations to the local filesystem. All tools support `dry_run=True`, which returns the diff or feasibility information and performs no write.
**Startup Mode:** `subprocess` (HTTP)
**Configuration:** `config/file_write_mcp_server.toml` (`allowed_dirs`, `max_write_bytes`)

- No tool requires configuration (`config_dependent: false`); availability depends on `allowed_dirs` (empty means disabled, reason `"allowed_dirs is empty"`).
- `max_write_bytes` is enforced as a UTF-8 byte count by a manual check in the service (not Pydantic constraints): `write_file` on the content, `edit_file` on the text after the edits are applied. Exceeding it raises `FileValidationError`.
- Error mapping: 403 `FileAuthorizationError`, 404 `FileNotFoundError`, 422 `FileValidationError`.
- `/health`: `dependencies.filesystem` reports a workspace root that is not a directory; HTTP 200 when ready, 503 when degraded.
- Logs: `<log_dir>/file-write-mcp.log`. Audit: the `tool_exec` and `mcp_tool_exec` records, plus a dedicated write record (see Audit below).

### Guard and postcondition coverage

- **Common guard:** `call_tool` rejects a disabled tool first. Every tool resolves its path through `WriteFileService._resolve_safe()`, which canonicalizes with `Path.resolve()` and requires containment in `allowed_dirs`; traversal and symlink escapes raise `FileAuthorizationError`. An empty `allowed_dirs` denies every path. The guard runs before the `dry_run` branch, so dry-run and real writes share one validation path and a dry-run call is rejected by the same guard as a real call (`tests/mcp_servers/file/test_file_write_mcp_service.py::test_dry_run_permission_error_raises_auth_error`).
- **Command-specific guard:** `edit_file` rejects a file that cannot be decoded as UTF-8 and an `old_text` not present in the file. `move_file` rejects a missing source. `create_directory` is idempotent (an existing path returns `created=false`). Dangerous-option rejection is not applicable: the tool surface is a fixed, named dispatch table with no free-form argument that reaches a shell.
- **Wire validation:** on direct `POST /v1/call_tool`, the registered request-model validator enforces the exported `inputSchema`, including nested operation items for `edit_file`. Guard ordering: the disabled-`allowed_dirs` gate runs first, then `validate_args()` in the handler, then the dispatch call where durable dedup acquisition happens, so a rejected call never consumes an idempotency key. The failure shape is the handler-level error result owned by `mcp_03_01_dispatch-and-routing.md`; the Audit bullet below records its `outcome="rejected"` branch. Proven by `tests/mcp_servers/file/test_call_tool_validation.py`.
- **Postcondition verification:** `write_file` and `edit_file` write atomically (a randomly named `.tmp_<hex>` file, created exclusively so that no existing file or symlink is written through, plus `os.replace`; the temporary file is deleted if the write fails) and then compare the resulting file size with the requested byte count. `move_file` rejects a destination that does not exist or a source that still exists. A mismatch raises `FileValidationError` and is reported as a failure, never as success.
- **Audit:** `call_tool` records one `mcp_tool_exec` entry per call, written once from the call boundary through the `AuditEmission` guard `call_tool()` builds at the start of the call and emits from once in its `finally` block. `outcome` is `"ok"` on success; it is `"rejected"` for the disabled-`allowed_dirs` gate (`tool_disabled`), the `validate_args()` failure and an execution-context disagreement (`validation_error`), an authorization failure (`authorization_error`), and any error result the handler returns, which includes a postcondition failure. Any other exception records `"error"` with `unexpected_error`. `target_type` is `file`, `target_id` is the identifier for the caller-supplied path truncated to 80 characters, and the client stamps `service` as `file_write`; `details_json` carries `requested_target` for that requested path, also when no path was supplied, and `canonical_target` is not supplied. The logical-call id is the `idempotency_key_hash` field. No before/after state or approval correlation is recorded in the shared record. The dedicated record, appended through the client by `WriteFileService._write_audit_log()`, carries op, the user, and the before and after filesystem states. It is written after the postcondition check (`scripts/mcp_servers/file/write_service.py::write_file` calls `_verify_written_size()` before `_write_audit_log()`), so a postcondition failure produces no dedicated record while the dispatch-level `mcp_tool_exec` record reports `outcome="rejected"`. Writing the dedicated record never propagates an error, so a refused append does not turn an applied write into a failure; the response instead carries `write_outcome` `applied_audit_failed`. This is the approved best-effort policy, stated in [mcp_02_03_audit-logging-and-errors.md](./mcp_02_03_audit-logging-and-errors.md); the outcome vocabulary is the shared one there. Proven by `tests/mcp_servers/file/test_file_server_audit_records.py::test_disabled_allowed_dirs_emits_rejected_record`, `test_validation_error_emits_rejected_record`, and the branch coverage in `tests/mcp_servers/file/test_file_call_tool_audit_branches.py`.

### Security Posture

File write validates its own configuration at startup (`validate_file_write_security()` in `scripts/mcp_servers/file/write_security_validation.py`) and publishes the result on `/health`. Its checks are the two shared base checks from `scripts/mcp_servers/file/common.py` (`server.allowed_dirs_configured`, `server.allowed_dirs_exist`) plus `server.max_write_bytes` (reports `failed` when `max_write_bytes` is not strictly positive, because every write would then be rejected) and `server.write_dirs_writable` (reports `failed` when an existing `allowed_dirs` entry is not writable; `not_applicable` when no existing entry is available to test). Pre-bind refusal (`write_server.py` logs `security posture FAILED ... refusing to bind`) and the failed-posture handling (`ready=false`, HTTP 503) are defined by [mcp_02_02_startup-modes-and-health.md](./mcp_02_02_startup-modes-and-health.md) and [ADR-004](../10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md). Proven by `tests/mcp_servers/file/test_file_write_health_posture.py`.

---

## file-delete-mcp

**Purpose:** Deletion from the local filesystem. All tools support `dry_run=True`; `delete_directory` then scans the contents (bounded file count, reported as `"<count>+ files"` past the cap) and deletes nothing.
**Startup Mode:** `subprocess` (HTTP)
**Configuration:** `config/file_delete_mcp_server.toml` (`allowed_dirs`)

- No tool requires configuration (`config_dependent: false`); availability depends on `allowed_dirs` (empty means disabled, reason `"allowed_dirs is empty"`).
- Error mapping: 403 `FileAuthorizationError`, 404 `FileNotFoundError`, 422 `FileValidationError`. `/health` is the same as file-write-mcp.
- Logs: `<log_dir>/file-delete-mcp.log`. Audit: the `tool_exec` and `mcp_tool_exec` records, plus the dedicated delete records appended through the client by `DeleteFileService._write_audit_log()` (op, path, user, and the before and after state). There is no audit path setting.
- **Audit write failure policy:** a failed append of the intent record raises `FileAuthorizationError` before the destructive operation, so no delete runs without a record of the intent (fail closed). A completion-phase refusal is counted through the shared failure counter and reported as a warning, and does not raise — the deletion already landed — and the response reports the `applied_audit_failed` outcome. This differs from github-mcp, where `GitHubAuditError` fails the call. The formatter renders the audit-failure warning from the structured `write_outcome` field; display text is secondary and is never parsed for control flow, and the warning wording stays consistent with the resolved filemcp002 wording.

### Guard and postcondition coverage

- **Common guard:** `call_tool` rejects a disabled tool first. Both tools resolve paths through `DeleteFileService._resolve_safe()` (canonicalization plus containment in `allowed_dirs`); traversal and symlink escapes raise `FileAuthorizationError`.
- **Wire validation:** same as file-write-mcp (validation, guard ordering, failure shape, and test) for `delete_file` and `delete_directory`.
- **Command-specific guard:** `delete_file` rejects a path that is not an existing file. `delete_directory` rejects a non-directory and rejects a non-empty directory when `recursive=false`. Both reject a target that is itself an `allowed_dirs` root (`FileAuthorizationError`), on the recursive and non-recursive path alike; individual files and subdirectories inside an allowed directory remain deletable. The root guard runs before the `dry_run` branch, so dry-run and real deletion share one validation path. Dangerous-option rejection is not applicable (fixed dispatch table).
- **Postcondition verification:** after deletion `_verify_deleted()` raises `FileValidationError` if the target still exists. Such a delete is reported as a failure; the completion record is appended only after verification passes (`scripts/mcp_servers/file/delete_service.py`, `delete_file`: intent record, delete, `_verify_deleted()`, completion record), and `delete_directory` uses the same order. This is the reference implementation for the two phases of one operation that [mcp_02_03](./mcp_02_03_audit-logging-and-errors.md#audit-log-format) records, with a fail-closed intent phase (`fail_closed=True` in `delete_service.py::_write_audit_log`; see Audit write failure policy above). The Agent-side gate that follows this pattern is recorded in [mcp_03_01](./mcp_03_01_dispatch-and-routing.md#dispatch-gate-behavior). Proven by `tests/mcp_servers/file/test_delete_service.py::test_write_audit_log_creates_file_and_appends` and `tests/mcp_servers/file/test_file_server_audit_records.py`.
- **Audit:** same `mcp_tool_exec` record, `AuditEmission` boundary, fields, and outcome mapping as file-write-mcp, with `service` `file_delete`. The record carries all three call identifiers per the shared audit-record contract: session id, request id, and the logical-call id (the `idempotency_key_hash` field, not a `detail=call=<id>` entry). Proven by `tests/mcp_servers/file/test_file_call_tool_audit_branches.py`.

### Security Posture

File delete validates its own configuration at startup (`validate_file_delete_security()` in `scripts/mcp_servers/file/delete_service.py`) and publishes the result on `/health`. Its checks are the two shared base checks from `scripts/mcp_servers/file/common.py` (`server.allowed_dirs_configured`, `server.allowed_dirs_exist`) plus `server.allowed_root_protected` (reports `failed` when an `allowed_dirs` entry resolves to the filesystem root; `not_applicable` when no entry is configured). Pre-bind refusal (`delete_server.py` logs `security posture FAILED ... refusing to bind`) and the failed-posture handling (`ready=false`, HTTP 503) are defined by [mcp_02_02_startup-modes-and-health.md](./mcp_02_02_startup-modes-and-health.md) and [ADR-004](../10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md). Proven by `tests/mcp_servers/file/test_file_delete_health_posture.py`.

---

## shell-mcp

**Purpose:** Execution of sandboxed shell commands within the `command_allowlist`.
**Startup Mode:** `subprocess` (HTTP)
**Configuration:** `config/shell_mcp_server.toml` (defaults are owned by this file and `ShellConfig`)

Security-relevant settings:

- `command_allowlist`: base names of permitted commands; empty means disabled (reason `"command_allowlist is empty"`).
- `shell_cwd_allowed_dirs`: empty means all working directories are denied; `default_cwd` is the working directory used when a request names none.
- `env_allowlist` / `env_denylist` filter `req.env`; `shell_path` is the `PATH` the server sets for commands.
- `max_timeout_sec`, `max_output_kb`, `max_memory_mb` (`RLIMIT_AS`) bound resource use; `kill_policy` / `kill_grace_sec` choose SIGTERM-then-SIGKILL or SIGKILL only for timed-out processes.
- `execution_user` runs commands as another OS user via setuid.
- `shell_sandbox_backend` selects isolation (below).

**Execution contract** (`ShellService.run_command()`, `scripts/mcp_servers/shell/shell_service.py`). This is the single definition of when a `shell_run` call executes and when it is refused; other documents refer to it.

1. **Command.** `argv` is the only request form: the request carries the token vector and no stage tokenizes text, so the vector the single normalizer accepts is the vector every later stage reads. The normalizer rejects an empty vector, an oversized vector (more than 128 tokens or more than 8192 bytes in total), a token carrying NUL or a control character, and a token form only a shell would interpret (`;`, `|`, `&`, `<`, `>`, `(`, `)`, `$`, backtick, backslash, or a quote), because those forms are what a shell would re-interpret. Each rejection names the violated rule with a reason code and never echoes the token text. The first token must be a base name resolved inside `shell_path` (see the executable-resolution rule below) and must be in `command_allowlist`, otherwise the call is refused with an authorization error.
2. **Argument shape.** For `git`, `ruff`, `mypy`, `python`, `python3`, and `pytest` an immutable deny-by-default contract describes the accepted argument shape, and a vector outside it is refused. An allowlisted base name with no contract entry is denied: the contract is mandatory, not optional, so an allowlist entry by itself grants nothing.
3. **Working directory.** A validated working directory is required: the resolved `cwd` (the request value, or `default_cwd` when the request names none) must lie under a `shell_cwd_allowed_dirs` entry and must be readable and traversable, otherwise the call is refused. Inheriting the server's working directory is not a fallback, and a policy with no allowed directory can validate nothing, so the startup check `server.cwd_policy` reports `failed`.
4. **Limits.** `timeout_sec` and `max_output_kb` are clamped to the configured maxima.
5. **Environment.** `req.env` is filtered first: a non-empty `env_allowlist` keeps only its keys and the denylist is ignored; otherwise keys matching an `env_denylist` pattern are removed; with both empty `req.env` passes unchanged. The command environment is then built from a fixed base set (`HOME`, `USER`, `LOGNAME`, `SHELL`, `LANG`, `TMPDIR`, `TMP`, `TEMP`, `LC_*`) taken from the server process, plus the identity variables of the applied execution identity, `PATH` set to `shell_path`, and the filtered `req.env` merged below those two, so a caller-supplied `PATH` never overrides `shell_path`. Loader and interpreter variables (`LD_PRELOAD`, `LD_LIBRARY_PATH`, `LD_AUDIT`, `PYTHONPATH`, `PYTHONSTARTUP`, and the platform equivalents `DYLD_PRELOAD`, `DYLD_LIBRARY_PATH`) are removed whatever their source, including when they survive the filter. Last, every credential-shaped key is removed whatever its source: names beginning `MCP_` and names with a `TOKEN`, `SECRET`, `PASSWORD`, `PASSWD`, `CREDENTIAL(S)`, or `APIKEY` word segment. The shipped `config/shell_mcp_server.toml` leaves `env_allowlist` empty and denies `LD_PRELOAD`, `LD_LIBRARY_PATH`, and `PYTHONPATH`.
6. **Sandbox.** The vector is wrapped with the sandbox backend, which must be `firejail` (see below); the process runs with the `RLIMIT_*` limits.
7. **Execution user.** `execution_user` is validated at startup, and an identity that cannot be applied fails startup through the Security Posture rather than logging a warning; the root identity is prohibited. An empty value means the server identity is inherited, which is a valid state. A switched identity starts with no supplementary groups, because membership cannot be derived from a user name here; an inherited identity keeps the server's groups. Applying the identity requires `CAP_SETUID`.
8. **Preview.** `dry_run=true` applies the same decisions, in the same order, as an applied call: normalization, argument shape, executable resolution, working directory, environment key policy, limit clamping, sandbox backend, and identity, and reports the same decision for the same request. A request those decisions refuse produces no preview text and is reported as the denial the applied path reports. Preview skips only the execution-side steps: process creation, resource-limit application, side effects, and the dedup terminal state (the dedup rule is [mcp_03_01_dispatch-and-routing.md](./mcp_03_01_dispatch-and-routing.md)). Audit is not skipped at the call boundary: the preview path appends no record of its own, and the record a preview call gets is the one the Audit item below describes. The text shows the vector, the resolved effective working directory, environment key names only and never their values, the effective clamped limits, and the backend; the reported limits are the values the record carries, not a proof that they are enforceable, because the parent observes only the exit result.
9. **Audit.** One `mcp_tool_exec` record per authenticated call, appended at the call boundary through the shared client and the exactly-once guard bound to the `shell` server key, on every path, including a path that returns before the command runs (see Guard and postcondition coverage). The service appends no record of its own.

**Executable resolution** (`resolve_executable()` in `scripts/mcp_servers/shell/shell_env.py`): the executable operand must be a base name, and only the directories declared by `shell_path` are searched. The candidate must be a regular executable file; a symlinked candidate is refused because its target can leave the search path, and a base name found in more than one search directory is refused as ambiguous, because no single validated answer exists. Resolution happens once, so the authorized binary is the binary that is spawned.

**Capability posture:** the shell process is a compiled binary started through the `subprocess` startup mode (`config/agent.toml`, `deploy/deploy.sh`); no service unit or capability setting for it exists in the repository, so the repository configures no capability grant. `CAP_SETUID` is required when `execution_user` is used, which makes the identity switch a deployment condition rather than a configuration option.

**Sandbox backend:** `"firejail"` isolates the process (`--private --net=none --noroot`) and is the production setting. `"none"` applies only `RLIMIT_*` limits, so commands would run with the OS user and privileges of the shell-mcp process with no container or namespace isolation; it is never permitted.

> **Security Note - sandboxing is on by default:** The code default and `config/shell_mcp_server.toml` are both `"firejail"`, so a default configuration requires the `firejail` binary in `PATH`; if it is missing, `init_sandbox()` raises `RuntimeError` when the service is built.
>
> **Enforcement:** `shell_sandbox_backend = "none"` is rejected by shell-mcp itself: the startup Security Posture check `server.sandbox_backend` reports `failed`, so the posture does not validate and shell-mcp refuses to bind its HTTP port. The Agent reads the same posture from `/health` and aborts startup. Set `shell_sandbox_backend = "firejail"` or disable `shell-mcp`. Enforcement lives in shell-mcp's own startup validation (`validate_shell_security()` in `scripts/mcp_servers/shell/shell_security_checks.py`), not in a separate Agent-side audit, so a shell-mcp process started independently of the Agent still refuses to bind when its posture fails. See [ADR-004](../10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md).

The argument contract the backend applies is declared in `scripts/mcp_servers/shell/shell_sandbox_contract.py`, and the executing evidence for its isolation claims is `tests/integration/test_shell_firejail_isolation.py`, which skips with a stated reason on a host that cannot run the contract, so the evidence reports only what was observed. The policy statement is owned by [mcp_05_02_auth-profiles-and-sandboxing.md](mcp_05_02_auth-profiles-and-sandboxing.md).

- `/health`: readiness is the single derivation's result for the prerequisite names, reported through the shared health contract, so no `dependencies` entry is written and `sh` is not a readiness input reported anywhere; `details.sandbox_backend` is `firejail` or `none`.
- Logs: `<log_dir>/shell-mcp.log`. Audit: item 9 above. The `tool_exec` records an Agent-side call produces are written by the Agent, not by this server.

### Result contract

The result of a run is the typed process record the runner produces (`ShellProcessResult` in `scripts/mcp_servers/shell/shell_models.py`): the termination kind, the exit or signal evidence the parent confirmed, the termination steps the runner performed, the bounded output the pipes delivered, the truncation flag the output bound produced, the spawn evidence, and a code a decision point recorded. Every field is an observation, so the record itself decides nothing.

One decision point turns that record into the terminal state: the mapping table in `scripts/mcp_servers/shell/shell_outcome_mapping.py` produces the write outcome, the stable code, and the audit outcome, and no consumer downstream decides them on its own. The code is the machine-readable fact the response, the ledger, and the audit record carry; the display text is formatted by the caller and stays separate from it, so text a run reported cannot change a terminal value.

The conservative rule is that a run which spawned is never reported as proof that nothing landed, because a partial run is evidence a write may have happened. A confirmed zero exit is `applied`. A confirmed non-zero exit, a timeout that delivered partial output, a signal death, and an attributable resource-limit kill are `partially_applied`. An unconfirmed termination is `termination_unconfirmed`. Only a run that never spawned can be proven not to have applied. A failure decided after the process ended, such as a refused audit append, keeps the outcome its decision point recorded, because the evidence table cannot decide it. The side-effect flag is spawn evidence, so a handler that returns without having spawned reports false.

The code set is the shell subset of the closed execution-code vocabulary stated in [mcp_02_03_audit-logging-and-errors.md](mcp_02_03_audit-logging-and-errors.md); the subset lives in `scripts/mcp_servers/shell/shell_error_codes.py` as members of the shared vocabulary source `scripts/shared/error_codes.py`. The domain exception classes keep the reason code they already carry, and the mapping resolves a reason code that names exactly one shell condition to its domain code; a reason code that names more than one condition is decided by the caller at the point that knows the condition, and a code carries no message text or path.

The audit outcome is the value the shared derivation rule produces from the reported code, not the error flag the response carries. The rule is stated in [mcp_02_03_audit-logging-and-errors.md](mcp_02_03_audit-logging-and-errors.md) and read from `scripts/shared/error_codes.py`; the shell mapping calls it rather than restating it. A refusal decided before the process spawned is `rejected`, a failure after the spawn is `error`, and a completed call is `ok`.

### Guard and postcondition coverage

- **Common guard:** `call_tool` rejects a disabled tool first. The service enforces the allowlist and `cwd` checks of the Execution contract; the sandbox backend, `RLIMIT_*` limits, and env filtering are fixed when the service is built.
- **Command-specific guard:** not applicable as a complete layer. `shell_run` takes a token vector, and the argument-shape contract covers only the commands that have a contract entry, so dangerous-option rejection cannot be exhaustive for a covered command; a command with no contract entry is denied outright, so the uncovered case is not a permission. The checks that do run are those of the Execution contract and the registered `shell_run` argument validator.
- **Postcondition verification:** not applicable. An arbitrary allowed command has no expected resulting state; exit-code classification, timeout enforcement, and output truncation reporting against `max_output_kb` are result checks only, and they produce the Result contract's terminal state, not an assertion about a resulting state.
- **Audit:** the item 9 record also covers a disabled-tool rejection, which emits through the boundary rather than returning before it. `target_type` is `command`, `target_id` is the allow-listed executable base name or its hash, and `details_json` carries `cmd`, `argv`, and `cwd` as hashed or root-relative values, so no raw command text, argument value, or absolute working directory is stored. Shell contributes only the completion record: the intent record for a shell call is the Agent-side one, the same rule the audit document states. A refused append is reported to the caller as `audit_unavailable` with `is_error` true and the write outcome the mapping table gives that code, so a refused append is not reported as a plain success; it is also counted through the shared counter. The record's outcome is derived as the Result contract states.

---

## Keywords

- mcp
- server-catalog
- file-write-mcp
- file-delete-mcp
- shell-mcp
