# Check shell_run auto-approval paths against the request working directory

## Priority
Medium

## Summary
The auto-approval path check for `shell_run` resolves relative paths against the Agent process
directory, not the directory the command runs in. Make the check use the same base and the same
resolved form for every comparison, and prompt when the base cannot be trusted.

## Background
`shell_run` has the `ADMIN` tier. `tool_policy._shell_run_risk()` lowers it to no-prompt when the
executable matches a safe prefix, every path candidate stays inside `allowed_root` and outside
the protected paths, and the flags match the safe shape. The request model also carries `cwd`,
and the shell server runs the command in `cwd` or `default_cwd`
(`mcp_servers/shell/shell_execution_plan.py`, `resolve_plan_cwd`).

## Problem
`Explicit in code` (`_check_positional_args` and `_shell_run_risk` in
`scripts/agent/tool_policy.py`):

- `Path(pos).resolve()` uses the Agent process directory. `args["cwd"]` is never read.
  `shell_run` declares no resource scope keys, so `check_allowed_root()` does not check `cwd`.
- The protected-path test is `pos.startswith(p)` on the raw token, so a relative or
  non-normalized spelling of a protected path does not match.
- A command with no path candidate (for example `find` alone) is not checked against any
  directory.

Reproduced on 2026-12-25 with `allowed_root` set to a temporary directory:

- `argv=["cat","link"]`, `cwd=<root>/work` (where `link` points outside the root): no prompt.
- `argv=["cat","link"]`, `cwd="/etc"`: no prompt.
- `argv=["find"]`, `cwd="/etc"`: no prompt.
- With `<root>/work/` protected: `../work/x` and `<root>//work/x` get no prompt.

## Reason for Change
The approval gate reports a command as confined when it did not check the files the command
reads. With the repository configuration the gap is latent: the server `command_allowlist`
(`python`, `python3`, `git`, `ruff`, `mypy`) shares no entry with
`approval_shell_safe_prefixes`. It opens as soon as an operator allows one of those commands on
the server.

## Implementation Intent
Decide auto-approval from the effective working directory: resolve path candidates against it,
require it to be inside `allowed_root` and outside protected paths, and compare resolved paths.
The Agent does not know the server `default_cwd`, so an omitted `cwd` must not be assumed.

## Target Files or Areas
- `scripts/agent/tool_policy.py`
- `tests/agent/test_tool_policy.py`
- `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md`

## Required Changes
- Add failing tests for the reproduced cases first.
- Resolve relative candidates against the request `cwd`; prompt (HIGH) when `cwd` is absent,
  unresolvable, outside `allowed_root`, or protected.
- Compare protected paths against the resolved path as well as the raw token.

## Constraints
- Only tighten: no call that prompts today may become auto-approved.
- Keep the deny-by-default shape rules unchanged.

## Acceptance Criteria
- Every reproduced case above returns HIGH.
- A safe command with a valid `cwd` inside `allowed_root` and an inside target still returns
  no-prompt.

## Testing Expectations
`uv run pytest tests/agent`, ruff, mypy.

## Documentation Impact
Update required: state which directory the auto-approval check uses and that an omitted `cwd`
prompts.

## Out of Scope
- Widening any command, argument contract, or safe prefix.
- Shell server policy and sandbox settings.

## Dependencies
N/A: none. Related design work: `issues/20261225-160711_shellexec001_execution-permission-design.md`.

## Unresolved Questions
- Assumption: prompting on every call that omits `cwd` is acceptable.
- `Needs confirmation`: whether the production server allowlist already contains a safe-prefix
  command.

## AI Implementation Instruction
Fail closed. Do not weaken any existing refusal.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-235850
- **Related target files**: `scripts/agent/tool_policy.py`, `tests/agent/test_tool_policy.py`, `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md`
