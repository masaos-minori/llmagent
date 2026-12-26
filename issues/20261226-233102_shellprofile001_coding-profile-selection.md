# Add coding-profile selection to the Agent tool policy

## Priority
Medium

## Summary
Give `scripts/agent/tool_policy.py` the coding-profile concept ADR-022 requires: a separate profile
selected by an explicit operator configuration action, off by default, that carries the target-
repository execution right and which the general-purpose profile never gains.

## Background
`Documented decision`: ADR-022 (DD-09, INV-02) states the execution right belongs to a coding
profile and that `tool_policy.py` has no profile-selection concept today. The design Plan
`plans/20261226-101126_shellexec001_execution-permission-design.md` named this issue as that unit.

## Problem
Without profile selection there is no place to attach the execution right: today every Agent caller
gets the same tool visibility, so any new execution tool would reach the general-purpose profile.

## Reason for Change
ADR-022 approved a separate coding profile as the gate for target-repository execution.

## Implementation Intent
Introduce a profile concept in the Agent-side permission model: the general-purpose profile keeps
today's tool visibility; a coding profile additionally exposes the verification tool and is enabled
only by an explicit operator configuration action.

## Target Files or Areas
`scripts/agent/tool_policy.py`, `config/agent.toml`, Agent startup wiring

## Required Changes
- Profile selection read from configuration at startup; default stays general-purpose (ADR-022
  INV-02).
- Enabling the coding profile is never a file write inside any directory the Agent can write
  (ADR-022 INV-04, DD-11).
- The coding profile's enabling precondition (dedicated execution identity, declared target root) is
  checked at startup; an unmet precondition keeps the profile off and reports it.

## Constraints
- No change to the shipped allowlists, argument contracts, or cwd allowlists.
- Profile state must stay auditable (which profile served a turn).

## Acceptance Criteria
- With default configuration, tool visibility is byte-for-byte today's.
- Enabling the coding profile exposes the verification tool and nothing else new.

## Testing Expectations
Unit tests for selection defaults, precondition gating, and visibility differences; a startup
validation case for an unmet precondition.

## Documentation Impact
`docs/22_mcp/mcp_05_01_access-control-and-allowlists.md` and the Agent configuration docs gain the
profile description.

## Out of Scope
The verification tool itself (`shellverify001`), the declared-command layout (`shellrepo001`), and
isolation mechanisms (`shellisolation001`).

## Dependencies
ADR-022; `shellrepo001` (target root declaration) and `shellisolation001` (execution identity)
supply the preconditions this profile gates on.

## Unresolved Questions
Whether profiles are a config key in `config/agent.toml` or a per-workflow setting (decide in the
Plan).

## AI Implementation Instruction
Keep the default path unchanged; write the visibility tests against today's shipped behavior first.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: issues/done/20261225-160711_shellexec001_execution-permission-design.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261226-101126_shellexec001_execution-permission-design.md
- **Source implementation procedure**: implementations/20261226-232019_01_docs_10_adr_adr_02_03__seq__shell-execution-permission-design.md.md
- **Generated at**: 20261226-233102
- **Related target files**: `scripts/agent/tool_policy.py`, `config/agent.toml`
