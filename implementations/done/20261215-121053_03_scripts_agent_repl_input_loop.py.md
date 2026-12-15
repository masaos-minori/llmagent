## Goal
Replace the inline condition with the helper call (``REQ-001`, `REQ-004``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Replace the inline condition with the helper call. Not in scope: the other documents of this Plan.

## Assumptions
- The import is permitted: the import-linter contracts constrain only package roots and two `mcp_servers` rules; `agent.commands.mixin_base` loads only `agent.commands`, `agent.output_tags`, and `agent.commands.output_port`, so there is no cycle (Plan Step 2).
- Both expressions read `ctx.services_required`, skip on a `None` `tools` or id, and call `set_session_id(str(id))` once, so the replacement is behavior-neutral.
- The call stays after a successful `ctx.session.start()` and before `await self._repl_loop()`.
- The startup copy has no test today; the new test goes into `tests/agent/test_session_correlation_refresh.py`.

## Design decisions
- Reuse the shared helper; do not copy the condition a third time.

## Alternatives considered
Relocating the helper to a services module was rejected: the contract permits the import.

## Implementation
### Target file
`scripts/agent/repl_input_loop.py`

### Procedure
1. Add `from agent.commands.mixin_base import refresh_session_correlation` to the module-level imports (keep the import block sorted). 2. Replace the five-line `if ctx.services_required.tools is not None and ctx.session.session_id is not None: ... set_session_id(...)` block with `refresh_session_correlation(ctx)` at the same position. 3. Run `PYTHONPATH=scripts uv run lint-imports`.

### Method
Edit the file, then run the focused tests after each step.

### Details
Current lines `repl_input_loop.py:122-126`; the other `repl_input_loop` edits (residue Plan) are in other hunks.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_session_correlation_refresh.py tests/agent/services/test_session_transition.py tests/agent/test_session_restore.py tests/agent/test_repl.py -q`
- `uv run ruff check scripts tests`, `uv run mypy --no-namespace-packages scripts/agent/repl_input_loop.py scripts/agent/commands/mixin_base.py`, `PYTHONPATH=scripts uv run lint-imports`
- `rg -n "set_session_id" scripts/agent` shows one call site; `rg -n "outside the one-time startup wiring" scripts` returns nothing

## Completion criteria
- The change is applied and the validation commands pass.

## Out of Scope
- `session_transition.py` ordering, the HTTP transport's pinning, the id encoding, the `run()` error branches.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in this file | Completed | 20261215-182830 | 20261215-182830 | Step2 clean; Files: scripts/agent/repl_input_loop.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-182830 | 20261215-182830 |  |
| 3 | Update documentation: none expected (no hand-written document treats startup as an exception) | Completed | 20261215-182830 | 20261215-182830 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-004`
- **Source issue**: issues/20261214-102126_replrev008_dedup-session-correlation-refresh.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-115012_replrev008_dedup-session-correlation-refresh.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-121053
- **Related target files**: `scripts/agent/repl_input_loop.py`
