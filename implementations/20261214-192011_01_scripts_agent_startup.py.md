## Goal
`REQ-001`: add `PromptSetup` to `scripts/agent/startup.py` unchanged in behavior and drop the import of the module procedure 02 deletes.

## Scope
**Release unit**: merge

## Assumptions
- Overlap judgment (Plan Assumptions): sequencing dependency with the startuprev002 Plan on `scripts/agent/startup.py` (its call-site edits; this document rebases onto them); compatible overlaps with the startuprev001, startuprev010 and startuprev011 Plans. Cite statements, not line numbers.
- Released together (unit `merge`): deleting the module breaks the test import until procedure 04 repoints it.
- `ctx: Any` is carried over as is; the startuprev010 Plan types it afterwards.

## Design decisions
- Place the class directly above `StartupOrchestrator`; keep `self._prompt_setup = PromptSetup(ctx, view)` as is.
- The class docstring absorbs the module docstring: `System prompt setup: resolve the initial prompt from the typed source.`

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives (fold the test file into `tests/agent/test_startup.py`, keep the module).

## Implementation
### Target file
`scripts/agent/startup.py`

### Procedure
Edit the imports and add one class in `scripts/agent/startup.py`.

### Method
1. Delete `from agent.startup_prompt_setup import PromptSetup`.
2. Add `from agent.prompt_source import load_prompt_source` (isort: after `agent.orchestrator`, before `agent.shared.health_models`).
3. Extend `from typing import TYPE_CHECKING, TypeVar` to include `Any`.
4. Add above `class StartupOrchestrator` the class `PromptSetup` (new) copied verbatim from `scripts/agent/startup_prompt_setup.py`: `__init__(self, ctx: Any, view: CLIView)` storing `_ctx` and `_view`, and `async def setup_prompt(self)` that reads `load_prompt_source().content(ctx.conv.system_prompt_name)`, sets `ctx.conv.system_prompt_content` and awaits `ctx.conv.replace_history([{"role": "system", "content": initial_prompt}])`, keeping its comment about the read boundary. Class docstring: `Owns the initial system prompt. System prompt setup: resolve the initial prompt from the typed source.`
5. `CLIView` is already imported under `TYPE_CHECKING` in this file; do not add a second import.

### Details
Do not change `setup_prompt()` behavior, the prompt-source error handling, or the memory-injection boundary. Do not type `ctx` here.

## Compatibility considerations
Importing `PromptSetup` from `agent.startup` becomes valid; importing it from the old module stops working after procedure 02 (the only importers are `startup.py` and the test file).

## Security considerations
N/A: the restriction and the fail-closed load stay unconditional on the production path; no new input or credential handling.

## Rollback considerations
N/A: revert the commit; the release unit members revert together.

## Validation plan
`uv run ruff check scripts/agent/startup.py && uv run mypy --no-namespace-packages && lint-imports`; `uv run pytest tests/agent/test_startup_prompt_setup.py tests/agent/test_startup.py tests/agent/test_startup_rollback.py` (with procedures 02-04 applied).

## Completion criteria
- `PromptSetup` is defined in `startup.py` with identical behavior; `startup.py` no longer imports `agent.startup_prompt_setup`; `agent.prompt_source` does not import `agent.startup` (no cycle).

## Out of Scope
Typing `ctx`, folding the test file into `test_startup.py`, merging other small modules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `PromptSetup` and fix imports (Method 1-5) in `scripts/agent/startup.py` | Pending | — | — | REQ-001 |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | after procedures 02-04 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (class lives in `startup.py`)
- **Source issue**: issues/20261214-092815_startuprev009_merge-startup-prompt-setup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-174918_startuprev009_merge-startup-prompt-setup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-192011
- **Related target files**: `scripts/agent/startup.py`
