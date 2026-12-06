# security(shell-mcp): enforce one fail-closed command, environment, CWD, and identity policy

## Priority
High

## Summary
Build one normalized, validated execution plan for `shell_run` and make preview, approval, command authorization, environment policy, CWD policy, process identity, audit identity, and execution consume that same plan. Anything that cannot be validated (missing argument contract, unresolved binary, invalid CWD, unavailable execution identity, unsupported sandbox value, unknown configuration key) stops startup or rejects the request before a process is created. Work package 1 of 6 of the Shell MCP consolidation.

## Background
Evidence (Explicit in code, verified against master on 2026-12-02):
- `ShellRunRequest` in `scripts/mcp_servers/shell/shell_models.py` has a required `command` string and an optional `argv` list; the field description states `argv` is used instead of `shlex.split(command)` when present. Preview and audit are built from `command` text.
- `_validate_arg_shape` in `scripts/mcp_servers/shell/shell_service.py` returns without a decision when the executable has no `_COMMAND_ARG_CONTRACT` entry, and its docstring says the caller decides between deny and pass-through. A characterization test in `tests/mcp_servers/shell/test_shell_command_arg_contract.py` (section "uncontracted commands pass through") asserts the pass-through (Verified by test).
- `pytest` has a deny-all contract entry, and the shipped `config/shell_mcp_server.toml` still lists it in `command_allowlist` (its comment says it is denied entirely).
- `build_command_env` in `scripts/mcp_servers/shell/shell_service_static_helpers.py` sets `PATH` and then merges the caller's environment; its docstring states the request may still override `PATH`.
- `ShellService._resolve_cwd` returns `None` when neither a request CWD nor `default_cwd` is set, and its docstring says this inherits the parent working directory without allowlist validation.
- `ShellService.__init__` logs a warning and continues as the service user when `execution_user` cannot be applied (non-root service, or user absent from the passwd database).
- `ShellConfig.from_dict` routes every field through `_or_default`, which returns the default for any falsy value, so an explicit `0`, empty string, empty list, or `null` is silently replaced by a default.
- Already delivered and archived: `issues/done/20261117-224613_shellarg001_shellserver-allowlist-ignores-arguments.md` (per-command argument contracts, commit `d5407522e`) and `issues/done/20261101-073644_shellprefix001_safe-prefix-approves-code.md` (Agent-side approval layer). This issue closes the gaps those left: contract coverage is optional, and the other layers are not unified.

Needs confirmation (not traced in this verification): whether the sandbox backend values accepted by the parser, `ShellPolicy`, the Security Posture, and the sandbox helper are the same set; whether supplementary groups are initialized in `make_preexec`; whether any shared unknown-key validator already exists for MCP server configuration files; where the Shell MCP service unit or container definition lives (no shell entry was found under `init.d/` or `conf.d/`).

## Problem
The execution boundary is split across request parsing, allowlist matching, argument contracts, environment construction, CWD resolution, `ShellPolicy`, Security Posture, and runtime checks, and these layers do not enforce one policy:
- A caller can present one command for approval while `argv` runs different arguments, because approval and audit use `command` and execution can use `argv`.
- Adding a basename to the allowlist enables arbitrary flags and operands, because no contract is required.
- Authorization checks the basename while the operating system resolves the binary from a search path the caller can modify, so the authorized name and the spawned binary can differ.
- A command can run in an inherited, unvalidated working directory.
- A configured execution identity can be silently ignored, and supplementary groups are not defined.
- Explicit invalid configuration values are converted to defaults before policy validation.

## Reason for Change
These are authorization and identity weaknesses on a tool classified as the highest agent safety tier. Every later shell issue (outcomes, audit, preview, sandbox verification) consumes the plan this issue defines, so it must land first. Priority High: security-sensitive behavior at a trust boundary.

## Implementation Intent
- One normalized execution plan, produced by one validator, is the only input to preview, approval text, policy decisions, audit identity, and execution. No stage re-derives arguments, executable, CWD, environment, or identity from raw request fields.
- Prefer a single public input form (`argv` only). If `command` is kept, `argv` is derived from it with `shlex.split()`; if both stay temporarily, require exact equivalence.
- Fail closed by construction: a missing contract denies; a failed validation is a startup failure or a pre-spawn rejection, never a warning.
- Build the runtime policy and the Security Posture from the same typed validation result so they cannot disagree.
- Keep `[dedup]` and `[control]` injection fail closed; preserve the secret-key stripping that `build_command_env` already performs.

## Target Files or Areas
- `scripts/mcp_servers/shell/shell_models.py`, `shell_service.py`, `shell_service_static_helpers.py`, `shell_tools.py`, `shell_server.py`, `subprocess_runner.py`
- `scripts/shared/protocols/shell.py`
- `config/shell_mcp_server.toml`
- `tests/mcp_servers/shell/test_shell_command_arg_contract.py`, `test_shell_command_env.py`, `test_shell_mcp_service.py`, `test_shell_security_validation.py`, `test_shell_health_posture.py`
- Shared MCP configuration field registry and unknown-key validator (location `Unknown`)
- Shell MCP service unit or container definition and Linux capability settings (location `Unknown`)
- Command-policy source documentation under `docs/22_mcp/` (source Markdown, not generated output)

## Required Changes
### A. Normalize command input
- Accept one public input form, or require exact `shlex.split(command) == argv` equivalence; generate preview, approval text, policy decisions, audit identity, and execution from the same normalized `argv`.
- Reject empty commands, NUL characters, control characters, oversized inputs, and unsupported token forms.

### B. Require argument contracts
- Reject every allowlisted executable that has no explicit `_COMMAND_ARG_CONTRACT` entry; validate allowlist and contract-table agreement at startup and fail startup on drift.
- Remove `pytest` from the shipped allowlist while its contract stays deny-all.
- Reassess the safety and classification of `ruff --fix`, Git subcommands, path-bearing operands, network-capable flags, `--flag=value`, value-taking flags, and short-option bundles.
- Return stable machine-readable denial codes (the code vocabulary itself is owned by issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md; this issue emits the codes it needs for its own denials).

### C. Bind authorization to the spawned executable
- Protect `PATH` from request override; resolve the executable only from the server-controlled `shell_path`; require an executable regular file; define rules for symlinks, relative paths, absolute paths, and duplicate basenames; spawn the validated absolute path.
- Protect loader and interpreter injection variables, including `LD_PRELOAD`, `LD_LIBRARY_PATH`, `PYTHONPATH`, and platform equivalents.

### D. Require a validated CWD
- Remove implicit parent-CWD inheritance; require a request CWD or a validated `default_cwd`; validate existence, type, canonical path, symlink policy, access permission, and containment in authorized roots.
- Fail the Security Posture when the CWD policy is empty or invalid; use the same result for discovery, posture, health, preview, and dispatch.

### E. Apply execution identity completely
- Fail startup when the configured user does not exist or cannot be applied; prohibit root as the execution identity.
- Define supplementary-group initialization or removal; apply groups, GID, and UID in a safe order; set child `HOME`, `USER`, `LOGNAME`, and `SHELL` consistently.
- Validate CWD and executable access under the final identity; add execution-identity validation to the Security Posture.

### F. Unify configuration and posture validation
- Apply defaults only when a key is absent; reject explicit zero, empty, negative, or `None` values according to each field's contract.
- Align accepted sandbox backend values with what the service actually supports; reject unknown keys.
- Update TOML comments and the configuration documentation source.

## Constraints
- Authorization, configuration, and identity failures fail closed; no warning-and-continue path may remain.
- Breaking change is intended: callers that relied on uncontracted commands, request-level `PATH`, inherited CWD, or an ignored execution user will be rejected; the issue must list them for the release note.
- Do not hand-edit generated documentation; change source Markdown, manifests, or generators.
- Do not copy deployed allowlist or path values into design documents (`skills/DESIGN.md` "No concrete configuration values").
- Persisted schemas are not touched, so `rules/persisted-schema-change.md` does not apply.

## Acceptance Criteria
- Preview, approval, policy, audit identity, and execution use one normalized argument vector (a test asserts the same object or equal value at each stage).
- A command without an argument contract cannot run.
- A request environment cannot change executable resolution, and the authorized binary equals the spawned binary.
- No command runs in an unvalidated inherited CWD.
- A configured execution identity cannot be silently ignored; startup fails instead.
- Parser, `ShellPolicy`, Security Posture, discovery, and service accept and reject the same configuration.
- Invalid explicit values are never silently defaulted, and unknown keys are rejected.
- Startup validation detects allowlist and contract drift.
- Updated tests enforce fail-closed behavior.

## Testing Expectations
- Unit tests for each normalization rejection, each missing-contract denial, `PATH` and loader-variable protection, executable resolution rules (symlink, relative, absolute, duplicate basename), CWD validation, identity application order and root prohibition, falsy-value handling, and unknown-key rejection.
- Replace the characterization tests that preserve unsafe behavior (they are removed in issues/20261202-145120_shellmcp006_shell-test-docs-cleanup.md only after this issue lands; this issue changes them as part of the same pull request when they contradict the new contract).
- Full validation per `rules/toolchain.md`; run `tests/mcp_servers/shell/` and the MCP discovery and health tests.

## Documentation Impact
Update the command-policy source documentation under `docs/22_mcp/` (intent, boundaries, failure behavior, the fail-closed list, and Needs Confirmation items), and the `config/shell_mcp_server.toml` comments. Describe the policy and consequences, not the current allowlist values. Generated aggregate documents are regenerated, not edited.

## Out of Scope
- General MCP dedup fail-open policy for retryable non-shell tools (a separate cross-cutting issue, see Dependencies).
- Audit Writer implementation and the Shell audit migration (issues/20261202-145117_shellmcp003_shell-audit-writer-events.md).
- Runtime Tool Registry diagnostics defects unrelated to shell execution.
- Typed outcome and error-code propagation (issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md).

## Dependencies
- Blocks issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md, issues/20261202-145117_shellmcp003_shell-audit-writer-events.md, issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md, issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md, and issues/20261202-145120_shellmcp006_shell-test-docs-cleanup.md.
- Builds on the archived `issues/done/20261117-224613_shellarg001_shellserver-allowlist-ignores-arguments.md`; re-read the current contract table before editing.
- Related: `issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md` also edits the shell `audit_log_path` field in `shell_models.py` and `shared/protocols/shell.py`; coordinate so the two do not conflict on the same lines (see issues/20261202-145117_shellmcp003_shell-audit-writer-events.md).

## Unresolved Questions
- 不明: the single public input form (`argv` only versus `command` only); the memo recommends `argv` only, which also changes the published tool schema and Agent approval preview.
- 不明: whether supplementary groups are initialized today (needs a read of the preexec helper).
- 不明: whether the sandbox backend values accepted by the parser, policy, posture, and service differ.
- 不明: location of the Shell MCP service unit, container definition, and capability settings; none was found in `init.d/` or `conf.d/`.
- 不明: whether a shared unknown-key validator for MCP server configuration already exists.

## AI Implementation Instruction
- Keep the change on the shell execution boundary; do not alter other MCP servers.
- Do not keep a warning-and-continue path for any validation listed here.
- Verify each "current behavior" claim against the file before editing; do not widen scope to outcome or audit work.
- Stop and report if the service unit or capability settings cannot be located, instead of inventing deployment files.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261202-145115
- **Related target files**: `scripts/mcp_servers/shell/shell_models.py`, `scripts/mcp_servers/shell/shell_service.py`, `scripts/mcp_servers/shell/shell_service_static_helpers.py`, `scripts/mcp_servers/shell/shell_tools.py`, `scripts/mcp_servers/shell/shell_server.py`, `scripts/shared/protocols/shell.py`, `config/shell_mcp_server.toml`
