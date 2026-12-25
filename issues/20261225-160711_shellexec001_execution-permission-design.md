# Design execution permissions for running verification in a target repository

## Priority
High

## Summary
Decide how the Agent may run tests and checks in a repository it is modifying, and under which
isolation, path, argument, and approval rules. The outcome is an approved design; this issue does
not widen any permission by itself.

## Background
An Agent used to implement programs must run tests after it edits code. The current policy is
deny-by-default, and shipped settings deliberately refuse code-executing forms:

- `plans/done/20261207-022245_shellmcp001_shell-fail-closed-policy.md` (REQ-012) removed `pytest`
  from the shipped allowlist and kept its contract at deny-all.
- `plans/done/20261101-145910_shellprefix001_safe-prefix-approves-code.md` removed interpreters and
  test runners from approval auto-accept.

On 2026-12-25 the repository owner put command execution in a target repository on hold and asked
for the permission design to be handled as a separate issue.

## Problem
With the shipped configuration, the Agent cannot run tests through `shell_run`:

- `Explicit in code`: the `pytest` argument contract is `deny_all`, and `pytest` is not in
  `command_allowlist` (`config/shell_mcp_server.toml`).
- `Explicit in code`: `python` and `python3` accept only `--version`, `--help`, and `-h`, so `-m`
  and `-c` are refused (`_COMMAND_ARG_CONTRACT` in `scripts/mcp_servers/shell/shell_models.py`).
- `Explicit in code`: the only allowed working directory is `/opt/llm/storage`
  (`shell_cwd_allowed_dirs`), which is also the only write and delete directory of the file
  servers. Read access covers `/opt/llm`.

Lifting these limits means running code that the model may have written. The isolation that would
contain it is only partly shown:

- `Explicit in code`: the sandbox arguments are `--private`, `--net=none`, `--noroot`, plus
  `--blacklist=` entries for configured paths
  (`scripts/mcp_servers/shell/shell_sandbox_contract.py`). No argument makes the root read-only.
- `Documentation only`: `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` lists a read-only
  root, loopback isolation, and Unix socket isolation as required elements.
- `Needs confirmation`: `tests/integration/test_shell_firejail_isolation.py` skips these cases. Its
  docstrings record that a loopback listener could still be bound, that an existing host socket
  stayed reachable, that read-only root support is unconfirmed, and that the working directory seen
  inside the sandbox differed from the caller's. Check on the production host.

## Reason for Change
The next steps for coding use (edit, test, fix loops) cannot be verified without an execution path.
Adding one without a design would give model-written code the shell server's OS permissions, as far
as the isolation above does not stop it.

## Implementation Intent
Design first, then implement in follow-up work. Keep deny-by-default and keep the general-purpose
profile unchanged; any execution right belongs to a separate coding profile that an operator enables
explicitly. Treat repository code, its test configuration, and its plugins as untrusted input.

Compare at least these options and record the choice:

- Widen the `shell_run` argument contract for specific test invocations.
- Add a dedicated verification tool that runs only commands the operator declared per repository,
  with no model-supplied arguments beyond a restricted target selector. Assumption: this is the
  preferred direction because it keeps the general contract narrow.
- Run verification outside the Agent (for example CI) and only read the results.

## Target Files or Areas
- `config/shell_mcp_server.toml`
- `config/file_write_mcp_server.toml`
- `config/agent.toml`
- `scripts/mcp_servers/shell/`
- `scripts/agent/tool_policy.py`
- `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`
- `docs/10_adr/` (new or revised decision record)

## Required Changes
- State the threat model: what model-written and repository-provided code must not reach.
- Verify on the production host which isolation elements Firejail actually enforces.
- Decide the execution form (the options above) and the commands it may run.
- Decide where a target repository lives and which directories are readable and writable.
- Decide the OS user, resource limits, timeout, and network access.
- Decide the approval model for repeated test runs: per call, per session, or per declared command.
- Decide how the coding profile is selected and how it is kept off by default.
- Record the decision, and file implementation issues from it.

## Constraints
- The sandbox backend stays `firejail`; `none` is never permitted.
- Credential-shaped environment variables stay removed from child processes.
- The audit writer store, server configuration, and index directory stay invisible to commands.
- Every execution stays audited.
- The Agent must not be able to change its own permission configuration by writing files.

## Acceptance Criteria
- An approved decision record states the threat model, execution form, directories, identity,
  network policy, limits, and approval model.
- Each isolation element the design relies on has an executed (not skipped) test on the target
  host, or the design states why it does not rely on it.
- The design shows that the general-purpose profile gains no new right.
- The design states what happens when the sandbox or its required support is missing (refuse).
- Follow-up implementation issues exist, or the record states that execution is not adopted.

## Testing Expectations
Manual verification of isolation on the production host, with commands and results recorded. Code
tests belong to the follow-up implementation issues.

## Documentation Impact
Update required: intent, boundaries, constraints, failure behavior, and operational notes for
shell execution. Record unverified isolation elements as Needs Confirmation items.

## Out of Scope
- Enabling any command, directory, or approval rule before the design is approved.
- Context assembly, tool result truncation, and tool loop limits.
- The git and GitHub tool write policies.

## Dependencies
N/A: none (the open issues on 2026-12-25 concern repository scan and tooling checks, not shell
execution).

## Unresolved Questions
- Which repositories and languages must be supported? Assumption: Python repositories first.
- Does the production host's configuration match the repository's? `Operationally observed` on
  2026-12-25: `/opt/llm/config/shell_mcp_server.toml` differs (it lists `pytest` and sets the
  backend to `none`). Which file the running service reads is unconfirmed.
- May test runs need network or loopback access (for example local test servers)?
- Is per-call approval acceptable for an edit and test loop?

## AI Implementation Instruction
Produce the design and the isolation evidence only. Do not edit permission settings, argument
contracts, or approval rules. Report every element that could not be verified as unverified.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-160711
- **Related target files**: config/shell_mcp_server.toml, config/file_write_mcp_server.toml, config/agent.toml, scripts/mcp_servers/shell/, scripts/agent/tool_policy.py, docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md, docs/10_adr/
