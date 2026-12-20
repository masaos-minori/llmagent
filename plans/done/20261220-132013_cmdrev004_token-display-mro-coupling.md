# Make TokenDisplay's dependency on the shared mixin base explicit instead of a comment

## Goal
- Decide the `TokenDisplay` composition question: record the decision, execute the recommended inheritance branch so the output-port dependency becomes part of the type structure, and keep the `ADR-019` merge decision separate and unexecuted.

## Priority
Medium

## Scope
- **In-Scope**: `scripts/agent/commands/token_display.py` (the local `_out` annotation at `:26`, the MRO comment on the same line, the `:11` mixin comment, and the `TYPE_CHECKING`-only `OutputPort` import at `:8` that becomes unnecessary once the base provides the annotation), plus the graph and import-linter verification of the new edge. The `TYPE_CHECKING` block itself stays for `ContextStateView`, which is still used by `_print_token_line` at `:28`.
- **Out-of-Scope**: executing the `ADR-019` merge of `token_display.py` into `cmd_context.py`; any change to `scripts/agent/commands/mixin_base.py` or to the other mixin consumers; the `scripts/agent/output_port.py` contract; the `/stats` and `/debug` findings in the same batch; writing an approval in the ADR.
- **Dependencies**: `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) for the candidate rule and the per-candidate approval gate; `skills/DESIGN.md` import-layer contract, which the new edge must satisfy. Within this Plan the decision record lands before the code change; the change is a single file, so the commit carries the decision reference.

## Background
- `scripts/agent/commands/token_display.py:26` declares `_out: OutputPort  # provided by MixinBase via MRO` inside `class TokenDisplay` (the class line is `:23`); `TokenDisplay` has no base class (checked in Step 2, line numbers re-verified 2026-12-20; the Plan previously cited `:23`, which is the class line).
- `scripts/agent/commands/mixin_base.py` defines `MixinBase`, which declares `_ctx: AgentContext` and `_out: OutputPort = CliOutputPort()`, overridden by `CommandRegistry.__init__`; its module docstring states each mixin inherits `MixinBase` so the annotation is declared exactly once (checked in Step 2).
- `scripts/agent/commands/cmd_context.py:43` composes `class _ContextMixin(MixinBase, TokenDisplay)`; `scripts/agent/commands/cmd_context.py:25` is the only production import of `scripts/agent/commands/token_display.py` (checked in Step 2, verified 2026-12-20).
- Graph at HEAD `7a1e0d968` (`tools/scan_import_graph.py`): `agent.commands.token_display` fan-in 1, fan-out 2 (`agent.output_port` via the `TYPE_CHECKING` import, `agent.services.models`), no cycle; `agent.commands.mixin_base` fan-in 7, so it is outside the `ADR-019` single-importer candidate rule and must not be merged; `token_display.py` is 1685 B and is the recorded candidate whose target is `cmd_context.py` at `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md:233`, gated on per-candidate owner approval (checked in Step 2/3). The Issue's scan at `65db5dd16` matches the HEAD re-verification (counts re-verified 2026-12-20 at HEAD `10854b2f2`: fan-in 1, fan-out 2; `mixin_base` fan-in 7, fan-out 2; `cmd_context` fan-in 1, fan-out 10, no cycle).
- On its own, `TokenDisplay` has no value for `_out`: the annotation is type-only and the `OutputPort` import is inside `TYPE_CHECKING` (`:7-9`, the import at `:8`), so `_print_token_line` on a standalone instance raises `AttributeError` (checked in Step 2, range re-verified 2026-12-20; the Plan previously cited `:6-8`). The mixin comment is at `:11` and the `ContextStateView` import at `:9` stays because `_print_token_line` still annotates its argument at `:28`.
- `tests/agent/commands/test_cmd_context_refactor.py:12` imports `_token_source_label` from the module directly; the module path stays unchanged by this Plan (checked in Step 2).
- The import-linter configuration (`.importlinter`) has 10 contracts, all cross-package forbidden contracts; an edge from `agent.commands.token_display` to `agent.commands.mixin_base` is inside the `agent` package and is not governed by any contract, so the run is expected to stay at 10 kept, 0 broken; the Issue requires the run to confirm this, not assume it (checked in Step 3).
- `tests/agent/commands/test_command_modules_import.py` imports every commands module at runtime by file discovery and does not pin per-module import lists, so the change keeps it green; no test pins the `token_display.py` import list or the annotation (checked in Step 3).

## Problem
The dependency is expressed as a comment rather than as a relationship: the class declares an attribute it cannot provide, the comment names a base the class does not inherit, and the type checker accepts the annotation. It also breaks the single-declaration rule of `mixin_base.py` by re-declaring `_out` in a class that does not inherit the base. The contract of `TokenDisplay` currently depends on how `cmd_context.py` composes it, which a reader cannot verify from the module.

## Reason for Change
The project states mixin dependencies through the shared base so they are declared once and are verifiable. A comment claiming a base class is not that mechanism, and it makes the recorded `ADR-019` candidate harder to read. Making the relationship explicit removes the contradiction without changing any output.

## Implementation Intent
Record the decision first, then act on the recommended branch: `TokenDisplay` inherits `MixinBase`. Add the base, remove the local `_out` annotation and the MRO comment at `scripts/agent/commands/token_display.py:26`, remove the mixin comment at `scripts/agent/commands/token_display.py:11`, and drop the `TYPE_CHECKING`-only `OutputPort` import at `scripts/agent/commands/token_display.py:8` that becomes unnecessary once the annotation resolves through the base; the `TYPE_CHECKING` block stays for `ContextStateView`, which `_print_token_line` still uses at `scripts/agent/commands/token_display.py:28`, so `agent.services.models` remains the module's only remaining `agent`-package graph edge besides the new edge to `mixin_base`. The value of `_out` is still the one `CommandRegistry.__init__` supplies; the `C3` linearization of `_ContextMixin` becomes `_ContextMixin, TokenDisplay, MixinBase, object`, so attribute lookup finds `MixinBase._out` with no conflict and no behavior change. The alternative base-free branch — state the composition requirement as the class contract and stop declaring the attribute — remains open pending owner confirmation. Do not duplicate the annotation in `cmd_context.py`, do not change `mixin_base.py`, and do not execute the merge.

## Requirements
- `REQ-001`: the decision on whether `TokenDisplay` is a mixin is recorded before the code change; the recorded decision is the recommended branch, treat it as a mixin and inherit `MixinBase`, because the shared-base rule in `mixin_base.py` states mixin dependencies through inheritance and `TokenDisplay` is the only composed class that does not follow it; the choice stays with the owner.
- `REQ-002`: `scripts/agent/commands/token_display.py`: `TokenDisplay` inherits `MixinBase`; the MRO comment and the local `_out` annotation at `scripts/agent/commands/token_display.py:26`, the mixin comment at `scripts/agent/commands/token_display.py:11`, and the now-unnecessary `TYPE_CHECKING` `OutputPort` import at `scripts/agent/commands/token_display.py:8` are removed; the annotation lives in exactly one place, `scripts/agent/commands/mixin_base.py:28`.
- `REQ-003`: no behavior change: the value of `_out` is the one `CommandRegistry.__init__` supplies, the printed lines are byte-identical, and `cmd_context.py` is not edited.
- `REQ-004`: the new edge is verified, not assumed: `uv run lint-imports` reports 10 kept, 0 broken after the change, and the graph scan output for `agent.commands.token_display`, `agent.commands.mixin_base`, and `agent.commands.cmd_context` is recorded; expected after execution: `token_display` fan-out 2 (`agent.commands.mixin_base`, `agent.services.models`), `mixin_base` fan-in 8 (was 7), `cmd_context` fan-in unchanged; the `ADR-019` candidate row keeps its recorded count, no approval is written, and no merge is executed.
- `REQ-005`: `uv run pytest tests/agent/commands/` stays green with no test edit, including `tests/agent/commands/test_cmd_context_refactor.py` and `tests/agent/commands/test_command_modules_import.py`; no new mypy finding appears in the module.
- `REQ-006`: `uv run ruff check scripts/agent/commands/token_display.py`, `uv run mypy scripts/agent/commands/token_display.py`, and `uv run python tools/run_validation_gates.py` pass.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/token_display.py` | Modify | Add `MixinBase` as the base; remove the MRO comment with the local `_out` annotation at `:26`, the mixin comment at `:11`, and the `TYPE_CHECKING` `OutputPort` import at `:8`. | `REQ-002` | `scripts/agent/commands/token_display.py:8,11,26` the type-only import, the comment, and the annotation, 1685 B `ADR-019` candidate (checked in Step 2, line numbers re-verified 2026-12-20; the Plan previously cited `:6-8,10,23`, where `:23` is the class line). | `tests/agent/commands/test_cmd_context_refactor.py`, `tests/agent/commands/test_command_modules_import.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/commands/mixin_base.py` | The single shared declaration of `_ctx` and `_out`; read only, unchanged. | `REQ-002` |
| `scripts/agent/commands/cmd_context.py` | The composition (`:43`) and the only production import (`:25`); read only, unchanged; MRO linearization checked. | `REQ-003` |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Candidate record (`:233`), read only; keeps its recorded count, no approval written. | `REQ-004` |
| `skills/DESIGN.md` | Import-layer contract the new edge must satisfy; the check run confirms it. | `REQ-004` |
| `.importlinter` | The 10 contract definitions; confirms the new intra-`agent` edge is not governed by any contract. | `REQ-004` |
| `tests/agent/commands/test_cmd_context_refactor.py` | Consumer of `_token_source_label` (`:12`), read only; must stay green. | `REQ-005` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the decision recorded in this Plan's Design section is inheritance, and no approval is written to the ADR.
- `AC-2` (`REQ-002`): `TokenDisplay` inherits `MixinBase` and declares no attribute it cannot provide; no comment claims a base it does not inherit; `_out` is declared in exactly one place.
- `AC-3` (`REQ-003`): the output port value and the printed lines stay identical; `cmd_context.py` is not edited.
- `AC-4` (`REQ-004`): `uv run lint-imports` reports 10 kept, 0 broken after the change; the post-change graph scan output is recorded; the `ADR-019` candidate row is unchanged.
- `AC-5` (`REQ-005`): `uv run pytest tests/agent/commands/` is green with no test edit; no new mypy finding in `token_display.py`.
- `AC-6` (`REQ-006`): ruff, mypy, and `uv run python tools/run_validation_gates.py` pass for the changed module.

## Tests
- `T-1` (`REQ-005`): existing commands tests stay green unchanged, including `test_cmd_context_refactor.py` (module path and helper unchanged) and `test_command_modules_import.py` (runtime import of `token_display` now pulls `mixin_base`, which is already import-safe).
- `T-2` (`REQ-004`): graph verification `uv run python tools/scan_import_graph.py agent.commands.token_display agent.commands.mixin_base agent.commands.cmd_context` and `uv run lint-imports`; output recorded in the execution notes.
- `T-3` (`REQ-006`): mypy and ruff on `token_display.py`; annotation resolves through the base, no unused-import finding.

## Documentation Impact
No documentation content change: the command documentation describes behavior, not class composition. The `ADR-019` candidate record keeps its recorded count; the HEAD re-verification is recorded as evidence in this Plan, and no approval is written from this issue. No implementation-reference duplication and no historical note.

## Assumptions
- The decision record lands in this Plan's Design section before the code change, per `REQ-001`; the Plan is the record the Issue requires, and the commit carries it.
- Inheritance is recommended over the base-free contract branch because the project's stated mechanism for mixin dependencies is inheritance through `MixinBase` (`mixin_base.py` docstring), and `TokenDisplay` is the only composed mixin that does not follow it; the base-free branch remains open pending owner confirmation.
- The `C3` MRO of `_ContextMixin(MixinBase, TokenDisplay)` becomes `TokenDisplay, MixinBase` in that order after the change; attribute lookup and the `CommandRegistry.__init__` override produce identical behavior, verified by the unchanged output tests.
- Removing the `TYPE_CHECKING` `OutputPort` import is required by ruff once the local annotation is removed; the graph edge to `agent.output_port` disappears from `token_display` as a consequence, recorded in `REQ-004`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `TokenDisplay` is intended to be a mixin at all, since it is the only composed class that does not inherit the shared base. | No repository record states an intent to keep `TokenDisplay` base-free; the `mixin_base.py` docstring states each mixin inherits `MixinBase`. | Recommended option recorded in Design: inheritance. The base-free branch (state the composition contract, declare no attribute) remains open pending owner confirmation; choosing it would replace `REQ-002` with a comment-and-annotation removal only. | False |
| UNK-02 | Whether the owner approves the recorded `ADR-019` merge of `token_display.py` into `cmd_context.py`. | The ADR record has no per-candidate approval entry at HEAD. | Answered as out-of-scope for this Plan: the merge is not executed here; re-scan the graph after this change before any merge decision because the new edge changes `token_display`'s graph shape. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/token_display.py` | Modify | Medium: new import edge and MRO change, no behavior change | 1 | High (83% single author) | not applicable (rsynced) |

Module size notes:
- scripts/agent/commands/token_display.py: 1685 B, headroom 31083 B

## Design
- Path B classification: decision-dependent classification trigger — whether `TokenDisplay` is a mixin decides between an added inheritance edge and an annotation removal; the executed branch adds one import edge to a single file.
- Architecture analysis: one new intra-`agent` edge `agent.commands.token_display -> agent.commands.mixin_base`; no layer contract covers intra-`agent` edges (the 10 contracts are cross-package forbidden rules), so `uv run lint-imports` is expected to stay at 10 kept, 0 broken, confirmed by the run per `REQ-004`; `mixin_base.py` is not edited and stays outside the candidate rule at fan-in 7 before the change, 8 after.
- Dependency graphing (`tools/scan_import_graph.py` at HEAD `7a1e0d968`): `agent.commands.token_display` fan-in 1, fan-out 2 (`agent.output_port`, `agent.services.models`), no cycle; after execution the expected fan-out is 2 (`agent.commands.mixin_base`, `agent.services.models`) because the `TYPE_CHECKING` `agent.output_port` edge drops; `agent.commands.mixin_base` fan-in 7 becomes 8; `agent.commands.cmd_context` fan-in 1, fan-out 10, unchanged. The `ADR-019` candidate status of `token_display.py` (1685 B, single importer) does not change; re-scan before any merge decision per the Issue.
- Consumer scan: `scripts/agent/commands/token_display.py` consumers are `scripts/agent/commands/cmd_context.py:25` (production, unchanged) and `tests/agent/commands/test_cmd_context_refactor.py:12` (module path unchanged); `scripts/agent/commands/mixin_base.py` consumers are the seven command modules (`cmd_tooling.py`, `cmd_mcp.py`, `cmd_config_stats.py`, `cmd_session.py`, `cmd_context.py`, `cmd_config_display.py`, `cmd_debug.py`), and the new edge makes the eighth consumer `token_display.py` — adding `TokenDisplay` to the base hierarchy does not change any other mixin's behavior because attribute lookup order is preserved for them; no test pins the module's import list or the comment text.
- Predictable fallout check: module size — `scripts/agent/commands/token_display.py` shrinks slightly, stays a `ADR-019` candidate under the same rule, baseline row unchanged; skill size — no covered instruction file changes; pinned counts — `tests/agent/commands/test_command_modules_import.py:29` pins the discovered module count (`>= 18`) which is unchanged (no new file); the ADR-file-count pins in `tests/tools/test_check_adr_structure.py` are unaffected by this Plan (no ADR file touched), although those pins changed after the recorded revision, `:299` 17 to 18 and `:755` 19 to 20, because an unrelated ADR file was added by another plan — re-verified 2026-12-20, so the run must read the current pins, not the plan-time values; tool inventory — no tool added or removed; generated blocks — no generated text quotes `scripts/agent/commands/token_display.py` outside the reference table entries; documentation consistency — no docs change, commands-domain check unaffected.
- Design decision (`REQ-001`, `UNK-01`, alternatives): inheritance was chosen over the base-free contract branch because (1) the shared-base rule is the project's stated mechanism for mixin dependencies and `TokenDisplay` is its only exception, (2) inheritance removes the contradiction without re-adding the annotation anywhere, and (3) the base-free branch would leave the single-declaration rule broken in prose only. The alternatives remain open: the owner may prefer the module to stay base-free, in which case the composition requirement is stated as the class contract and the annotation is removed instead of resolved through a base.

## Implementation steps
1. **Phase 1: Record the decision**
   - [ ] Record the inheritance decision (`REQ-001`; decision recorded in this Plan's Design section), no file change.
2. **Phase 2: Core change**
   - [ ] Make `TokenDisplay` inherit `MixinBase`; remove the MRO comment with the local `_out` annotation, the mixin comment, and the `TYPE_CHECKING` `OutputPort` import; no behavior change and no edit of `cmd_context.py` (`REQ-002`, `REQ-003`; `scripts/agent/commands/token_display.py`).
3. **Phase 3: Verification**
   - [ ] Run `uv run lint-imports` and `uv run python tools/scan_import_graph.py agent.commands.token_display agent.commands.mixin_base agent.commands.cmd_context`; record the post-change output and the `mixin_base` fan-in change from 7 to 8 (`REQ-004`).
4. **Phase 4: Validation & Deployment**
   - [ ] Run `uv run pytest tests/agent/commands/`, `uv run mypy scripts/agent/commands/token_display.py`, `uv run ruff check scripts/agent/commands/token_display.py`, and `uv run python tools/run_validation_gates.py` (`REQ-005`, `REQ-006`, `AC-6`; no test edit).
   - [ ] Hand off to `skills/deploy/SKILL.md` for the `scripts/agent/commands/token_display.py` change; prerequisite: the change is committed and pushed first, and deploying is the user's decision (approval gate) (`AC-6`; `scripts/agent/commands/token_display.py`).

### Release units
**Unit**: decision, the single module change, and the verification output | **Phases**: 1, 2, 3 | **Reason**: the change is one file and its verification evidence (graph and lint runs) belongs with the same commit; no test, documentation, or ADR row is edited, so there is nothing to split.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/commands/token_display.py` | Static, annotation resolves through the base | `uv run mypy scripts/agent/commands/token_display.py` | No new finding; no unused import. |
| `scripts/agent/commands/token_display.py` | Graph, new edge recorded | `uv run python tools/scan_import_graph.py agent.commands.token_display agent.commands.mixin_base agent.commands.cmd_context` | `token_display` fan-in 1, fan-out 2 (`mixin_base`, `agent.services.models`); `mixin_base` fan-in 8; `cmd_context` unchanged; no cycle. |
| `scripts/` | Import-layer contract | `uv run lint-imports` | 10 kept, 0 broken. |
| `tests/agent/commands` | Regression, output unchanged | `uv run pytest tests/agent/commands/` | Green with no test edit. |
| `docs/` | Documentation quality gates | `uv run python tools/run_validation_gates.py` | Passes. |

## Risks
- **Risk**: the owner decides `TokenDisplay` must stay base-free, which reopens the executed branch → **Mitigation**: `UNK-01` records the open decision with the recommended branch; the base-free branch removes the comment and annotation instead of adding the base, and no consumer of the module depends on the current annotation, so switching branches costs only the file row.
- **Risk**: the new edge could conflict with a future `ADR-019` merge decision for `token_display.py` → **Mitigation**: the merge stays gated per candidate and is not executed here; the post-change graph scan is recorded, and the plan notes that `mixin_base` fan-in 7→8 does not make `mixin_base` a candidate but changes `token_display`'s graph shape, so any merge evaluation must re-scan after this change.
- **Risk**: MRO order change could alter attribute lookup for composed classes → **Mitigation**: `C3` linearization of `_ContextMixin` places `TokenDisplay` before `MixinBase`, and `_out` is resolved through `MixinBase` then overridden by `CommandRegistry.__init__`; the output tests pin the printed lines, so a lookup change would fail `T-1`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the inheritance decision (`REQ-001`) | Completed | 20261220-221631 | 20261220-221631 | N/A: decision recorded in this Plan's Design section Inheritance branch recorded as the decision in this Plan's Design section (REQ-001, UNK-01). |
| 2 | Add the base, remove the comment, annotation, and type-only import (`REQ-002`) | Completed | — | 20261220-221631 | `scripts/agent/commands/token_display.py` |
| 3 | Run lint-imports and the graph scan, record output (`REQ-004`) | Completed | 20261220-221631 | 20261220-221631 | N/A: verification only, no file row lint-imports 10 kept 0 broken; graph scan recorded in the procedure's Step 3 notes; fan-out stayed 2 (REQ-004). |
| 4 | Run tests, mypy, ruff, gates, and deploy hand-off (`REQ-005`, `REQ-006`) | In Progress | 20261220-221631 | — | `scripts/agent/commands/token_display.py` Commands suite 472 passed, mypy Success, ruff Pass, end-of-unit full run pytest+diff-cover Pass (one earlier gate pytest Fail was not reproducible across two reruns of the identical command). Plan target-table deviation: the base-order swap at scripts/agent/commands/cmd_context.py:43 was required by the inheritance; deploy hand-off awaits the user's request. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-194304_01_scripts_agent_commands_token_display.py.md | 2,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-114229_cmdrev004_token-display-mro-coupling.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-132013
- **Evidence revision**: 7a1e0d9688cb945091149e5622fd3478c5b80657
- **Related target files**: `scripts/agent/commands/token_display.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Unresolved Questions and AI Implementation Instruction; decision recorded before the code change, inheritance recommended (checked in Step 2) | N/A: decision record, no file row | Phase 1 | AC-1 | — | Needs confirmation |
| REQ-002 | Required Changes; `scripts/agent/commands/token_display.py:26` annotation with the MRO comment, `:11` comment, `:8` type-only import (checked in Step 2, line numbers re-verified 2026-12-20) | `scripts/agent/commands/token_display.py` | Phase 2, 4 | AC-2 | T-3 | Confirmed by repository evidence |
| REQ-003 | Constraints; no behavior change, annotation declared in exactly one place, `cmd_context.py` not edited (checked in Step 2) | N/A: verification only, no file row | Phase 2 | AC-3 | T-1 | Confirmed by repository evidence |
| REQ-004 | Required Changes and Testing Expectations; graph and lint-imports verification of the new edge, fan-in 7→8 recorded, candidate count kept (checked in Step 2/3) | N/A: verification only, no file row | Phase 3 | AC-4 | T-2 | Confirmed by repository evidence |
| REQ-005 | Testing Expectations; existing commands tests green, `tests/agent/commands/test_cmd_context_refactor.py:12`, mypy resolution (checked in Step 2) | N/A: verification only, no file row | Phase 4 | AC-5 | T-1, T-3 | Confirmed by repository evidence |
| REQ-006 | Testing Expectations; ruff, mypy, validation gates (checked in Step 2) | N/A: verification only, no file row | Phase 4 | AC-6 | T-3 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-194304 -->
