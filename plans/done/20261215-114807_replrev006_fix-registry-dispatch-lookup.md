## Goal
- Stop `CommandRegistry.dispatch` from resolving all fifteen handlers on every input line, remove `Callable[..., Any]` and the `type: ignore[no-any-return]` from `scripts/agent/commands/registry.py`, and fix the module docstring inventory (it omits `/jobs`), without changing matching precedence or error rendering.

## Priority
Medium

## Scope
- **In-Scope**: `dispatch`, `_invoke_handler`, `_run_matched_command`, deletion of `_get_handler`, and the module docstring in `registry.py`; repoint the two `_get_handler` tests; add the fail-fast construction tests.
- **Out-of-Scope**: `_emit_command_error` semantics, the `/help` literal (the reserved-command Plan), the mixin constructors (the pass-through Plan), `CommandDef` and the aliases in `command_defs.py`, and any change to the `return True` and `return False` contracts.
- **Dependencies**: N/A: none. Sequencing-only: the reserved-command Plan and the pass-through initializer Plan also edit `registry.py`; land one at a time and rebase.

## Background
`dispatch` calls `self._get_handler(cmd)` for every entry of `_COMMANDS` before it tests whether the line matches (`registry.py:184-191`); `_get_handler` ends with `# type: ignore[no-any-return]` (`:93`); `_invoke_handler` and `_run_matched_command` take `Callable[..., Any]`; the module docstring lists the mixin groups without `/jobs`.

## Problem
Verification against the tree confirmed the per-line lookup, the suppression, and the docstring gap, and found that the Issue's chosen design would break existing tests. The Issue proposes building a name-keyed map of bound handlers in `__init__`; but three tests replace a handler on the registry instance after construction and then dispatch: `tests/agent/commands/test_command_registry_dispatch.py:52` and `:98` (`setattr(registry, "_cmd_mcp", AsyncMock(...))`) and `tests/agent/commands/test_command_def_sync.py:175` (`registry._cmd_compact = AsyncMock()`). A map captured at construction would call the original bound methods and those three tests would fail or, worse, run the real handler. The Issue's goal (no repeated lookup of unmatched commands, no `Any`) is met without a snapshot: match first, then resolve only the matched handler with `getattr` at call time, typed per `cmd.is_async`. `__init__` keeps its fail-fast validation untouched, and no test covers that contract today (`rg` finds none), so the regression tests the Issue asks for are added. Two smaller findings: the Issue counts 15 commands but `_COMMANDS` holds 14 (the docstring inventory still omits `/jobs`, which `_SessionMixin` owns, and `/help` is owned by the registry itself).

## Reason for Change
This is the REPL dispatch path: unmatched commands should cost a string comparison, and the handler contract should be typed without suppressions.

## Implementation Intent
Delete `_get_handler`. Make `dispatch` test the match first and then call `_run_matched_command(cmd, *args)`; make `_invoke_handler(self, cmd, *args)` resolve the handler by `getattr` into a local annotated `Callable[..., Awaitable[None]]` (async) or `Callable[..., None]` (sync) and call or await it. The aliases stay local; `command_defs.py` is not touched (decision for the Issue's open question: no behavioral gain from sharing them). Matching order, the boundary rule, the slicing, the blanket `except Exception`, the `TypeError` for non-str input, and the `False` fallback are unchanged.

## Requirements
- `REQ-001`: `dispatch` resolves a handler only for the matched command, at call time, so test-time replacement of a handler on the instance keeps working; `_get_handler` is deleted.
- `REQ-002`: `registry.py` contains no `Callable[..., Any]` and no `type: ignore`; sync and async handlers are typed `Callable[..., None]` and `Callable[..., Awaitable[None]]`.
- `REQ-003`: Matching precedence and boundary rule, argument slicing, the blanket `except Exception` rendering with `return True`, the `TypeError` for non-str input, and the `return False` fallback are byte-for-byte unchanged.
- `REQ-004`: The module docstring inventory names `/jobs` under `_SessionMixin`, names `/help` as registry-owned, and no longer cites `_get_handler`.
- `REQ-005`: `__init__` keeps raising `AttributeError` for an unknown handler name and `TypeError` for an `is_async` mismatch, and tests cover both; the two `_get_handler` tests are repointed to dispatch-based routing tests (`/reload` exact match, `/mcp` prefix match with arguments).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/commands/test_command_def_sync.py` | Modify | Repoint the two `_get_handler` tests and add the fail-fast tests | REQ-005; AC-3, AC-4 | `tests/agent/commands/test_command_def_sync.py:126-141,166-180` (checked in Step 2) | itself | Verified |
| `scripts/agent/commands/registry.py` | Modify | Lookup after match, typed handlers, docstring | REQ-001, REQ-002, REQ-003, REQ-004; AC-1, AC-2, AC-5 | `scripts/agent/commands/registry.py:10-20,66-93,127-152,172-193` (checked in Step 2) | `tests/agent/commands/test_command_def_sync.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/commands/test_command_registry_dispatch.py` | Replaces handlers after construction (`:52,:98`); must pass unchanged | REQ-001 |
| `tests/agent/commands/test_command_registry_consistency.py` | Asserts async and sync handler shapes; unaffected | REQ-003 |
| `tests/agent/commands/test_removed_commands.py` | Dispatch behavior of removed commands; must pass unchanged | REQ-003 |
| `scripts/agent/commands/command_defs.py` | `CommandDef` (name, prefix, is_async, handler); not edited | REQ-002 |
| `scripts/agent/repl_input_loop.py` | Consumes `dispatch` result for the unknown-command echo (`:299-306`) | REQ-003 |

## Acceptance Criteria
- AC-1: `rg -n "Callable\[\.\.\., Any\]|type: ignore|_get_handler" scripts/agent/commands/registry.py` returns no match and `rg -n "_get_handler" scripts tests` returns no match (REQ-001, REQ-002).
- AC-2: `uv run mypy --no-namespace-packages scripts/agent/commands` passes with no new suppression anywhere in the package (REQ-002).
- AC-3: `uv run pytest tests/agent/commands -q` passes; `test_command_registry_dispatch.py` and `test_removed_commands.py` pass unchanged and the only changed test nodes are the two repointed ones and the added fail-fast ones (REQ-003, REQ-005).
- AC-4: a `CommandDef` naming a missing handler raises `AttributeError` and one with a wrong `is_async` raises `TypeError` at construction, each covered by a test (REQ-005).
- AC-5: the docstring inventory contains `/jobs` and `/help`, and `uv run ruff check scripts tests` is clean (REQ-004).

## Tests
- Repoint `test_get_handler_exact_match` to a dispatch test that replaces `_cmd_reload` with a mock and asserts it is called once for `/reload` (REQ-005).
- Repoint `test_get_handler_prefix_command` to a dispatch test that replaces `_cmd_mcp` with an `AsyncMock` and asserts it is awaited with the stripped arguments for `/mcp status` (REQ-005).
- Add construction tests that patch `_COMMANDS` in `agent.commands.registry` with an unknown handler and with an `is_async` mismatch and assert `AttributeError` and `TypeError` (REQ-005).
- Add a test that dispatching an unmatched line resolves no handler (spy on `getattr` is not needed: assert `dispatch` returns `False` and no handler mock is called) (REQ-001).

## Documentation Impact
No document change expected (REQ-004): `rg -n "_get_handler" docs` finds nothing. The module docstring is the only inventory touched; the generated reference regenerates through the documentation gates (`rules/tool-gates.md`); edits follow `skills/python-documentation/SKILL.md`.

## Assumptions
- Resolving the handler at call time is behavior-neutral for production because `__init__` already proved the attribute exists and matches `is_async`; the only observable difference is that a missing attribute (impossible after validation) would now surface inside the command-boundary handler instead of escaping `dispatch`.
- Hot-path cost after the change is one `getattr` per dispatched command instead of up to 14 plus the comparisons; no benchmark is claimed.
- Overlap with the other Plans that edit `registry.py` is sequencing only; the hunks are disjoint (`_cmd_help` and the mixin imports versus the dispatch and typing hunks).
- Overlap on `scripts/agent/commands/registry.py` with the pass-through initializer Plan and the reserved-command Plan was judged compatible in Step 8b: they edit `_cmd_help` and mixin constructors, this one edits `dispatch`, the two handler helpers, and the module docstring; land one at a time and rebase.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: no unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/commands/test_command_def_sync.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/commands/registry.py` | Modify | High | 3 | High (96% single author) | not applicable (rsynced) |

## Design
Path A (two targets; a lookup and typing change on the dispatch path).

Architecture: no import-layer change (`Awaitable` comes from `collections.abc`, already imported for `Callable`); `PYTHONPATH=scripts uv run lint-imports` stays at 10 kept, 0 broken. Dependency graph: `rg -n "_get_handler|_invoke_handler|_run_matched_command" scripts tests docs tools` lists the three methods inside `registry.py` and the two tests. Consumer scan (a private method is deleted and two private signatures change): every consumer is a row.

Sketch (illustrative): `dispatch` loops over `_COMMANDS`, tests the match, and on a match returns `await self._run_matched_command(cmd, args)`; `_invoke_handler` does `if cmd.is_async: handler_async: Callable[..., Awaitable[None]] = getattr(self, cmd.handler); await handler_async(*args)` and the sync mirror.

Predictable fallout check: generated blocks - `_get_handler` was private and is not in the generated reference (verify after regeneration); pinned counts, module size (shrinks), skill size, and tool inventory are not affected.

Validation quality baseline (HEAD `655b82704`): `mypy --no-namespace-packages scripts/agent/commands` is clean (21 files); the package has one suppression, in `registry.py`. diff-cover: all changed production lines are on the dispatch path covered by the existing dispatch tests; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Tests first**
   - [ ] Repoint the two tests and add the fail-fast and unmatched-line tests; run them green against the current code where possible (REQ-005, REQ-001; `tests/agent/commands/test_command_def_sync.py`)
2. **Phase 2: Production change**
   - [ ] Delete `_get_handler`; match before lookup; type the handlers; fix the docstring (REQ-001, REQ-002, REQ-003, REQ-004; `scripts/agent/commands/registry.py`)
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the validation plan; the change is rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-001, REQ-002, REQ-003, REQ-004, REQ-005; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/commands/` | Unit | `uv run pytest tests/agent/commands -q` | Pass; dispatch and removed-command tests unchanged |
| `scripts/agent/commands/` | Static and contract | `uv run ruff check scripts tests`; `uv run mypy --no-namespace-packages scripts/agent/commands`; `PYTHONPATH=scripts uv run lint-imports` | Clean; no suppression left in `registry.py` |
| repository | Claim sweep | `rg -n "Callable\[\.\.\., Any\]|type: ignore|_get_handler" scripts/agent/commands/registry.py`; `rg -n "_get_handler" scripts tests` | No match |
| `scripts/agent/` | Suite and coverage | `uv run pytest tests/agent`; `rules/toolchain.md` section 7 sequence | Pass; at or above 90% |

## Risks
- **Risk**: reintroducing a construction-time snapshot later would break handler-replacing tests → **Mitigation**: the Plan records why a map was rejected and the repointed tests replace handlers on the instance.
- **Risk**: mypy rejects the local annotations on `getattr` results → **Mitigation**: assignment from `Any` to an annotated local is accepted; a suppression is not an allowed fallback (Issue Constraints).
- **Risk**: concurrent edits to `registry.py` by other Plans → **Mitigation**: land one at a time; hunks are disjoint.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: tests first (row 1) | Completed | — | 20261215-175115 |  |
| 2 | Phase 2: production change (row 2) | Completed | — | 20261215-175115 |  |
| 3 | Phase 3: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-120932_02_scripts_agent_commands_registry.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-102124_replrev006_fix-registry-dispatch-lookup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-114807
- **Evidence revision**: 655b8270437508799f4c3d4de5b6ca05b32c9cfb
- **Related target files**: `tests/agent/commands/test_command_def_sync.py`, `scripts/agent/commands/registry.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-005 | Issue Testing Expectations | `tests/agent/commands/test_command_def_sync.py` | 1 | AC-3, AC-4 | `tests/agent/commands/test_command_def_sync.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes; Step 2 found three tests that replace handlers after construction | `scripts/agent/commands/registry.py` | 2 | AC-1, AC-2, AC-5 | `tests/agent/commands/test_command_def_sync.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `scripts/agent/commands/registry.py` | 2 | AC-1, AC-2, AC-5 | `tests/agent/commands/test_command_def_sync.py` | Confirmed by repository evidence |
| REQ-003 | Issue Constraints | `scripts/agent/commands/registry.py` | 2 | AC-1, AC-2, AC-5 | `tests/agent/commands/test_command_def_sync.py` | Explicit in issue |
| REQ-004 | Issue Required Changes; Step 2 checked every handler's owning class | `scripts/agent/commands/registry.py` | 2 | AC-1, AC-2, AC-5 | `tests/agent/commands/test_command_def_sync.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-120932 -->
