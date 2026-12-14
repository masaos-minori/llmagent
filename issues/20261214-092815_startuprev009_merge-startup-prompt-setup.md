# Merge startup_prompt_setup.py into startup.py (sub-2KB module consolidation)

## Priority
Low

## Summary
Fold the 1023-byte `scripts/agent/startup_prompt_setup.py` (one class, one method, one importer) into `scripts/agent/startup.py`, and repoint its test file. This is the actionable outcome of the sub-2KB file-consolidation review of the startup path.

## Background
`PromptSetup` was extracted into its own module during the startup separation (`issues/done/20260831-155933_refactor_008_startup_separation.md` era). Today the module contains only `class PromptSetup` with `__init__(ctx, view)` and `setup_prompt()` resolving the initial prompt through `agent.prompt_source`. `startup.py` imports it at line 23 and constructs it at line 70; no other module or test imports `agent.startup_prompt_setup`.

## Problem
A separate file for a single internal collaborator adds a module, an import, and a test-file indirection without any boundary benefit: its only client is `StartupOrchestrator` itself (Explicit in code, Confidence: High). Reviewing the startup path now requires reading a 1 KB file to understand one stage.

Consolidation review of the other sub-2KB files in `scripts/agent/` (the task's required 2KB check), with reasons for not merging:
- `__init__.py` (107 B), `shared/__init__.py` (266 B): package markers, not mergeable.
- `__main__.py` (300 B): process entry point, must stay separate for `python -m agent`.
- `output_tags.py` (777 B): leaf tag constants imported by many runtime modules (`tool_output.py`, `tool_result_formatter.py` and others); merging into any one consumer would invert the dependency direction.
- `shared/enums.py` (192 B), `shared/exceptions.py` (274 B): shared-layer vocabulary modules; `exceptions.py` is about to gain `StartupInterrupted` from the circular-import issue; both stay.

## Reason for Change
The user-mandated consolidation review for 2KB-or-smaller files; `startup_prompt_setup.py` is the only candidate whose merge is net-positive.

## Implementation Intent
Move `PromptSetup` (and its module docstring content as a class docstring note) into `startup.py`, delete the source file, and update `tests/agent/test_startup_prompt_setup.py` (101 lines) to import from `agent.startup` — either as a renamed test module or folded into `tests/agent/test_startup.py`, keeping every existing test.

## Target Files or Areas
- `scripts/agent/startup_prompt_setup.py` (deleted)
- `scripts/agent/startup.py` (new home of `PromptSetup`)
- `tests/agent/test_startup_prompt_setup.py` (repointed or merged into `tests/agent/test_startup.py`)
- `scripts/agent/prompt_source.py` line 6 (docstring cross-reference to `agent.startup_prompt_setup`)

## Required Changes
- Copy `PromptSetup` into `startup.py` unchanged in behavior; keep its `TYPE_CHECKING` imports style consistent with `startup.py`.
- Delete `scripts/agent/startup_prompt_setup.py` and its import in `startup.py`.
- Repoint test imports; if the test file is folded into `test_startup.py`, preserve all test names/coverage.
- Update the `prompt_source.py` docstring cross-reference to the new location.

## Constraints
- `setup_prompt()` behavior (prompt resolution via `agent.prompt_source`, prompt-source error handling) must not change.
- `ctx: Any` on `PromptSetup.__init__` may be carried over as-is; the typing fix is a separate issue (do not combine in this change).
- Docs gate: `docs/23_agent/agent_13_reference-api-generated.md` must be regenerated after the module deletion.

## Acceptance Criteria
- `scripts/agent/startup_prompt_setup.py` no longer exists; `rg "startup_prompt_setup"` matches nothing except historical documents under `issues/done/` and `plans/`.
- All tests from `tests/agent/test_startup_prompt_setup.py` still exist and pass (same count).
- `PromptSetup` lives in `agent.startup`.

## Testing Expectations
- Repointed existing tests, no new behavior. Full suite plus `uv run ruff check` and `uv run mypy --no-namespace-packages` on `startup.py`.
- Docs reference-API regeneration check (stale-claim gate) over the deleted module.

## Documentation Impact
Regenerate `docs/23_agent/agent_13_reference-api-generated.md`. Verify `docs/23_agent/agent_02_runtime-architecture.md` and `agent_10_01` reference the stage, not the deleted module path; update only if a module path is quoted.

## Out of Scope
- Merging `output_tags.py`, `shared/enums.py`, `shared/exceptions.py`, `__init__.py`, `__main__.py` (reasons above).
- Behavior changes to prompt resolution or the memory-injection boundary (`issues/done/20261115-214901_startrev001_memory-prompt-injection-boundary.md` design stays).

## Dependencies
- Shares `startup.py` edits with `issues/20261214-092808_startuprev002_remove-startup-wrapper-methods.md` (land order: either first, second rebases).
- `issues/20261214-092816_startuprev010_type-startup-helper-ctx.md` is cleaner if this merge lands first.

## Unresolved Questions
- Whether `tests/agent/test_startup_prompt_setup.py` should survive as its own file (importing from `agent.startup`) or be folded into `test_startup.py`: implementer's judgment; keeping it as a separate file is the lower-risk default.

## AI Implementation Instruction
Move the class verbatim; file deletion plus import repointing only. Keep the test file's per-test bodies intact.

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` startup path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-092815
- **Related target files**: `scripts/agent/startup_prompt_setup.py`, `scripts/agent/startup.py`, `tests/agent/test_startup_prompt_setup.py`, `scripts/agent/prompt_source.py`
