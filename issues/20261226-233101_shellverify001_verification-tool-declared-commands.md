# Run target-repository verification through declared commands only

## Priority
Medium

## Summary
Implement the dedicated verification tool that ADR-022 approves: an MCP tool surface that runs, in a
target repository, only the verification commands the operator declared for that repository.

## Background
`Documented decision`: ADR-022 (DD-01, DD-08) chose a dedicated verification tool over widening the
`shell_run` argument contract, with per-declared-command approval. The design Plan
`plans/20261226-101126_shellexec001_execution-permission-design.md` named this issue as the
implementation unit for the tool itself.

## Problem
No execution path exists for an Agent to run tests in a repository it is modifying: the shipped
`shell_run` contract is deny-by-default and carries no notion of declared commands.

## Reason for Change
ADR-022 approved the design; the tool is the unit that turns the approved design into a usable path
without touching the `shell_run` contract.

## Implementation Intent
Add a verification tool (name and wire shape designed in the Plan for this issue) that resolves the
requested run against the operator-declared command list for the target repository, executes the
declared command through the existing sandbox contract, and returns captured output.

## Target Files or Areas
`scripts/mcp_servers/shell/`, `config/shell_mcp_server.toml`, `scripts/agent/tool_registry.py`

## Required Changes
- A new tool surface distinct from `shell_run`; the `shell_run` argument contract stays unchanged.
- Call-time resolution: a run executes only if its command matches an operator-declared entry for
  the target repository; anything else is refused as an authorization error (ADR-022 INV-01).
- A restricted target selector (for example a test path inside the target repository) validated
  against the declared command's shape; no arbitrary arguments.
- Refusal-on-missing behavior per ADR-022 DD-10 (backend `none` never permitted).

## Constraints
- The tool runs only under the coding profile (see `shellprofile001`); it is unreachable while that
  profile is off.
- Child-process execution reuses the existing sandbox contract and resource bounds (ADR-022 DD-06,
  DD-07).
- Every execution and its approval basis are audited (ADR-018 boundary).

## Acceptance Criteria
- A declared command runs; an undeclared command, altered arguments, or an out-of-repository target
  selector is refused with an authorization error.
- The `shell_run` contract tests are untouched and passing.

## Testing Expectations
Unit tests for declaration matching and refusal shapes; integration coverage gated on the sandbox
posture, mirroring `tests/integration/test_shell_firejail_isolation.py` skip shapes.

## Documentation Impact
`docs/22_mcp/` tool-surface docs gain the new tool; `tools/TOOL_DESCRIPTIONS.md` if a checker tool is
added.

## Out of Scope
Profile selection (`shellprofile001`), the declared-command configuration layout
(`shellrepo001`), and enforcement mechanisms for the unverified isolation elements
(`shellisolation001`).

## Dependencies
ADR-022; `shellprofile001` and `shellrepo001` land before this tool can be enabled end to end.

## Unresolved Questions
Whether the tool lives inside the shell-mcp server or as a separate server process (decide in the
Plan; ADR-007 transport rules apply either way).

## AI Implementation Instruction
Design the tool schema first in a Plan; do not widen `_COMMAND_ARG_CONTRACT` or
`command_allowlist` as a shortcut.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: issues/done/20261225-160711_shellexec001_execution-permission-design.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261226-101126_shellexec001_execution-permission-design.md
- **Source implementation procedure**: implementations/20261226-232019_01_docs_10_adr_adr_02_03__seq__shell-execution-permission-design.md.md
- **Generated at**: 20261226-233101
- **Related target files**: `scripts/mcp_servers/shell/`, `config/shell_mcp_server.toml`
