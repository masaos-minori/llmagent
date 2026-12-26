# Define the target-repository root and declared-command layout

## Priority
Medium

## Summary
Design and implement the configuration layout ADR-022 DD-04 and DD-08 need: a dedicated
operator-declared target-repository root, the per-repository declared verification commands, and the
`shell_cwd_allowed_dirs` extension that authorizes the target-repository working directory.

## Background
`Documented decision`: ADR-022 states a target repository lives under a dedicated writable root the
operator declares in the shell-mcp configuration, not under `/opt/llm/storage`, and that the operator
declares verification commands per repository. The design Plan
`plans/20261226-101126_shellexec001_execution-permission-design.md` named this issue as that unit.

## Problem
Today the only allowed working directory is `/opt/llm/storage`, the file servers' write directory, and
no configuration surface expresses "this repository is a verification target with these commands."

## Reason for Change
ADR-022 requires the target root to be separate from the file servers' directory and the declared
commands to be configuration-owned, outside anything an execution can write (DD-11).

## Implementation Intent
Extend the shell-mcp configuration with a target-repository registry: root path, per-repository
command declarations, and the isolated host paths passed to the sandbox contract as `--blacklist=`
values.

## Target Files or Areas
`config/shell_mcp_server.toml`, `scripts/mcp_servers/shell/shell_models.py` (configuration loading)

## Required Changes
- A configuration section naming the target root and per-repository declared commands (validation:
  root outside `/opt/llm/storage`, paths absolute, declarations non-empty).
- The authorized-cwd allowlist extended to target-repository paths only through this configuration
  (the shipped `/opt/llm/storage` entry keeps its meaning).
- The isolated host paths (audit writer store, server configuration, index directory) stay
  configuration-owned and are passed through the existing contract prefix.

## Constraints
- The shipped deny-by-default values stay unchanged; a deployment opts in by declaring a root.
- No new writable directory exists when no root is declared (default posture identical to today).

## Acceptance Criteria
- With no target root configured, every shipped check behaves exactly as today.
- With a root configured, cwd authorization accepts the target paths and the blacklist set covers the
  isolated paths.

## Testing Expectations
Configuration validation unit tests (malformed roots, overlap with `/opt/llm/storage` rejected);
config-check conformance entries for the new keys.

## Documentation Impact
`docs/22_mcp/mcp_05_01_access-control-and-allowlists.md` and `docs/22_mcp/mcp_05_02_auth-profiles-and-
sandboxing.md` gain the configuration description.

## Out of Scope
The verification tool (`shellverify001`), profile selection (`shellprofile001`), and isolation
mechanisms (`shellisolation001`).

## Dependencies
ADR-022.

## Unresolved Questions
Whether multiple target repositories are supported from the first implementation (ADR-022 does not
limit the count; decide in the Plan).

## AI Implementation Instruction
Keep the default (unconfigured) posture byte-for-byte identical to today's shipped behavior.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: issues/done/20261225-160711_shellexec001_execution-permission-design.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261226-101126_shellexec001_execution-permission-design.md
- **Source implementation procedure**: implementations/20261226-232019_01_docs_10_adr_adr_02_03__seq__shell-execution-permission-design.md.md
- **Generated at**: 20261226-233103
- **Related target files**: `config/shell_mcp_server.toml`, `scripts/mcp_servers/shell/shell_models.py`
