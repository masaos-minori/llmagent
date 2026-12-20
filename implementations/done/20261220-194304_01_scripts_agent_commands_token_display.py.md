## Goal

Make `TokenDisplay`'s dependency on the shared mixin base part of the type structure instead of a comment: `TokenDisplay` inherits `MixinBase`, the local `_out` annotation and the two comments are removed, and the annotation lives in exactly one place (REQ-002, REQ-003).

## Scope
**Release unit**: decision, the single module change, and the verification output

Frozen row 1 of `plans/20261220-132013_cmdrev004_token-display-mro-coupling.md`. Two files are modified: this module, plus the base-order swap at `scripts/agent/commands/cmd_context.py:43` that the inheritance makes necessary (correction recorded in Assumptions). The Plan has no test row and no documentation row, so this is the only document of the pass; the graph and `lint-imports` outputs are recorded as execution evidence in the same commit.

## Assumptions

- Step 3a re-verified the Plan's citations for this row against current source at HEAD `10854b2f2`: the annotation with its MRO comment is `scripts/agent/commands/token_display.py:26` (the class line is `:23`, which the Plan cited), the mixin comment is `:11` (the Plan cited `:10`), and the type-only `OutputPort` import is `:8` inside the `TYPE_CHECKING` block at `:7-9` (the Plan cited `:6-8`). Module size 1685 B, headroom 31083 B, the recorded `ADR-019` candidate row is `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md:233`.
- The `TYPE_CHECKING` block is not removed as a whole: `ContextStateView` at `scripts/agent/commands/token_display.py:9` is still used by the `_print_token_line` annotation at `:28`, so only the `OutputPort` line is dropped. The graph edge to `agent.output_port` therefore disappears from this module and the second fan-out edge is the new runtime edge to `agent.commands.mixin_base`, which keeps fan-out at 2 as `REQ-004` expects.
- Consumer scan re-confirmed: production consumer `scripts/agent/commands/cmd_context.py:25`, composition `scripts/agent/commands/cmd_context.py:43`; test consumer `tests/agent/commands/test_cmd_context_refactor.py:12`, which imports `_token_source_label` only. A repository-wide search for `TokenDisplay` under `tests/` returns no other reference, so no test pins the import list or the comment text (checked 2026-12-20).
- `check_plan_citations.py --drift` reports one `absent` at `tests/agent/commands/test_cmd_context_refactor.py:12` under the symbol `TokenDisplay`. The line was read literally: it imports `_token_source_label`, so the citation is correct and the finding is a symbol-anchor artifact, not a stale reference.
- `scripts/agent/commands/mixin_base.py:19-28` at HEAD declares only the two annotations and has no method bodies, so inheritance adds no behavior; that module's docstring claim about shared helpers is handled by `plans/20261220-140136_cmdrev010_mixin-base-helper-claim.md` and this document does not depend on any helper.
- `.importlinter` re-read: 10 contracts, all `type = forbidden`, all cross-package (`shared`, `db`, `rag`, `mcp_servers`, `eventbus`, `audit_store` sources, plus three `agent` forbidden-module rules); no contract governs an intra-`agent` edge, so `uv run lint-imports` is expected at 10 kept, 0 broken and must be confirmed by the run, not assumed.
- The ADR-file-count pins changed after the recorded revision (`tests/tools/test_check_adr_structure.py:299` 17 to 18, `:755` 19 to 20, verified 2026-12-20) because an unrelated ADR file was added by another plan; this row touches no ADR file, so the claim holds, and the run reads the current pins.
- One consequence to record: after inheritance a standalone `TokenDisplay()` no longer raises `AttributeError` on `_print_token_line`, because it resolves to `MixinBase`'s default `CliOutputPort()` instead of having no value. `REQ-003` covers the composed path, where `CommandRegistry.__init__` still supplies the value; no test constructs `TokenDisplay` standalone, so nothing pins the old failure.
- Correction recorded at implementation (2026-12-20): the generated text claimed `cmd_context.py` is not edited, but `scripts/agent/commands/cmd_context.py:43` declares `class _ContextMixin(MixinBase, TokenDisplay)`. With `TokenDisplay` inheriting `MixinBase`, Python raises `TypeError: Cannot create a consistent method resolution order` at import, confirmed by the first attempt's six collection errors. The base order must be swapped to `(TokenDisplay, MixinBase)`, which produces exactly the Method section's expected linearization `_ContextMixin, TokenDisplay, MixinBase, object`; the edit is that one line.

## Design decisions

- Execute the recommended inheritance branch (`REQ-001`, `UNK-01`); the base-free contract branch stays open with the owner, and switching to it would remove the comment and annotation instead of adding the base.
- The base import is a runtime import, not a `TYPE_CHECKING` import, because the class needs the base at runtime for inheritance; `TYPE_CHECKING` is kept for `ContextStateView`.
- No annotation is re-added anywhere: single-declaration rule `scripts/agent/commands/mixin_base.py:28`.

## Alternatives considered

- Keep the local annotation and add the base: rejected, it re-declares `_out` and keeps the single-declaration rule broken.
- State the composition requirement as a class docstring contract and delete the annotation (the base-free branch): recorded as open in `UNK-01`, not executed here.

## Implementation
### Target file
`scripts/agent/commands/token_display.py`

### Procedure

Add `from agent.commands.mixin_base import MixinBase` as a runtime import, change the class declaration to `class TokenDisplay(MixinBase):`, delete the annotation-with-comment line at `:26`, delete the mixin comment at `:11`, and delete the `OutputPort` line at `:8` from the `TYPE_CHECKING` block. Swap the base order at `scripts/agent/commands/cmd_context.py:43` to `class _ContextMixin(TokenDisplay, MixinBase)`: with `TokenDisplay` inheriting `MixinBase`, Python cannot linearize `class _ContextMixin(MixinBase, TokenDisplay)` (TypeError: cannot create a consistent MRO), and the Method section's expected linearization is exactly what the swapped order produces. `mixin_base.py` is not edited.

### Method

Comment and annotation removal plus one import and one base. The C3 linearization of `_ContextMixin(TokenDisplay, MixinBase)` (the swapped order the inheritance requires) becomes `_ContextMixin, TokenDisplay, MixinBase, object`, so `self._out` resolves through `MixinBase` and is overridden by `CommandRegistry.__init__` exactly as before; the printed lines are byte-identical.

### Details

- Import placement follows isort: stdlib `from typing import TYPE_CHECKING`, then the first-party `from agent.commands.mixin_base import MixinBase`, then the `TYPE_CHECKING` block.
- Resulting module head (43 lines instead of 45):

  ```python
  """scripts/agent/commands/token_display.py — Token count display logic."""

  from __future__ import annotations

  from typing import TYPE_CHECKING

  from agent.commands.mixin_base import MixinBase

  if TYPE_CHECKING:
      from agent.services.models import ContextStateView


  def _token_source_label(token_is_exact: bool, tokenize_configured: bool) -> str:
      ...

  class TokenDisplay(MixinBase):
      """Provides token count display methods."""

      def _print_token_line(self, state: ContextStateView) -> None:
          ...
  ```

- The module stays an `ADR-019` candidate under the same rule (single production importer, under 2 KB); no baseline row change, and no approval is written to the ADR.

## Compatibility considerations

- `tests/agent/commands/test_cmd_context_refactor.py` keeps its module path and helper, and its patch target `agent.services.context_view.get_repo_info` is unaffected; `tests/agent/commands/test_command_modules_import.py` imports `agent.commands.token_display` at runtime, which now also imports `agent.commands.mixin_base` (import-safe), and the discovered-module count pin `tests/agent/commands/test_command_modules_import.py:29` (`>= 18`) is unchanged because no file is added.
- The other seven mixin consumers of `MixinBase` (`cmd_tooling.py`, `cmd_mcp.py`, `cmd_config_stats.py`, `cmd_session.py`, `cmd_context.py`, `cmd_config_display.py`, `cmd_debug.py`) are unaffected: their lookup order is preserved and the base is not edited.
- Post-change graph expectation, recorded as evidence when the change runs: `agent.commands.token_display` fan-in 1, fan-out 2 (`agent.commands.mixin_base` and `agent.services.models`), `agent.commands.mixin_base` fan-in 8, `agent.commands.cmd_context` fan-in 1 fan-out 10, no cycle.

## Security considerations

- N/A: no path, content, or secret value is read; the output-port wiring is unchanged.

## Rollback considerations

- N/A: revert the commit; the change is one file with its verification output recorded in the same commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Commands suite | `uv run pytest tests/agent/commands/` | Green with no test edit, including `test_cmd_context_refactor.py` and `test_command_modules_import.py` (REQ-005) |
| Static, annotation through the base | `uv run mypy scripts/agent/commands/token_display.py` | No new finding, no unused import (T-3) |
| Static | `uv run ruff check scripts/agent/commands/token_display.py`, `uv run ruff format --check scripts/agent/commands/token_display.py` | No new findings |
| Architecture | `PYTHONPATH=scripts uv run lint-imports` | 10 kept, 0 broken, confirmed by the run (REQ-004) |
| Graph | `uv run python tools/scan_import_graph.py agent.commands.token_display agent.commands.mixin_base agent.commands.cmd_context` | `token_display` fan-out 2 with `mixin_base`, `mixin_base` fan-in 8, `cmd_context` unchanged, no cycle; output recorded in the execution notes (T-2) |
| Documentation consistency | `uv run python tools/check_docs_consistency.py` | Green, no documentation change (T-3) |
| Full gates | `uv run python tools/run_validation_gates.py` | Passes (REQ-006) |

## Completion criteria

- `TokenDisplay` inherits `MixinBase` and declares no attribute it cannot provide; no comment claims a base it does not inherit; `_out` is declared in exactly one place (AC-2).
- The output-port value and the printed lines are identical; `cmd_context.py` carries only the base-order swap required by the inheritance (AC-3).
- `uv run lint-imports` reports 10 kept, 0 broken and the post-change graph scan output is recorded; the `ADR-019` candidate row is unchanged and no approval is written (AC-4).
- The commands suite is green with no test edit and no new mypy finding appears in the module (AC-5).
- ruff, mypy, and the validation gates pass for the changed module (AC-6).

## Out of Scope

- Executing the `ADR-019` merge of `scripts/agent/commands/token_display.py` into `scripts/agent/commands/cmd_context.py` (`UNK-02`), and writing any approval in the ADR.
- Any change to `scripts/agent/commands/mixin_base.py`, to the other mixin consumers, or to the `scripts/agent/output_port.py` contract.
- The `/stats` and `/debug` findings in the same batch.
- Tests: no test change is expected, so this document carries no companion test section.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-215224 | 20261220-221618 | Inheritance decision recorded in the Plan's Design section (`REQ-001`) before this step executes Files: scripts/agent/commands/token_display.py Files: scripts/agent/commands/token_display.py, scripts/agent/commands/cmd_context.py (base-order swap at :43, the discovered requirement recorded in Assumptions). |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: no test edit is expected; existing tests are the regression check |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-221618 | 20261220-221618 | `lint-imports` and the graph scan output are recorded with this commit (REQ-004) lint-imports 10 kept 0 broken; graph scan: token_display fan-in 1 fan-out 2 (mixin_base, services.models), mixin_base fan-in 8, cmd_context fan-out 10, no cycles; commands suite 472 passed; single-module mypy clean; repo mypy Success 713 files; docs consistency No issues found; fast gates Pass. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: no documentation content change; the ADR candidate row keeps its recorded count |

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
- **Requirement ID**: `REQ-002` (inherit `MixinBase`, remove the comment, annotation, and type-only import)
- **Source issue**: `issues/done/20261220-114229_cmdrev004_token-display-mro-coupling.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-132013_cmdrev004_token-display-mro-coupling.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-194304
- **Related target files**: `scripts/agent/commands/token_display.py`
