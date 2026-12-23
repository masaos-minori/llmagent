# Remove unused startup status code and leftover wiring

## Priority
Low

## Summary
Several startup helpers, branches, and result types are used only by tests or never reached.

## Background
- `rg -n 'add_skipped|fatal_messages' scripts tests` shows definitions and tests only; `StartupValidationResult.warning_messages` has no production caller, so the skipped count is always 0.
- The FATAL branch of `_record_rag_unverified` is reachable only by patching a helper that returns WARNING or raises.
- In `factory.py`, `LlmClientResult` and `ToolExecutorResult` are used once each, `_build_audit_client` ignores its argument, and docstrings describe a `bind()` wiring that `ComponentInitializer` replaced.
- `StartupBanner.n_tools`, `StartupOrchestrator.run`, and `ComponentInitializer.initialize` guard against values that are always set.

## Problem
Dead branches and stale docstrings make the startup sequence read as more complex than it is.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the dead members and branches, simplify the factory, and fix the docstrings.

## Target Files or Areas
- `scripts/agent/shared/health_models.py`
- `scripts/agent/startup_reporter.py`
- `scripts/agent/startup_validation.py`
- `scripts/agent/factory.py`
- `scripts/agent/startup_banner.py`
- `scripts/agent/startup.py`

## Required Changes
- Remove the unused result members, the skipped branches, and the unreachable FATAL branch.
- Inline the two single-use result types and drop the unused parameter.
- Remove the unreachable guards and correct the docstrings.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- `vulture` and `rg` show no production reference to a removed name.
- Startup output keeps its fatal and warning content.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update the startup status table and summary description in `docs/23_agent/`.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
- Exact module names of the banner and orchestrator are to be confirmed during planning.

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-234331
- **Related target files**: `scripts/agent/shared/health_models.py`, `scripts/agent/startup_reporter.py`, `scripts/agent/startup_validation.py`, `scripts/agent/factory.py`, `scripts/agent/startup_banner.py`, `scripts/agent/startup.py`
