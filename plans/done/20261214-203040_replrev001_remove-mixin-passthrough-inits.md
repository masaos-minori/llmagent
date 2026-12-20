## Goal
- Remove the pass-through `__init__` boilerplate from the `scripts/agent/commands/` mixins so that the command package no longer carries a cooperative `super()` chain that discards its arguments.

## Priority
Low

## Scope
- **In-Scope**: delete the seven pass-through mixin `__init__` methods and the no-op
  `MixinBase.__init__`; change `CommandRegistry.__init__` to call `super().__init__()` with no
  arguments; change `_SessionMixin.__init__` to a no-argument signature; remove the `typing`
  imports that become unused.
- **Out-of-Scope**: `MixinBase.refresh_session_correlation` and its duplicated call sites; the
  `Callable[..., Any]` handler typing in `scripts/agent/commands/registry.py`;
  `scripts/agent/commands/token_display.py`'s `_out` annotation style; the two pre-existing
  `bandit` B101 findings at `scripts/agent/commands/cmd_context.py:194` and
  `scripts/agent/commands/cmd_session.py:115`.
- **Dependencies**: N/A: none. Sequencing-only note: replrev006 shares the
  `scripts/agent/commands/registry.py` text; whichever lands second rebases.

## Background
The review of the `scripts/agent` REPL runtime path found that the command mixins exist in a
cooperative `super()` chain whose only purpose is to hand `(ctx, out)` to a `pass` body. The
same wrapper-removal class of cleanup was already applied to `StartupOrchestrator`
(`issues/20261214-092808_startuprev002_remove-startup-wrapper-methods.md`).

## Problem
Six of the eight mixin initializers add no behavior, and every one of them is annotated
`(self, *args: Any, **kwargs: Any)`, which erases the constructor contract for the whole
command package. In six files the `Any` import exists only for that signature, so the
boilerplate keeps unused typing imports alive in six files. Verification against current source
adds two more: `scripts/agent/commands/mixin_base.py:11` and `scripts/agent/commands/cmd_session.py:23`
each import `Any` only for the `__init__` signature, so deleting or rewriting that signature makes
those imports unused as well. The unused-import scope is therefore eight files, not six.

## Reason for Change
Boilerplate in the REPL's command layer misleads readers into believing constructor arguments
are validated or consumed per mixin, and keeps unused typing imports alive in eight files.

## Implementation Intent
Delete-and-annotate change only. No new base-class helper and no `__init_subclass__` hook.
Keep `MixinBase`'s class-level `_ctx` / `_out` declarations, keep the assignment order in
`CommandRegistry.__init__`, and keep the fail-fast handler validation loop.

## Requirements
- `REQ-001`: Delete the seven pass-through `__init__` methods in the command mixin modules.
- `REQ-002`: Delete the no-op `MixinBase.__init__` while keeping the class-level `_ctx: AgentContext`
  and `_out: OutputPort = CliOutputPort()` declarations.
- `REQ-003`: `CommandRegistry.__init__` keeps the assignment order (`self._ctx`, then `self._out`) and
  calls `super().__init__()` with no arguments.
- `REQ-004`: `_SessionMixin.__init__` takes no `*args: Any` and keeps constructing
  `SessionTitleGen(self._ctx, self._out)` and `DbSessionOps(self._ctx, self._out)`.
- `REQ-005`: Remove the `typing` `Any` import from the eight files where the deleted or rewritten
  signature was its only use; keep it in `scripts/agent/commands/cmd_mcp.py`, which has another use.
- `REQ-006`: Keep the fail-fast handler validation loop in `CommandRegistry.__init__`.
- `REQ-007`: Keep the behavior of `CommandRegistry` construction byte-for-byte equivalent: same
  collaborator construction, same startup path.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_config.py` | Modify | Delete `_ConfigMixin.__init__` and the `Any` part of its typing import | REQ-001, REQ-005, REQ-007; AC-1, AC-4, AC-7 | `scripts/agent/commands/cmd_config.py:67-75` is a forwarder and `:19` imports `Any` only for it (checked in Step 2) | `tests/agent/commands/test_agent_cmd_config.py` | Verified |
| `scripts/agent/commands/cmd_config_display.py` | Modify | Delete `_ConfigDisplayMixin.__init__` and the `Any` part of its typing import | REQ-001, REQ-005, REQ-007; AC-1, AC-4, AC-7 | `scripts/agent/commands/cmd_config_display.py:33-38` is a forwarder and `:23` imports `Any` only for it (checked in Step 2) | `tests/agent/commands/test_cmd_config_char.py` | Verified |
| `scripts/agent/commands/cmd_config_stats.py` | Modify | Delete `_ConfigStatsMixin.__init__` and its unused `Any` import | REQ-001, REQ-005, REQ-007; AC-1, AC-4, AC-7 | `scripts/agent/commands/cmd_config_stats.py:41-46` is a forwarder and `:15` imports `Any` only for it (checked in Step 2) | `tests/agent/commands/test_cmd_config_char.py` | Verified |
| `scripts/agent/commands/cmd_context.py` | Modify | Delete `_ContextMixin.__init__` and its unused `Any` import | REQ-001, REQ-005, REQ-007; AC-1, AC-4, AC-7 | `scripts/agent/commands/cmd_context.py:44-49` is a forwarder and `:22` imports `Any` only for it (checked in Step 2) | `tests/agent/commands/test_cmd_context_refactor.py`, `tests/agent/test_history_compression_consistency.py` | Verified |
| `scripts/agent/commands/cmd_debug.py` | Modify | Delete `_DebugMixin.__init__` and its unused `Any` import | REQ-001, REQ-005, REQ-007; AC-1, AC-4, AC-7 | `scripts/agent/commands/cmd_debug.py:21-26` is a forwarder and `:11` imports `Any` only for it (checked in Step 2) | `tests/agent/commands/test_cmd_debug.py`, `tests/agent/commands/test_agent_rag.py` | Verified |
| `scripts/agent/commands/cmd_mcp.py` | Modify | Delete `_McpMixin.__init__`; keep its `Any` import for the diagnostic-row helper | REQ-001, REQ-005, REQ-007; AC-1, AC-4, AC-7 | `scripts/agent/commands/cmd_mcp.py:218-223` is a forwarder and `:185` is the second `Any` use that keeps `:16` required (checked in Step 2) | `tests/agent/commands/test_cmd_mcp.py` | Verified |
| `scripts/agent/commands/cmd_tooling.py` | Modify | Delete `_ToolingMixin.__init__` and its unused `Any` import | REQ-001, REQ-005, REQ-007; AC-1, AC-4, AC-7 | `scripts/agent/commands/cmd_tooling.py:18-23` is a forwarder and `:11` imports `Any` only for it (checked in Step 2) | `tests/agent/commands/test_agent_cmd_tooling.py` | Verified |
| `scripts/agent/commands/cmd_session.py` | Modify | Rewrite `_SessionMixin.__init__` to a no-argument signature and remove its now-unused `Any` import | REQ-004, REQ-005, REQ-007; AC-2, AC-4, AC-7 | `scripts/agent/commands/cmd_session.py:54-61` is the only mixin initializer with real work and `:23` imports `Any` only for its signature (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/agent/commands/mixin_base.py` | Modify | Delete `MixinBase.__init__`, keep the class-level annotations, and reduce the typing import to `TYPE_CHECKING` | REQ-002, REQ-005, REQ-007; AC-3, AC-4, AC-7 | `scripts/agent/commands/mixin_base.py:42-55` holds the class-level annotations and the `pass` body; `:11` imports `Any` only for that signature (checked in Step 2) | `tests/agent/commands/test_command_registry_consistency.py` | Verified |
| `scripts/agent/commands/registry.py` | Modify | Change the `super().__init__(ctx, out)` call to `super().__init__()` after the two assignments | REQ-003, REQ-006, REQ-007; AC-2, AC-5, AC-7 | `scripts/agent/commands/registry.py:52-59` lists the bases, `:66-70` assigns then forwards, and `:71-84` is the fail-fast handler validation loop that this change leaves untouched; importers are `scripts/agent/repl_input_loop.py:31`, `scripts/agent/startup.py:33`, `scripts/agent/startup_component_init.py:25` (checked in Step 3) | `tests/agent/commands/test_command_registry_consistency.py`, `tests/agent/commands/test_command_def_sync.py`, `tests/agent/commands/test_removed_commands.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/commands/test_cmd_context_refactor.py` | Its helper defines its own `__init__` at `:21-24` and constructs `_CtxMixin(_make_ctx_mock())` at `:70`, so it must be read to confirm the deleted forwarder is not a dependency | REQ-001 |
| `tests/agent/test_history_compression_consistency.py` | Constructs `_ContextMixin()` with no arguments at `:382`; must be read to confirm the call stays valid | REQ-001 |
| `scripts/agent/commands/token_display.py` | Annotates only `_out` and has no `__init__`; must be read to confirm the MRO assumption in its comment | REQ-002 |

## Acceptance Criteria
- AC-1: `rg "super\(\).__init__\(\*args" scripts/agent/commands` matches nothing (REQ-001).
- AC-2: `CommandRegistry.__init__` assigns `self._ctx` then `self._out` before calling
  `super().__init__()` with no arguments (REQ-003).
- AC-3: `MixinBase` still declares `_ctx: AgentContext` and `_out: OutputPort = CliOutputPort()` (REQ-002).
- AC-4: No unused `Any` import remains in the eight files listed in REQ-005; `uv run ruff check` reports
  no unused imports in the edited files (REQ-005).
- AC-5: The fail-fast handler validation loop is unchanged (REQ-006).
- AC-6: `rg "def __init__" scripts/agent/commands` reports only `CommandRegistry.__init__`,
  `_SessionMixin.__init__`, and the collaborator and DTO constructors (REQ-001, REQ-004).
- AC-7: The existing suite, `uv run ruff check`, `uv run mypy --no-namespace-packages`, and
  `uv run lint-imports` all pass with no test edits, so construction behavior is unchanged (REQ-007).

## Tests
- Existing `tests/agent/commands/` suite (19 test files) and
  `tests/agent/test_history_compression_consistency.py` pass unchanged; no new test behavior is
  required (REQ-007).
- `uv run pytest` for the full suite, `uv run ruff check`, and
  `uv run mypy --no-namespace-packages` on `scripts/agent/commands` (REQ-005, REQ-007).

## Documentation Impact
N/A: no document quotes the mixin `__init__` boilerplate; `rg -n "super\(\).__init__" docs/` returns
nothing and the generated reference table lists only `MixinBase` as a class. The generated
reference output is refreshed by the docs gate (`tools/generate_reference_table.py --check`), so no
manual `docs/*.md` edit is required.

## Assumptions
- The `Any` import removal covers eight files, including `scripts/agent/commands/mixin_base.py` and
  `scripts/agent/commands/cmd_session.py`; the Issue named six (Problem section correction).
- replrev006's overlap on `scripts/agent/commands/registry.py` is compatible: that Plan changes the
  dispatch lookup, not `__init__`; whichever lands second rebases.
- `tests/agent/commands/` helper classes that construct mixins with an argument define their own
  `__init__` and never call `super()`, so they do not depend on the deleted forwarders.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `_SessionMixin.__init__` keeps an explicit no-argument `super().__init__()` call after the chain is emptied | None; both forms preserve behavior | Implementer's choice at implementation time; both call `object.__init__` with no arguments | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_config.py` | Modify | Low | 1 | High (87% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_config_display.py` | Modify | Low | 7 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_config_stats.py` | Modify | Low | 4 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_context.py` | Modify | Low | 5 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_debug.py` | Modify | Low | 4 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_mcp.py` | Modify | Low | 5 | High (98% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_tooling.py` | Modify | Low | 0 | High (90% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_session.py` | Modify | Medium | 7 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/commands/mixin_base.py` | Modify | Medium | 0 | High (92% single author) | not applicable (rsynced) |
| `scripts/agent/commands/registry.py` | Modify | Medium | 3 | High (96% single author) | not applicable (rsynced) |

## Design
Path B: ten modification targets, one base class contract, and the runtime construction path of
`CommandRegistry` through `scripts/agent/repl_input_loop.py`, `scripts/agent/startup.py`, and
`scripts/agent/startup_component_init.py`.

Architecture (import-linter, contracts read from `.importlinter`): `agent` must not import
`mcp_servers.mdq`; the command package imports only within `agent` and `shared`, so deleting an
`__init__` cannot break a declared contract. `uv run lint-imports` reports 10 kept, 0 broken at HEAD
`8a9336f2b`.

Consumer scan (`uv run python tools/scan_change_consumers.py --seed MixinBase --seed
scripts/agent/commands/cmd_session.py --seed scripts/agent/commands/registry.py`, testmon state:
used, data 1.5 days old): every candidate is already a target row or a reference row. The only
outside candidate is `scripts/agent/commands/token_display.py`, recorded as a reference row; its
comment states that `_out` is provided by `MixinBase` via MRO, which stays true because the
class-level annotation is preserved (REQ-002).

Predictable fallout check:
- Module size: every target shrinks, so the 32768 B gate cannot be newly exceeded and no split row
  is needed. The tightest headroom at HEAD is `scripts/agent/commands/cmd_session.py` at 22519 B
  (10249 B headroom); the smallest target is `scripts/agent/commands/cmd_tooling.py` at 1544 B.
  Values from `tools/fill_affected_areas.py`.
- Skill size: no covered instruction file gains text; not affected.
- Pinned counts: `tests/agent/commands/test_command_modules_import.py` discovers the package's
  module names from the file system and asserts a floor of 20; this change deletes no module file,
  so the floor stays satisfied, and no test pins the number of `__init__` methods.
- Tool inventory: no `tools/*.py` added or removed; not affected.
- Generated blocks: `docs/23_agent/agent_14_reference-api-subpackages-generated.md:59` lists
  `MixinBase` as a class only, with no method rows; the docs gate regenerates it, so no manual row.

Runtime decision: the chain must keep one entry point. With every forwarder deleted,
`CommandRegistry.__init__`'s argumentless `super().__init__()` resolves through the MRO bases at
`scripts/agent/commands/registry.py:52-59` to `_SessionMixin.__init__`, which stays the only mixin
initializer and constructs its collaborators from `self._ctx` and `self._out` set before the call
(REQ-003, REQ-004). Alternative rejected: keeping an argument-forwarding base helper, which the
Issue forbids and which reproduces the boilerplate being removed.

Validation quality baseline (recorded at HEAD `8a9336f2b` on 2026-12-14):
- `uv run radon cc -s` per target: `registry.py` top block B (8), `cmd_config.py` B (9),
  `cmd_config_display.py` B (8), `cmd_config_stats.py` B (10), `cmd_context.py` C (15),
  `cmd_debug.py` B (8), `cmd_mcp.py` B (10), `cmd_session.py` C (14), `mixin_base.py` A (2),
  `cmd_tooling.py` A (5). Each deleted `__init__` is an A (1) block that disappears.
- `uv run vulture scripts/agent/commands/ --min-confidence 80`: no findings (exit 0, target confirmed
  to exist). The whole-`scripts/` run records the pre-existing findings outside this scope.
- `uv run bandit -r scripts/agent/commands -c pyproject.toml`: 2 findings, both B101 `assert_used` at
  `scripts/agent/commands/cmd_context.py:194` and `scripts/agent/commands/cmd_session.py:115`,
  pre-existing and out of scope.
- `rules/toolchain.md` section 7 diff-cover baseline, measured at HEAD `8a9336f2b` on 2026-12-14: the
  recorded coverage run passes 19678 tests and skips 1 in 333.27 s, and `diff-cover` reports "No
  lines with coverage information in this diff" because the tree is clean, so there is no baseline
  percentage to raise. This change deletes lines only, so the changed-line set at implementation time
  is the eight typing import lines plus the rewritten call; the Plan keeps the threshold of 90% and
  the implementation phase reads the number before raising it.

Operational dependency inspection: no port, no database file, no lock, no dependency upgrade in
this change, so `ss` and `pip-audit` are not applicable. `git-fame` is not installed; `Bus Factor`
is taken from `tools/fill_affected_areas.py`.

## Implementation steps
1. **Phase 1: Delete the seven pass-through mixin `__init__` methods**
   - [ ] Delete each forwarder body and the `Any` part of its typing import (REQ-001, REQ-005;
     `scripts/agent/commands/cmd_config.py`, `scripts/agent/commands/cmd_config_display.py`,
     `scripts/agent/commands/cmd_config_stats.py`, `scripts/agent/commands/cmd_context.py`,
     `scripts/agent/commands/cmd_debug.py`, `scripts/agent/commands/cmd_mcp.py`,
     `scripts/agent/commands/cmd_tooling.py`)
2. **Phase 2: Rewrite `_SessionMixin.__init__`**
   - [ ] Change the signature to no arguments and remove its now-unused `Any` import, keeping the
     two collaborator constructions (REQ-004, REQ-005; `scripts/agent/commands/cmd_session.py`)
3. **Phase 3: Delete the no-op `MixinBase.__init__`**
   - [ ] Remove the `pass` initializer and reduce the typing import to `TYPE_CHECKING`, keeping the
     class-level annotations (REQ-002, REQ-005; `scripts/agent/commands/mixin_base.py`)
4. **Phase 4: Change the registry call**
   - [ ] Call `super().__init__()` with no arguments after the two assignments, leaving the handler
     validation loop unchanged (REQ-003, REQ-006; `scripts/agent/commands/registry.py`)
5. **Phase 5: Verification and deployment hand-off**
   - [ ] Run `uv run ruff check`, `uv run mypy --no-namespace-packages`, `uv run pytest`, and the
     `rules/toolchain.md` section 7 coverage sequence, then confirm the deployment check: the change
     is rsynced by `deploy.sh` with no `cp` line change; deploying is the user's decision and
     requires this change committed and pushed first (REQ-007; all target rows)

### Release units
**Unit**: mixin constructor chain | **Phases**: 1, 2, 3, 4 | **Reason**: deleting any forwarder while another forwarder still passes arguments lands on `object.__init__`, which raises `TypeError`, so no phase passes validation alone until the chain entry point and `CommandRegistry.__init__` are changed together.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/commands/` | Existing unit suite, unchanged | `uv run pytest tests/agent/commands/ tests/agent/test_history_compression_consistency.py` | Pass with no test edits |
| `scripts/agent/commands/` | Static import check | `uv run ruff check` | No unused-import finding |
| `scripts/agent/commands/` | Type check | `uv run mypy --no-namespace-packages` | Pass; `mypy` must not require a re-added forwarder |
| `scripts/agent/commands/` | Contract check | `uv run lint-imports` | 10 contracts kept, 0 broken |
| `scripts/agent/commands/` | Diff coverage | `rules/toolchain.md` section 7 sequence | At or above the 90% threshold |
| `scripts/agent/commands/registry.py` | Construction behavior | `tests/agent/commands/test_command_registry_consistency.py` | Collaborators constructed, handler validation intact |

## Risks
- **Risk**: deleting `MixinBase.__init__` before the registry call is changed raises `TypeError` at
  `CommandRegistry` construction → **Mitigation**: declared release unit; land the chain phases
  together and run the registry consistency test before the next phase.
- **Risk**: a test helper that constructs a mixin with an argument could depend on the deleted
  forwarder → **Mitigation**: verified that every helper in `tests/agent/commands/` defines its own
  `__init__` and does not call `super()`; the no-argument call at
  `tests/agent/test_history_compression_consistency.py:382` stays valid.
- **Risk**: removing `Any` from a typing import line can break a `TYPE_CHECKING` annotation that
  shares the same import statement → **Mitigation**: per-file evidence shows the six named files plus
  `mixin_base.py` and `cmd_session.py` use `Any` only in the deleted signature; `cmd_mcp.py` keeps its
  import for `scripts/agent/commands/cmd_mcp.py:185`.
- **Risk**: mypy may report a mixin that needs its own initialization → **Mitigation**: per the Issue's
  AI Implementation Instruction, stop and report rather than re-adding a pass-through.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: delete seven pass-through mixin `__init__` methods and their unused `Any` imports (rows 1-7) | Completed | — | 20261215-155815 | release unit with phases 2-4 |
| 2 | Phase 2: rewrite `_SessionMixin.__init__` to a no-argument signature (row 8) | Completed | — | 20261215-155815 | release unit with phases 1, 3, 4 |
| 3 | Phase 3: delete `MixinBase.__init__`, keep the class-level annotations (row 9) | Completed | — | 20261215-155815 | release unit with phases 1, 2, 4 |
| 4 | Phase 4: call `super().__init__()` with no arguments in `CommandRegistry.__init__` (row 10) | Completed | — | 20261215-155815 | release unit with phases 1-3 |
| 5 | Phase 5: verification and deployment hand-off (no target row) | Completed | — | — | rsynced, no `cp` line change; deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-120102_01_scripts_agent_commands_cmd_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-120102_02_scripts_agent_commands_cmd_config_display.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-120102_03_scripts_agent_commands_cmd_config_stats.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-120102_04_scripts_agent_commands_cmd_context.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-120102_05_scripts_agent_commands_cmd_debug.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-120102_06_scripts_agent_commands_cmd_mcp.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-120102_07_scripts_agent_commands_cmd_tooling.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-120102_08_scripts_agent_commands_cmd_session.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-120102_09_scripts_agent_commands_mixin_base.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-120102_10_scripts_agent_commands_registry.py.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261214-102119_replrev001_remove-mixin-passthrough-inits.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261214-203040
- **Evidence revision**: 8a9336f2bc22fd48ccb7c41f36779960f9b32d89
- **Related target files**: `scripts/agent/commands/cmd_config.py`,
  `scripts/agent/commands/cmd_config_display.py`, `scripts/agent/commands/cmd_config_stats.py`,
  `scripts/agent/commands/cmd_context.py`, `scripts/agent/commands/cmd_debug.py`,
  `scripts/agent/commands/cmd_mcp.py`, `scripts/agent/commands/cmd_tooling.py`,
  `scripts/agent/commands/cmd_session.py`, `scripts/agent/commands/mixin_base.py`,
  `scripts/agent/commands/registry.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Summary and Requirements; each forwarder body read in Step 2 | `scripts/agent/commands/cmd_config.py` | 1 | AC-1, AC-4, AC-7 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-005 | Issue Requirements; the Issue named six files, Step 2 confirmed eight by reading each typing import, and `scripts/agent/commands/cmd_mcp.py` is the one that keeps `Any` | `scripts/agent/commands/cmd_config.py` | 1 | AC-1, AC-4, AC-7 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-007 | Issue Requirements; behavior equivalence is held by the recorded release unit and by AC-7, and the consumer scan found no other construction path | `scripts/agent/commands/cmd_config.py` | 1 | AC-1, AC-4, AC-7 | `tests/agent/commands/test_agent_cmd_config.py` | Derived from confirmed evidence |
| REQ-001 | Issue Summary and Requirements; each forwarder body read in Step 2 | `scripts/agent/commands/cmd_config_display.py` | 1 | AC-1, AC-4, AC-7 | `tests/agent/commands/test_cmd_config_char.py` | Confirmed by repository evidence |
| REQ-005 | Issue Requirements; the Issue named six files, Step 2 confirmed eight by reading each typing import, and `scripts/agent/commands/cmd_mcp.py` is the one that keeps `Any` | `scripts/agent/commands/cmd_config_display.py` | 1 | AC-1, AC-4, AC-7 | `tests/agent/commands/test_cmd_config_char.py` | Confirmed by repository evidence |
| REQ-007 | Issue Requirements; behavior equivalence is held by the recorded release unit and by AC-7, and the consumer scan found no other construction path | `scripts/agent/commands/cmd_config_display.py` | 1 | AC-1, AC-4, AC-7 | `tests/agent/commands/test_cmd_config_char.py` | Derived from confirmed evidence |
| REQ-001 | Issue Summary and Requirements; each forwarder body read in Step 2 | `scripts/agent/commands/cmd_config_stats.py` | 1 | AC-1, AC-4, AC-7 | `tests/agent/commands/test_cmd_config_char.py` | Confirmed by repository evidence |
| REQ-005 | Issue Requirements; the Issue named six files, Step 2 confirmed eight by reading each typing import, and `scripts/agent/commands/cmd_mcp.py` is the one that keeps `Any` | `scripts/agent/commands/cmd_config_stats.py` | 1 | AC-1, AC-4, AC-7 | `tests/agent/commands/test_cmd_config_char.py` | Confirmed by repository evidence |
| REQ-007 | Issue Requirements; behavior equivalence is held by the recorded release unit and by AC-7, and the consumer scan found no other construction path | `scripts/agent/commands/cmd_config_stats.py` | 1 | AC-1, AC-4, AC-7 | `tests/agent/commands/test_cmd_config_char.py` | Derived from confirmed evidence |
| REQ-001 | Issue Summary and Requirements; each forwarder body read in Step 2 | `scripts/agent/commands/cmd_context.py` | 1 | AC-1, AC-4, AC-7 | `tests/agent/commands/test_cmd_context_refactor.py`, `tests/agent/test_history_compression_consistency.py` | Confirmed by repository evidence |
| REQ-005 | Issue Requirements; the Issue named six files, Step 2 confirmed eight by reading each typing import, and `scripts/agent/commands/cmd_mcp.py` is the one that keeps `Any` | `scripts/agent/commands/cmd_context.py` | 1 | AC-1, AC-4, AC-7 | `tests/agent/commands/test_cmd_context_refactor.py`, `tests/agent/test_history_compression_consistency.py` | Confirmed by repository evidence |
| REQ-007 | Issue Requirements; behavior equivalence is held by the recorded release unit and by AC-7, and the consumer scan found no other construction path | `scripts/agent/commands/cmd_context.py` | 1 | AC-1, AC-4, AC-7 | `tests/agent/commands/test_cmd_context_refactor.py`, `tests/agent/test_history_compression_consistency.py` | Derived from confirmed evidence |
| REQ-001 | Issue Summary and Requirements; each forwarder body read in Step 2 | `scripts/agent/commands/cmd_debug.py` | 1 | AC-1, AC-4, AC-7 | `tests/agent/commands/test_cmd_debug.py`, `tests/agent/commands/test_agent_rag.py` | Confirmed by repository evidence |
| REQ-005 | Issue Requirements; the Issue named six files, Step 2 confirmed eight by reading each typing import, and `scripts/agent/commands/cmd_mcp.py` is the one that keeps `Any` | `scripts/agent/commands/cmd_debug.py` | 1 | AC-1, AC-4, AC-7 | `tests/agent/commands/test_cmd_debug.py`, `tests/agent/commands/test_agent_rag.py` | Confirmed by repository evidence |
| REQ-007 | Issue Requirements; behavior equivalence is held by the recorded release unit and by AC-7, and the consumer scan found no other construction path | `scripts/agent/commands/cmd_debug.py` | 1 | AC-1, AC-4, AC-7 | `tests/agent/commands/test_cmd_debug.py`, `tests/agent/commands/test_agent_rag.py` | Derived from confirmed evidence |
| REQ-001 | Issue Summary and Requirements; each forwarder body read in Step 2 | `scripts/agent/commands/cmd_mcp.py` | 1 | AC-1, AC-4, AC-7 | `tests/agent/commands/test_cmd_mcp.py` | Confirmed by repository evidence |
| REQ-005 | Issue Requirements; the Issue named six files, Step 2 confirmed eight by reading each typing import, and `scripts/agent/commands/cmd_mcp.py` is the one that keeps `Any` | `scripts/agent/commands/cmd_mcp.py` | 1 | AC-1, AC-4, AC-7 | `tests/agent/commands/test_cmd_mcp.py` | Confirmed by repository evidence |
| REQ-007 | Issue Requirements; behavior equivalence is held by the recorded release unit and by AC-7, and the consumer scan found no other construction path | `scripts/agent/commands/cmd_mcp.py` | 1 | AC-1, AC-4, AC-7 | `tests/agent/commands/test_cmd_mcp.py` | Derived from confirmed evidence |
| REQ-001 | Issue Summary and Requirements; each forwarder body read in Step 2 | `scripts/agent/commands/cmd_tooling.py` | 1 | AC-1, AC-4, AC-7 | `tests/agent/commands/test_agent_cmd_tooling.py` | Confirmed by repository evidence |
| REQ-005 | Issue Requirements; the Issue named six files, Step 2 confirmed eight by reading each typing import, and `scripts/agent/commands/cmd_mcp.py` is the one that keeps `Any` | `scripts/agent/commands/cmd_tooling.py` | 1 | AC-1, AC-4, AC-7 | `tests/agent/commands/test_agent_cmd_tooling.py` | Confirmed by repository evidence |
| REQ-007 | Issue Requirements; behavior equivalence is held by the recorded release unit and by AC-7, and the consumer scan found no other construction path | `scripts/agent/commands/cmd_tooling.py` | 1 | AC-1, AC-4, AC-7 | `tests/agent/commands/test_agent_cmd_tooling.py` | Derived from confirmed evidence |
| REQ-004 | Issue Requirements; the collaborator constructions read at `scripts/agent/commands/cmd_session.py:57-61` in Step 2, the only mixin initializer with real work | `scripts/agent/commands/cmd_session.py` | 2 | AC-2, AC-4, AC-7 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-005 | Issue Requirements; the Issue named six files, Step 2 confirmed eight by reading each typing import, and `scripts/agent/commands/cmd_mcp.py` is the one that keeps `Any` | `scripts/agent/commands/cmd_session.py` | 2 | AC-2, AC-4, AC-7 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-007 | Issue Requirements; behavior equivalence is held by the recorded release unit and by AC-7, and the consumer scan found no other construction path | `scripts/agent/commands/cmd_session.py` | 2 | AC-2, AC-4, AC-7 | `tests/agent/commands/test_agent_cmd_session.py` | Derived from confirmed evidence |
| REQ-002 | Issue Summary and Requirements; `scripts/agent/commands/mixin_base.py` read in Step 2, where the class-level annotations are outside the deleted `__init__` body | `scripts/agent/commands/mixin_base.py` | 3 | AC-3, AC-4, AC-7 | `tests/agent/commands/test_command_registry_consistency.py` | Confirmed by repository evidence |
| REQ-005 | Issue Requirements; the Issue named six files, Step 2 confirmed eight by reading each typing import, and `scripts/agent/commands/cmd_mcp.py` is the one that keeps `Any` | `scripts/agent/commands/mixin_base.py` | 3 | AC-3, AC-4, AC-7 | `tests/agent/commands/test_command_registry_consistency.py` | Confirmed by repository evidence |
| REQ-007 | Issue Requirements; behavior equivalence is held by the recorded release unit and by AC-7, and the consumer scan found no other construction path | `scripts/agent/commands/mixin_base.py` | 3 | AC-3, AC-4, AC-7 | `tests/agent/commands/test_command_registry_consistency.py` | Derived from confirmed evidence |
| REQ-003 | Issue Summary and Requirements; the forwarding call read at `scripts/agent/commands/registry.py:70` in Step 2 | `scripts/agent/commands/registry.py` | 4 | AC-2, AC-5, AC-7 | `tests/agent/commands/test_command_registry_consistency.py`, `tests/agent/commands/test_command_def_sync.py`, `tests/agent/commands/test_removed_commands.py` | Confirmed by repository evidence |
| REQ-006 | Issue Requirements; the handler validation loop read at `scripts/agent/commands/registry.py:71-84` in Step 2 | `scripts/agent/commands/registry.py` | 4 | AC-2, AC-5, AC-7 | `tests/agent/commands/test_command_registry_consistency.py`, `tests/agent/commands/test_command_def_sync.py`, `tests/agent/commands/test_removed_commands.py` | Confirmed by repository evidence |
| REQ-007 | Issue Requirements; behavior equivalence is held by the recorded release unit and by AC-7, and the consumer scan found no other construction path | `scripts/agent/commands/registry.py` | 4 | AC-2, AC-5, AC-7 | `tests/agent/commands/test_command_registry_consistency.py`, `tests/agent/commands/test_command_def_sync.py`, `tests/agent/commands/test_removed_commands.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-120102 -->
