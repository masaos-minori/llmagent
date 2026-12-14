# Remove the five pure pass-through private wrappers from StartupOrchestrator

## Priority
Low

## Summary
Delete the five private methods in `StartupOrchestrator` (`scripts/agent/startup.py`) that only forward to a collaborator, and call the collaborator methods directly from the stage call sites. `run()` and the stage sequence keep their order and shutdown behavior unchanged.

## Background
The startup modules were split out of `startup.py` over several earlier refactorings (`issues/done/20260831-155933_refactor_008_startup_separation.md` and successors). The delegating wrappers were left in place when the collaborators (`McpServerStarter`, `StartupValidationPipeline`, `ReadinessReporter`, `PromptSetup`) were extracted. `issues/done/20261021-220515_star004_remove-dead-startuporchestrator._classify_memory_failure-method.md` set the precedent for removing startup delegate leftovers.

## Problem
Five wrappers contain a single delegation statement and no other logic (Explicit in code, Confidence: High):
- `_start_servers()` (line 167) -> `self._mcp_starter.start_servers()`
- `_verify_mcp_health()` (line 174) -> `self._mcp_starter.verify_health()`
- `_display_pipeline_results()` (line 215) -> `self._reporter.display_pipeline_results(pipeline)`
- `_report_readiness()` (line 219) -> `self._reporter.report_readiness(pipeline)`
- `_setup_prompt()` (line 223) -> `self._prompt_setup.setup_prompt()`

They add an indirection layer that hides which module owns each startup stage, and every test that exercises a stage must know both names.

## Reason for Change
Pass-through wrappers are dead indirection: they carry no behavior to preserve, and this repo already removed the equivalent `_classify_memory_failure` wrapper. Keeping them invites new code to grow logic into the wrong layer.

## Implementation Intent
Replace each `self._<wrapper>(...)` call site inside `StartupOrchestrator` (the `run()` stage sequence and the config-only stage) with the direct collaborator call, delete the wrapper definitions, and update the tests that monkeypatch wrapper names to patch the collaborator methods instead.

## Target Files or Areas
- `scripts/agent/startup.py` (wrapper definitions and their call sites)
- `tests/agent/test_startup_rollback.py` (`orch._start_servers = AsyncMock()`, `orch._setup_prompt = AsyncMock()` patches)
- `tests/agent/test_startup.py` (`startup._setup_prompt()` line 75, `startup._report_readiness(pipeline)` lines 605, 635, 660, and header comments lines 4, 44, 59, 566-573)

## Required Changes
- Call `self._mcp_starter.start_servers()`, `self._mcp_starter.verify_health()`, `self._reporter.display_pipeline_results(...)`, `self._reporter.report_readiness(...)`, and `self._prompt_setup.setup_prompt()` directly at the stage call sites.
- Delete the five wrapper methods.
- Update the listed test call/patch sites to the collaborator methods (e.g. patch `orch._mcp_starter.start_servers`).
- Update the stale comment references in `tests/agent/test_startup.py` headers that name the removed wrappers.

## Constraints
- Stage order, shutdown-event racing, and the rollback path (`shutdown_all()` on partial startup) must not change.
- Tests that mock a stage must still be able to inject failure at exactly the same point in the sequence (patch the collaborator method).

## Acceptance Criteria
- `StartupOrchestrator` defines none of `_start_servers`, `_verify_mcp_health`, `_display_pipeline_results`, `_report_readiness`, `_setup_prompt`.
- All existing startup tests pass unchanged in count and coverage (no test deleted outright).
- The rollback tests still prove `shutdown_all()` runs when a stage after server startup fails.

## Testing Expectations
- No new test behavior; adjusted existing tests: `tests/agent/test_startup.py`, `tests/agent/test_startup_rollback.py`.
- `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_rollback.py` then the full suite.
- `uv run ruff check` and `uv run mypy --no-namespace-packages` on `scripts/agent/startup.py`.

## Documentation Impact
`docs/23_agent/agent_02_runtime-architecture.md` describes the stage sequence by stage name, not private method names; verify no private wrapper name is quoted there and update only if one is.

## Out of Scope
- Reordering startup stages or changing rollback semantics.
- Removing collaborators that the wrappers delegate to.
- Any change to `McpServerStarter` internals (separate issue).

## Dependencies
- Shares `startup.py` edits with `issues/20261214-092815_startuprev009_merge-startup-prompt-setup.md`; whichever lands first, the other must be rebased onto it.
- N/A otherwise.

## Unresolved Questions
- Needs confirmation: whether any command or shutdown path calls these private methods from outside `StartupOrchestrator` (grep found only the call sites in `startup.py` and the tests listed).

## AI Implementation Instruction
Pure behavior-preserving removal: identical call order and identical exception handling. Patch collaborators in tests, not wrappers. Do not rename the collaborator public methods.

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` startup path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-092808
- **Related target files**: `scripts/agent/startup.py`, `tests/agent/test_startup_rollback.py`, `tests/agent/test_startup.py`
