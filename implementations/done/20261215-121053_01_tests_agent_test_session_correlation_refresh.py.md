## Goal
Add the startup-path tests (``REQ-003``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Add the startup-path tests. Not in scope: the other documents of this Plan.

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
`tests/agent/test_session_correlation_refresh.py`

### Procedure
1. Build a `MagicMock` context as `_make_corr_ctx` does and a `ReplInputLoop(ctx, MagicMock(), shutdown_event=None)` (as `tests/agent/test_repl_error_handling.py:97` does). 2. Patch `_repl_loop` with an `AsyncMock` and `await loop.run(lambda: None)`. 3. Assert `ctx.services_required.tools.set_session_id` is called once with the session id as a string. 4. Add two no-op cases: session id `None`, and `tools` `None`. 5. Run them green against the current inline code first.

### Method
Edit the file, then run the focused tests after each step.

### Details
Existing helper tests at lines `:34-60`; the new tests live in a new class `TestStartupCorrelation` (new).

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
| 1 | Apply the change in this file | Completed | 20261215-182830 | 20261215-182830 | Step2 clean; Files: tests/agent/test_session_correlation_refresh.py (TestStartupCorrelation, 3 tests) |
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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261214-102126_replrev008_dedup-session-correlation-refresh.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-115012_replrev008_dedup-session-correlation-refresh.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-121053
- **Related target files**: `tests/agent/test_session_correlation_refresh.py`
