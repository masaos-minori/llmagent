## Goal
- Replace the inline copy of the MCP correlation-id rule in `ReplInputLoop.run` with a call to `refresh_session_correlation`, correct that helper's docstring so it no longer carves out the startup path, and add the first test that covers the startup copy.

## Priority
Low

## Scope
- **In-Scope**: one call in `scripts/agent/repl_input_loop.py`; the docstring of `refresh_session_correlation` in `scripts/agent/commands/mixin_base.py`; one startup-path test in `tests/agent/test_session_correlation_refresh.py`.
- **Out-of-Scope**: `session_transition.py` ordering, the HTTP transport's own session pinning, the id encoding, and the `run()` error branches around `ctx.session.start()`.
- **Dependencies**: N/A: none. Sequencing-only: the input-loop residue Plan and other Plans that edit `repl_input_loop.py` use disjoint hunks; land one at a time and rebase.

## Background
`scripts/agent/repl_input_loop.py:122-126` writes `if tools is not None and session_id is not None: tools.set_session_id(str(session_id))` after `ctx.session.start()` succeeds; `scripts/agent/commands/mixin_base.py:30-39` defines `refresh_session_correlation` with the same condition and effect, called today only from `scripts/agent/services/session_transition.py:83`.

## Problem
Verification against the tree confirmed the duplicate and answered the Issue's open question. (1) The import is permitted: the import-linter contracts (`.importlinter`) constrain only package roots and two `mcp_servers` rules, none constrains `agent.repl_input_loop` against `agent.commands`, and `PYTHONPATH=scripts uv run lint-imports` reports 10 kept, 0 broken at HEAD; `agent.commands.mixin_base` loads only `agent.commands`, `agent.output_tags`, and `agent.commands.output_port` (checked by importing it and listing `sys.modules`), so a module-level import creates no cycle with `repl_input_loop`. No relocation is needed. (2) The two expressions are equivalent: both read `ctx.services_required` (raising when services are unset) and both skip when `tools` or the id is `None`. (3) The startup copy has no test at all: `rg set_session_id tests` finds no startup assertion (only the restore-path no-call at `tests/agent/test_session_restore.py:188` and the helper and transition tests), so the Issue's suggested `test_repl.py` wiring assertions do not exist and the new test goes into `tests/agent/test_session_correlation_refresh.py`. (4) The helper's docstring is the only statement of the startup carve-out; no hand-written document quotes it.

## Reason for Change
The helper exists to keep the correlation rule in one place; the startup path is the one flow that bypasses it and the only one without a test.

## Implementation Intent
Add `from agent.commands.mixin_base import refresh_session_correlation` at module level in `repl_input_loop.py`, replace the five-line condition with `refresh_session_correlation(ctx)` at the same position (after a successful `start()`, before `await self._repl_loop()`), and reword the docstring to say that every flow including startup calls it.

## Requirements
- `REQ-001`: `ReplInputLoop.run` calls `refresh_session_correlation(ctx)` once, after `ctx.session.start()` succeeds and before `_repl_loop()`; the inline condition is removed and no third copy is created.
- `REQ-002`: The `refresh_session_correlation` docstring states that startup, restore, and clear all call it and keeps the MUST requirement.
- `REQ-003`: A startup test drives `ReplInputLoop.run` with a mock context and asserts `set_session_id` is called once with the started session id, is not called when the id is `None`, and is not called when `tools` is `None`; the existing correlation, transition, restore, and REPL tests pass unchanged.
- `REQ-004`: The import is made at module level and `uv run lint-imports` still reports no broken contract.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/test_session_correlation_refresh.py` | Modify | Add the startup-path tests | REQ-003; AC-3 | `tests/agent/test_session_correlation_refresh.py:1-60`; `rg set_session_id tests` finds no startup assertion (checked in Step 2) | itself | Verified |
| `scripts/agent/commands/mixin_base.py` | Modify | Reword the helper docstring | REQ-002; AC-4 | `scripts/agent/commands/mixin_base.py:30-39` (checked in Step 2) | `tests/agent/test_session_correlation_refresh.py` | Verified |
| `scripts/agent/repl_input_loop.py` | Modify | Replace the inline condition with the helper call | REQ-001, REQ-004; AC-1, AC-2, AC-5 | `scripts/agent/repl_input_loop.py:122-126` and imports at `:10-33` (checked in Step 2) | `tests/agent/test_session_correlation_refresh.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/session_transition.py` | Existing caller of the helper (`:29,83`); not edited | REQ-001 |
| `tests/agent/services/test_session_transition.py` | Patches `agent.services.session_transition.refresh_session_correlation`; must pass unchanged | REQ-001 |
| `tests/agent/test_session_restore.py` | Asserts no `set_session_id` on an unassigned restore (`:188`); must pass unchanged | REQ-001 |
| `.importlinter` | Contract definitions checked for the new import | REQ-004 |

## Acceptance Criteria
- AC-1: `rg -n "set_session_id" scripts/agent` shows the call only inside `refresh_session_correlation` (REQ-001).
- AC-2: `rg -n "refresh_session_correlation" scripts/agent` shows `mixin_base.py`, `repl_input_loop.py`, and `services/session_transition.py` (REQ-001).
- AC-3: `uv run pytest tests/agent/test_session_correlation_refresh.py tests/agent/services/test_session_transition.py tests/agent/test_session_restore.py tests/agent/test_repl.py -q` passes and the new startup tests are among the collected nodes (REQ-003).
- AC-4: the docstring no longer contains the phrase `outside the one-time startup wiring` (REQ-002).
- AC-5: `PYTHONPATH=scripts uv run lint-imports` reports 10 kept, 0 broken and `uv run ruff check scripts tests` and `uv run mypy --no-namespace-packages scripts/agent/repl_input_loop.py` pass (REQ-004).

## Tests
- Add a startup test: `ReplInputLoop.run` with `_repl_loop` patched and a mock context asserts `set_session_id` is called once with the session id as a string (REQ-003).
- Add two no-op startup tests (session id `None`, `tools` `None`) (REQ-003).
- Existing correlation, transition, restore, and REPL tests pass unchanged (REQ-003).

## Documentation Impact
None expected (REQ-002): `rg -n "refresh_session_correlation|set_session_id" docs` finds no hand-written passage that treats startup as an exception; `agent_07_07:39` and `agent_04_01:44` describe the transition only. Generated references regenerate through the documentation gates (`rules/tool-gates.md`); edits follow `skills/python-documentation/SKILL.md`.

## Assumptions
- Behavior is identical: both expressions read `services_required`, skip on a `None` `tools` or id, and call `set_session_id(str(id))` once.
- The new test constructs `ReplInputLoop` the way `tests/agent/test_repl_error_handling.py:97` does and patches `_repl_loop`; no database or network is used.
- Overlap with the input-loop residue Plan (and others editing `repl_input_loop.py`) is sequencing only; this hunk is inside `run()` and the import block.
- Overlap on `mixin_base.py` with the pass-through initializer Plan and on `repl_input_loop.py` with the input-loop residue Plan was judged compatible in Step 8b: this Plan edits one docstring and one block inside `run()`, the others edit different functions; land one at a time and rebase.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: no unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/test_session_correlation_refresh.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/commands/mixin_base.py` | Modify | High | 0 | High (92% single author) | not applicable (rsynced) |
| `scripts/agent/repl_input_loop.py` | Modify | High | 5 | High (100% single author) | not applicable (rsynced) |

## Design
Path A (three targets; a duplicate removal plus its first test).

Architecture: `repl_input_loop.py` gains an edge to `agent.commands.mixin_base`; the contract check passes and the target imports only light modules, so there is no cycle. Dependency graph: `rg -n "refresh_session_correlation|set_session_id" scripts tests` lists the helper, one production caller, the inline copy, and the tests named in the references. Consumer scan (no signature changes): not applicable beyond the rows.

Predictable fallout check: pinned counts, generated blocks (no public symbol changes), module size, skill size, and tool inventory are not affected.

Validation quality baseline (HEAD `655b82704`): `lint-imports` 10 kept, 0 broken; the startup path has no direct test. diff-cover: the new test covers the replaced lines; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Test first**
   - [ ] Add the startup tests; they pass against the current inline code (REQ-003; `tests/agent/test_session_correlation_refresh.py`)
2. **Phase 2: Production change**
   - [ ] Replace the inline condition with the helper call and add the import (REQ-001, REQ-004; `scripts/agent/repl_input_loop.py`)
   - [ ] Reword the helper docstring (REQ-002; `scripts/agent/commands/mixin_base.py`)
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the validation plan including `lint-imports`; the changes are rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-001, REQ-002, REQ-003, REQ-004; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/` | Unit | `uv run pytest tests/agent/test_session_correlation_refresh.py tests/agent/services/test_session_transition.py tests/agent/test_session_restore.py tests/agent/test_repl.py -q` | Pass; new startup tests collected |
| `scripts/`, `tests/` | Static and contract | `uv run ruff check scripts tests`; `uv run mypy --no-namespace-packages scripts/agent/repl_input_loop.py scripts/agent/commands/mixin_base.py`; `PYTHONPATH=scripts uv run lint-imports` | Clean; 10 kept, 0 broken |
| repository | Claim sweep | `rg -n "set_session_id" scripts/agent`; `rg -n "outside the one-time startup wiring" scripts` | One call site; no stale phrase |
| `scripts/agent/` | Suite and coverage | `uv run pytest tests/agent`; `rules/toolchain.md` section 7 sequence | Pass; at or above 90% |

## Risks
- **Risk**: moving the call relative to `ctx.session.start()` changes behavior on failure → **Mitigation**: the call stays at the same position and the test covers the success path.
- **Risk**: the module-level import introduces a cycle later → **Mitigation**: `mixin_base` imports only light modules; the import-contract check runs in validation.
- **Risk**: the new test hides a `services_required` failure → **Mitigation**: the mock context exposes the same attribute path the helper uses.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: test first (row 1) | Completed | — | 20261215-182830 |  |
| 2 | Phase 2: production change (rows 2-3) | Completed | — | 20261215-182830 |  |
| 3 | Phase 3: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-121053_01_tests_agent_test_session_correlation_refresh.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-121053_02_scripts_agent_commands_mixin_base.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-121053_03_scripts_agent_repl_input_loop.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-102126_replrev008_dedup-session-correlation-refresh.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-115012
- **Evidence revision**: 655b8270437508799f4c3d4de5b6ca05b32c9cfb
- **Related target files**: `tests/agent/test_session_correlation_refresh.py`, `scripts/agent/commands/mixin_base.py`, `scripts/agent/repl_input_loop.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | Issue Testing Expectations; no startup test exists | `tests/agent/test_session_correlation_refresh.py` | 1 | AC-3 | `tests/agent/test_session_correlation_refresh.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes | `scripts/agent/commands/mixin_base.py` | 2 | AC-4 | `tests/agent/test_session_correlation_refresh.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes; Step 2 compared both expressions | `scripts/agent/repl_input_loop.py` | 2 | AC-1, AC-2, AC-5 | `tests/agent/test_session_correlation_refresh.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints; Step 2 ran the contract check | `scripts/agent/repl_input_loop.py` | 2 | AC-1, AC-2, AC-5 | `tests/agent/test_session_correlation_refresh.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-121053 -->
