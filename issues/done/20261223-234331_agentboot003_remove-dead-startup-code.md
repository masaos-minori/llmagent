# Remove unused startup status code and leftover wiring

## Priority
Low

## Summary
Several startup helpers, branches, and result types are used only by tests or never reached.

## Background

- `rg -n 'add_skipped|fatal_messages' scripts tests` shows definitions and tests only, so no startup check records `SKIPPED` and the reporter's skipped count is always 0. `StartupValidationResult.warning_messages` also has no production caller.
- The FATAL branch of `_record_rag_unverified` is not removed: it is the consumer of the single ADR-004 severity policy point `_rag_unverified_status`, documented in `agent_10_01` and pinned by `test_the_policy_point_alone_decides_the_severity`.
- In `factory.py`, `LlmClientResult` and `ToolExecutorResult` are used once each, `_build_audit_client` ignores its argument, and the module docstring says `CommandRegistry` and `Orchestrator` remain on `AgentREPL` although `ComponentInitializer` constructs them. The `ReplInputLoop.bind()` call named in `build_agent_context` still exists.
- `StartupBanner.n_tools`, `StartupOrchestrator.run`, and `ComponentInitializer.initialize` guard against values that are always set.
- `OutputTag.SKIPPED` is used by `tool_output.py` and stays.

## Problem
Dead branches and stale docstrings make the startup sequence read as more complex than it is.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the dead members and branches, simplify the factory, and fix the docstrings.

## Target Files or Areas
- `scripts/agent/shared/health_models.py`
- `scripts/agent/startup_reporter.py`
- `scripts/agent/factory.py`
- `scripts/agent/startup_banner.py`
- `scripts/agent/startup.py`
- `scripts/agent/startup_component_init.py`

## Required Changes

- Remove `add_skipped`, `fatal_messages`, `StartupValidationResult.warning_messages`, `StartupCheckStatus.SKIPPED`, and the reporter's skipped branches and count.
- Inline the two single-use result types, drop the unused parameter, and correct the factory docstrings.
- Remove the unreachable guards, passing `cmds` and `orchestrator` as return values instead of optional attributes, and update the tests that set those attributes.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- `vulture` and `rg` show no production reference to a removed name.
- Startup output keeps its fatal and warning content.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact

Remove the `SKIPPED` status from `agent_10_01`, `agent_10_04`, and `mcp_06_09`; update the registry manifest and generated reference. ADR-004 lists removing the status enum as out of its scope and is not changed.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions

N/A: none

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-234331
- **Related target files**: `scripts/agent/shared/health_models.py`, `scripts/agent/startup_reporter.py`, `scripts/agent/factory.py`, `scripts/agent/startup_banner.py`, `scripts/agent/startup.py`, `scripts/agent/startup_component_init.py`
