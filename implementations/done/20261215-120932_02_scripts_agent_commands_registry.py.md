## Goal
Resolve the handler only for the matched command, type it, fix the docstring (``REQ-001`, `REQ-002`, `REQ-003`, `REQ-004``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Resolve the handler only for the matched command, type it, fix the docstring. Not in scope: the other documents of this Plan.

## Assumptions
- A construction-time handler map was rejected: three tests replace handlers on the instance after construction (`test_command_registry_dispatch.py:52,98`, `test_command_def_sync.py:175`), so the handler must be resolved at call time, for the matched command only.
- `_COMMANDS` holds 14 entries; `/help` is owned by `CommandRegistry` itself, `/jobs` by `_SessionMixin`.
- Matching order, boundary rule, argument slicing, the blanket `except Exception` rendering with `return True`, the `TypeError` for non-str input, and the `False` fallback are unchanged.
- The aliases stay local to `registry.py`; `command_defs.py` is not touched.

## Design decisions
- Resolve at call time for the matched command only; type the two handler shapes without `Any`.

## Alternatives considered
A name-keyed map built in `__init__` was rejected (breaks handler-replacing tests).

## Implementation
### Target file
`scripts/agent/commands/registry.py`

### Procedure
1. Complete the companion tests first. 2. Delete `_get_handler` (lines 86-93). 3. Change `_invoke_handler(self, cmd, *args)` and `_run_matched_command(self, cmd, *args)`: inside `_invoke_handler`, when `cmd.is_async` do `async_handler: Callable[..., Awaitable[None]] = getattr(self, cmd.handler)` and `await async_handler(*args)`, otherwise `sync_handler: Callable[..., None] = getattr(self, cmd.handler)` and `sync_handler(*args)`. 4. In `dispatch`, drop the per-iteration `handler = self._get_handler(cmd)` and call `_run_matched_command(cmd, args)` or `_run_matched_command(cmd)` only after the match test. 5. Import `Awaitable` from `collections.abc` beside `Callable`; remove `Any` from the `typing` import only if unused (the pass-through Plan may already have decided; check). 6. Update the module docstring inventory: add `/jobs` to the `_SessionMixin` line, name `/help` as registry-owned, fix the indentation of the two misaligned lines, and replace `_get_handler()` in the ownership paragraph with the new helpers. 7. Do not add `type: ignore`.

### Method
Edit the file, then run the focused tests after each step.

### Details
Current lines `registry.py:10-20,66-93,127-152,172-193`. Matching code is unchanged; only the lookup moves. The handler lookup now happens inside the command-boundary `try`, an impossible-after-validation difference recorded in the Plan.

### Companion test files
- `tests/agent/commands/test_command_def_sync.py`
  - Procedure: Repoint `test_get_handler_exact_match` and `test_get_handler_prefix_command` to dispatch tests: replace `_cmd_reload` with a mock and assert it is called once for `/reload`; replace `_cmd_mcp` with an `AsyncMock` and assert it is awaited with `"status"` for `/mcp status`. Add construction tests that patch `agent.commands.registry._COMMANDS` with an unknown handler name (expect `AttributeError`) and with an `is_async` mismatch (expect `TypeError`), and a test that an unmatched line returns `False` and calls no handler mock.
  - Validation: `uv run pytest tests/agent/commands/test_command_def_sync.py tests/agent/commands/test_command_registry_dispatch.py tests/agent/commands/test_removed_commands.py -q` passes.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/commands -q` (dispatch and removed-command tests pass unchanged)
- `uv run ruff check scripts tests`, `uv run mypy --no-namespace-packages scripts/agent/commands`, `PYTHONPATH=scripts uv run lint-imports`
- `rg -n "Callable\[\.\.\., Any\]|type: ignore|_get_handler" scripts tests`

## Completion criteria
- The change is applied and the validation commands pass.

## Out of Scope
- `_emit_command_error`, the `/help` literal (reserved-command Plan), mixin constructors (pass-through Plan), `command_defs.py`.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in this file | Completed | 20261215-175115 | 20261215-175115 | Step2 clean; Files: scripts/agent/commands/registry.py, tests/agent/commands/test_command_def_sync.py (the new construction and routing tests pass against the old code too; they pin behavior the change must keep) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-175115 | 20261215-175115 |  |
| 3 | Update documentation: the module docstring inside this document; no other document names `_get_handler` | Completed | 20261215-175115 | 20261215-175115 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`
- **Source issue**: issues/20261214-102124_replrev006_fix-registry-dispatch-lookup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-114807_replrev006_fix-registry-dispatch-lookup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-120932
- **Related target files**: `scripts/agent/commands/registry.py`, `tests/agent/commands/test_command_def_sync.py`
