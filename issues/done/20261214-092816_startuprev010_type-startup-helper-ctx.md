# Type the ctx parameters of startup helper classes as AgentContext

## Priority
Low

## Summary
Replace the `ctx: Any` annotations on `PromptSetup.__init__` (`scripts/agent/startup_prompt_setup.py:19`) and `ReadinessReporter.__init__` (`scripts/agent/startup_reporter.py:62`) with `AgentContext`, so mypy checks the startup helpers' use of the context instead of accepting any attribute.

## Background
Both modules import only what they need under `TYPE_CHECKING` (`CLIView`, `StartupValidationResult`) and take the context as `Any` (Explicit in code, Confidence: High). `uv run mypy --no-namespace-packages` passes on these files today precisely because `Any` suppresses all member checking; the sibling startup collaborators (`ComponentInitializer`, `StartupValidationPipeline`, `McpServerStarter`) all annotate `ctx: AgentContext`.

## Problem
`Any` at these two construction points erases the DI contract for the startup path: renames or type changes of `AgentContext` members used by prompt setup or readiness reporting (`ctx.conv`, `ctx.services_required`, `cfg` fields) become invisible to static checking until runtime (Strongly implied by code).

## Reason for Change
Two remaining `ctx: Any` sites are the last type holes in the startup module set; closing them makes the startup wiring uniformly typed and lets future context refactors (e.g. the config-loading extraction issue) see every consumer at once.

## Implementation Intent
Add `from agent.context import AgentContext` under the existing `TYPE_CHECKING` block in each module (no runtime import needed for annotation-only use with `from __future__ import annotations`), and annotate both `__init__` `ctx` parameters as `AgentContext`. Fix any member-access typing errors the change surfaces.

## Target Files or Areas
- `scripts/agent/startup_prompt_setup.py` (line 19)
- `scripts/agent/startup_reporter.py` (line 62)
- `scripts/agent/startup.py` (if the prompt-setup merge landed first, the site lives here instead)

## Required Changes
- Import `AgentContext` under `TYPE_CHECKING` in both modules.
- Change both `ctx: Any` parameters to `ctx: AgentContext`; drop the now-unused `Any` import if nothing else uses it.
- Resolve any newly reported member-access errors by correcting the access, not by re-widening to `Any`.

## Constraints
- Annotation-only change: no new runtime imports (keep the `TYPE_CHECKING` discipline; `agent.context` must not be imported at runtime by these helper modules).
- `ReadinessReporter`'s and `PromptSetup`'s behavior (including their tested defensive `services_required` handling) must not change.
- Tests construct these classes with `MagicMock` contexts: MagicMock satisfies arbitrary annotations at runtime, but if any test relies on `Any` for mypy-clean test code, adjust the test annotation rather than the production type.

## Acceptance Criteria
- `rg "ctx: Any" scripts/agent/startup*.py` matches nothing.
- `uv run mypy --no-namespace-packages` passes on both edited modules and `startup.py`.
- Existing `tests/agent/test_startup_prompt_setup.py` and readiness-reporter tests pass unchanged.

## Testing Expectations
- No new test behavior required; type-check evidence is the acceptance gate.
- `uv run ruff check` and `uv run mypy --no-namespace-packages` on the edited files.

## Documentation Impact
None required.

## Out of Scope
- Typing any other `Any` in `scripts/agent` outside these two startup helpers.
- Restructuring `ReadinessReporter`'s readiness aggregation logic.

## Dependencies
- Recommended order: land `issues/20261214-092815_startuprev009_merge-startup-prompt-setup.md` first so the `PromptSetup` side is typed directly in its merged home; this issue is still valid standalone.

## Unresolved Questions
- N/A: none.

## AI Implementation Instruction
Annotation-only edit plus import adjustments under `TYPE_CHECKING`. If mypy surfaces real member-access defects at these sites, report them as separate findings rather than silently fixing behavior.

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` startup path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-092816
- **Related target files**: `scripts/agent/startup_prompt_setup.py`, `scripts/agent/startup_reporter.py`, `scripts/agent/startup.py`
