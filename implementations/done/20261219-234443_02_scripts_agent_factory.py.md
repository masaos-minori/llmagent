## Goal

- Replace the stale wiring sentence in the `build_agent_context` docstring of `scripts/agent/factory.py` so it names the wiring the code actually performs: `ReplInputLoop.bind()`, called from `AgentREPL.run()` (REQ-002: the docstring must not name the removed `AgentREPL._init_components()`).

## Scope
**Release unit**: N/A: not part of a release unit

- **In-Scope**: one sentence of the `build_agent_context` docstring at `scripts/agent/factory.py:181`.
- **Out-of-Scope**: every other part of the docstring and the function body.

## Assumptions

- The real wiring is `self._input_loop.bind(self._cmds, self._orchestrator)` inside `async def run()` in `scripts/agent/repl.py` (`bind` call site verified at line 186, `async def run` at line 136, `def bind` at `scripts/agent/repl_input_loop.py:89`); the corrected sentence describes that path.
- No test asserts docstring text; the docstring checker `uv run python tools/check_docstrings.py` runs through `uv run python tools/run_validation_gates.py`, so the edit must keep the docstring parseable.

## Design decisions

- State the wiring by the call the reader can find: `AgentREPL.run()` calling `ReplInputLoop.bind()`, not by a method name.

## Alternatives considered

- N/A: single-sentence docstring fix; no behavioral alternative.

## Implementation
### Target file
`scripts/agent/factory.py`

### Procedure
1. Replace the sentence "CommandRegistry and Orchestrator are wired by AgentREPL._init_components() after this returns." with "CommandRegistry and Orchestrator are wired by `AgentREPL.run()` calling `ReplInputLoop.bind()` after this returns."

### Method
- One sentence replacement inside the docstring; the rest of the docstring and the function body stay unchanged.

### Details
- The current sentence is the second line of the paragraph at `scripts/agent/factory.py:180-181` ("CommandRegistry and Orchestrator are wired / by AgentREPL._init_components() after this returns."); the replacement may rewrap within the same paragraph.

## Compatibility considerations

- N/A: docstring text only; `tools/check_plan_citations.py` on the Plan reports no drift for the `scripts/agent/repl.py:186` wiring citation.

## Security considerations

- N/A: docstring text only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `rg -n "_init_components" scripts/agent/factory.py` reports no match (Plan Phase 3).
- `uv run python tools/check_docstrings.py` through `uv run python tools/run_validation_gates.py` reports no finding for `scripts/agent/factory.py`.
- `uv run python tools/detect_stale_references.py` on this document stays clean after the edit.

## Completion criteria

- The `build_agent_context` docstring names `ReplInputLoop.bind()` called from `AgentREPL.run()`, no active `scripts/` file references `_init_components()`, and the docstring checker passes.

## Out of Scope

- `docs/*.md` updates: the wiring claim is documented in code docstrings only; the Plan names no `docs/` target.
- Archived documents that mention `_init_components`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the stale wiring sentence in the docstring | Completed | 20261220-080818 | 20261220-080818 | Changed files: `scripts/agent/factory.py`; no active `scripts/` reference to `_init_components` remains |
| 2 | Add or update tests per Validation plan | N/A | — | — | No test asserts docstring text |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-081920 | 20261220-081920 | ruff clean; end-of-batch coverage run + diff-cover pending |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | No `docs/` change for this row |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (factory docstring names the real wiring)
- **Source issue**: `issues/20261219-215118_replrev001_stale-runtime-error-text.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261219-231518_replrev001_stale-runtime-error-text.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-234443
- **Related target files**: `scripts/agent/factory.py`
