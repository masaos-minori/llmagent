## Goal
- Move `reset_session_stats()` and `refresh_session_correlation()` verbatim out of `scripts/agent/commands/mixin_base.py` into a new state-layer module `scripts/agent/session_lifecycle.py`, repoint the two services import sites and the one direct test import, update the `reset_session_stats()` docstring caller list to the services that actually call it, regenerate the generated API index, and state the ownership rule (session-lifecycle state operations live in the state layer; the command layer formats) in `agent_04_01` - so no module under `scripts/agent/services/` imports from `scripts/agent/commands/` anymore.

## Priority
Medium

## Scope
- **In-Scope**: new `scripts/agent/session_lifecycle.py`; deletion of the two helpers from `scripts/agent/commands/mixin_base.py`; import repointing in `scripts/agent/services/session_transition.py` (`:29`), `scripts/agent/services/conversation_service.py` (`:14`), `scripts/agent/repl_input_loop.py` (only the helper import replrev008's executed procedure `_03` introduced), and `tests/agent/test_session_correlation_refresh.py` (`:13`); regeneration of `docs/23_agent/agent_14_reference-api-subpackages-generated.md`; one ownership sentence in `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`.
- **Out-of-Scope**: `MixinBase` itself and its `_out: OutputPort = CliOutputPort()` line (owned by `replrev001`/`replrev009`, Issue Constraint bullet 3); what `reset_session_stats()` resets (owned by `sessrev007`, which lands after this Plan); the startup correlation call site at `scripts/agent/repl_input_loop.py:122` and its routing (owned by `replrev008`, whose three procedures landed in commit 64c51e0b8 - this Plan only repoints the import that replrev008's procedure `_03` added); the seven `cmd_*` imports of `MixinBase` (unchanged); a new intra-agent `.importlinter` contract (Issue Out-of-Scope, Unresolved Question 1 deliberately left open); the lazy-import comments in `cmd_context.py`/`cmd_session.py` (they keep their behavior; removing them is not this relocation).
- **Dependencies**: one execution-order dependency on an already-Frozen plan's implementation procedures (executed in commit 64c51e0b8, verified at HEAD 146f02001), recorded as the `Depends on` bullet below; plus a declared forward edge: `sessrev007` and `sessrev012` will declare this Plan as their predecessor.
  - **Depends on**: `plans/done/20261215-115012_replrev008_dedup-session-correlation-refresh.md` | shared target rows | `scripts/agent/repl_input_loop.py` (helper import site), `scripts/agent/commands/mixin_base.py` (refresh docstring row): replrev008's three executed procedures `implementations/20261215-121053_01_tests_agent_test_session_correlation_refresh.py.md`, `implementations/20261215-121053_02_scripts_agent_commands_mixin_base.py.md`, `implementations/20261215-121053_03_scripts_agent_repl_input_loop.py.md` executed first (commit 64c51e0b8) - `_03` turned the inline copy into a call of the helper imported from `agent.commands.mixin_base` (`scripts/agent/repl_input_loop.py:17` at HEAD 146f02001), which this Plan repoints (the Issue's Dependencies line: "do this relocation after it, so ... only one import site has to move"; verification pins the procedure filenames).

## Background
- Helpers at HEAD `e18fd3440` in `scripts/agent/commands/mixin_base.py` (51 lines): `reset_session_stats()` `:19-27` (resets `stat_turns`, `stat_tool_calls`, `stat_tool_errors`, `stat_latency = {}`; stale docstring caller list "Used by _cmd_clear, _load_session, and session_restore service" at `:21`) and `refresh_session_correlation()` `:30-39` (no-op when `ctx.services_required.tools is None` or `ctx.session.session_id is None`). `MixinBase` `:41-50` is the annotation base with `_ctx: AgentContext` and `_out: OutputPort = CliOutputPort()`.
- Import census (verified at HEAD): production imports of the helpers are exactly `scripts/agent/services/session_transition.py:29` (both) and `scripts/agent/services/conversation_service.py:14` (`reset_session_stats` only); call sites `scripts/agent/services/session_transition.py:83` (`_refresh_correlation` wrapper), `:187` and `:195` (`_commit`, `_commit_clear`), `scripts/agent/services/conversation_service.py:48` (`clear_conversation`). The seven `cmd_*` modules import only `MixinBase` (`scripts/agent/commands/cmd_mcp.py:26`, `scripts/agent/commands/cmd_session.py:26`, `scripts/agent/commands/cmd_config_stats.py:18`, `scripts/agent/commands/cmd_config_display.py:25`, `scripts/agent/commands/cmd_tooling.py:12`, `scripts/agent/commands/cmd_context.py:24`, `scripts/agent/commands/cmd_debug.py:13`) - no command mixin calls either helper, as the Issue claims. Test-side direct import: `tests/agent/test_session_correlation_refresh.py:13`.
- Patch-target census (verified): `patch("agent.services.session_transition.reset_session_stats")` at `tests/agent/services/test_session_transition.py:257`, `:361` and `tests/agent/services/test_conversation_service.py:214`; `patch("agent.services.session_transition.refresh_session_correlation")` at `tests/agent/services/test_session_transition.py:261`. These patch the name inside the consuming module and are relocation-neutral (the names stay imported into `session_transition.py`). Only the direct module-path import at `tests/agent/test_session_correlation_refresh.py:13` must move.
- The inline startup copy is gone: replrev008's three procedures executed in commit 64c51e0b8 (verified at HEAD 146f02001). `scripts/agent/repl_input_loop.py` imports `refresh_session_correlation` at `:17` and calls it at `:122` in the startup path; `tests/agent/test_session_correlation_refresh.py` carries the pinned startup cases. replrev008 is archived in `issues/done/`, its plan in `plans/done/`, its three procedures in `implementations/`.
- `.importlinter` contracts are cross-layer only (`shared-is-leaf`, `db-only-uses-shared`, `rag-no-agent-or-mcp_servers`, `mcp_servers-no-agent`, `agent-no-mdq`/eventbus/audit_store rules) - the services-to-commands import is a convention violation, not a lint failure; no contract changes in this Plan (Issue Unresolved Question 1 stays open by decision).
- Destination decision pinned by verification (Issue Unresolved Question 2, recommendation adopted): `agent/context.py` is 485 lines and already at the `skills/DESIGN.md` File Split Rule trigger (over 400 lines, multiple responsibilities), so the helpers go into a new small state-layer module `scripts/agent/session_lifecycle.py` next to it. Cycle check: the new module needs `AgentContext` only under `TYPE_CHECKING` (`from __future__ import annotations`), imports nothing at runtime, and nothing imports back into it - no new cycle.
- Generated index: `docs/23_agent/agent_14_reference-api-subpackages-generated.md:51-52` lists both helpers against `mixin_base.py`; `rg` at HEAD finds no helper rows in `agent_13` or `agent_12`. Manifest regeneration is required (the new module adds a row pair at its own path).
- Baselines (`uv run pytest --collect-only` at HEAD): `tests/agent/test_session_correlation_refresh.py` + `tests/agent/services/test_conversation_service.py` 23 collected together, `tests/agent/services/test_session_transition.py` 19, `tests/agent/commands` 463; re-captured at execution time (after replrev008's procedure `_01` lands). `uv run ruff check scripts/agent`, `uv run mypy scripts/agent`, `PYTHONPATH=scripts uv run lint-imports` green at HEAD.

## Problem
The only services-to-commands import edge in the session path exists solely to reach two session-lifecycle helpers that live in the CLI mixin base: `scripts/agent/services/session_transition.py:29` and `scripts/agent/services/conversation_service.py:14` import upward from `scripts/agent/services/` into `scripts/agent/commands/`, making the package dependency bidirectional and putting session reset rules under the CLI layer.

## Reason for Change
`SessionTransitionService` is the single owner of session changes and the helpers are its internal steps; relocating them below both layers removes the bidirectional edge, is the cheapest step toward an enforceable intra-agent direction rule, and keeps future reset-semantics work (`sessrev007`) out of the CLI layer.

## Implementation Intent
Session-lifecycle state operations live next to the state they mutate (`RuntimeStats` and the MCP tools handle are `AgentContext` fields), in a module both `commands` and `services` can import downward. This is a pure relocation: signatures, bodies, and pinned no-op conditions stay byte-identical; only the stale docstring caller list and the import sites move.

## Requirements
- `REQ-001`: create `scripts/agent/session_lifecycle.py` (state-layer module under `scripts/agent/`) containing both functions with byte-identical bodies and signatures; `from __future__ import annotations`, `typing.TYPE_CHECKING`-only import of `AgentContext` from `agent.context` (no runtime import, mirroring the helpers' current `TYPE_CHECKING` usage in `mixin_base.py`); a module docstring naming its responsibility (session-lifecycle state operations on `AgentContext`). The `reset_session_stats()` docstring caller list is corrected to name the actual callers - `conversation_service.clear_conversation`, `SessionTransitionService._commit` / `_commit_clear`, and the startup path in `repl_input_loop` (Issue Required Changes bullet 5); `refresh_session_correlation()`'s docstring moves with the text as it exists after replrev008 procedure `_02` runs (its "MUST be called" and no-op sentences are kept verbatim; Issue Constraint bullet 2).
- `REQ-002`: `scripts/agent/commands/mixin_base.py` keeps only `MixinBase` and the imports it still needs (`agent.commands.output_port`, `TYPE_CHECKING` `AgentContext`): the two module-level functions are deleted; the module docstring and `MixinBase` (including `_out: OutputPort = CliOutputPort()` and the `CommandRegistry.__init__` override comment) are untouched (Issue Required Changes bullet 3, Constraint bullet 3, Acceptance Criteria 3).
- `REQ-003`: repoint every direct import of the helpers in the same commit: `scripts/agent/services/session_transition.py:29` and `scripts/agent/services/conversation_service.py:14` to `from agent.session_lifecycle import ...`; `scripts/agent/repl_input_loop.py` - the helper import introduced by replrev008 procedure `_03` (the declared dependency landed: verified at HEAD 146f02001 via commit 64c51e0b8 - the helper import sits at `scripts/agent/repl_input_loop.py:17` and the startup call at `:122`; the Issue's un-landed no-op contingency does not apply, Issue Required Changes bullet 2); `tests/agent/test_session_correlation_refresh.py:13`. Import placement follows ruff/isort ordering (verified at execution by `uv run ruff check scripts/agent`). No `agent.commands.mixin_base` import of a helper remains anywhere: `rg "from agent.commands.mixin_base import"` hits only the seven `MixinBase` imports (Issue Acceptance Criteria 1-2).
- `REQ-004`: test patch targets: `tests/agent/services/test_session_transition.py:257`, `:261`, `:361` and `tests/agent/services/test_conversation_service.py:214` stay byte-identical (they patch the imported names in `agent.services.session_transition`, which keep the same names - Issue Constraint bullet 1 as scoped by verification's relocation-neutral finding); `tests/agent/test_session_correlation_refresh.py` changes only its import line `:13`, keeping all pinned guard tests (`tools is None`, `session_id is None`, single `str` call) byte-identical (Issue Constraint bullet 2).
- `REQ-005`: regenerate the generated index: run `uv run python tools/generate_reference_table.py --manifests` so `agent_14` rows `:51-52` move from `mixin_base.py` to the `scripts/agent/session_lifecycle.py` row (top-level public functions are manifest entries; the new module adds a row pair, the `mixin_base.py` row loses them); `agent_13` is regenerated by the same guarded pipeline and is expected to show no change (no helper rows at HEAD; census recorded). `agent_12` has no helper rows.
- `REQ-006`: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` gains one ownership sentence under "Key Constraints / Separation of State Scopes" (`:166-168`): session-lifecycle state operations (counter reset, correlation refresh) live in the state layer (`agent.session_lifecycle`) and are called by services; the command layer only formats (Issue Documentation Impact). No `.importlinter` contract is added in this Plan (Issue Unresolved Question 1 stays open; Recording it in `skills/DESIGN.md`/`rules/env.md` is deferred to a separate decision, per the Documentation Impact row).
- `REQ-007`: the relocation is behavior-preserving end to end: the four target suites (`tests/agent/test_session_correlation_refresh.py`, `tests/agent/services/test_session_transition.py`, `tests/agent/services/test_conversation_service.py`, `tests/agent/commands`) collect identical counts before and after; `PYTHONPATH=scripts uv run lint-imports` stays green with no contract edits; `uv run mypy scripts/agent` and `uv run ruff check scripts/agent` green; `reset_session_stats()` still resets exactly the four fields and `refresh_session_correlation()`'s guard conditions are byte-identical (Issue Acceptance Criteria 4, Testing Expectations bullet 1).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/session_lifecycle.py` | Create: the two helpers moved byte-identically (TYPE_CHECKING-only `AgentContext` import); corrected caller-list docstring | Session-lifecycle state must live below both callers; `agent.context` is over the split trigger | REQ-001 | `scripts/agent/commands/mixin_base.py:19-39` (moved verbatim), `scripts/agent/context.py` (485 lines, rejected host) | `tests/agent/test_session_correlation_refresh.py` | Pending |
| `scripts/agent/commands/mixin_base.py` | Modify: delete the two module-level helpers; `MixinBase` and its imports untouched | The command mixin base must contain no session-lifecycle function | REQ-002 | `scripts/agent/commands/mixin_base.py:19-39` | none (suites below) | Pending |
| `scripts/agent/services/session_transition.py` | Modify: import line `:29` repointed to `agent.session_lifecycle` | Removes the services-to-commands edge | REQ-003, REQ-007 | `scripts/agent/services/session_transition.py:29`, `:83`, `:187`, `:195` | `tests/agent/services/test_session_transition.py` (patch targets unchanged) | Pending |
| `scripts/agent/services/conversation_service.py` | Modify: import line `:14` repointed | Removes the second services-to-commands edge | REQ-003 | `scripts/agent/services/conversation_service.py:14`, `:48` | `tests/agent/services/test_conversation_service.py` | Pending |
| `scripts/agent/repl_input_loop.py` | Modify: repoint the helper import added by replrev008 procedure `_03` (import landed at `scripts/agent/repl_input_loop.py:17`, verified at HEAD 146f02001) | The third import site must land in the same commit set | REQ-003 | replrev008 procedure `implementations/20261215-121053_03_scripts_agent_repl_input_loop.py.md` (executed, commit 64c51e0b8); HEAD helper import `scripts/agent/repl_input_loop.py:17`, call `:122` | `tests/agent/test_repl.py` (startup path) | Pending |
| `tests/agent/test_session_correlation_refresh.py` | Modify: import line `:13` from `agent.session_lifecycle`; all tests byte-identical | Direct import of a moved module path | REQ-004 | `tests/agent/test_session_correlation_refresh.py:13` | itself | Pending |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Regenerate (tool-owned): helper rows move from the `mixin_base.py` row to the new `session_lifecycle.py` row | Manifests record top-level public functions | REQ-005 | `docs/23_agent/agent_14_reference-api-subpackages-generated.md:51-52` | docs gates | Pending |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify: one ownership sentence under "Key Constraints / Separation of State Scopes" | Issue Documentation Impact | REQ-006 | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:166-168` | docs gates | Pending |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/context.py` | The rejected host (485 lines, File Split Rule trigger) and the `AgentContext`/`RuntimeStats` definitions the helpers type against | REQ-001 |
| `skills/DESIGN.md` | File Split Rule and module-boundary guidance behind the destination decision (Issue Unresolved Question 2) | REQ-001, Assumptions |
| `.importlinter` | Confirms contracts are cross-layer only; stays byte-identical in this Plan (no new contract) | REQ-007, Out-of-Scope |
| `plans/done/20261215-115012_replrev008_dedup-session-correlation-refresh.md` | Declared predecessor: its "Alternatives considered" deliberately deferred this relocation to this Plan | Dependencies |
| `implementations/20261215-121053_02_scripts_agent_commands_mixin_base.py.md`, `implementations/20261215-121053_03_scripts_agent_repl_input_loop.py.md` | replrev008's executed procedures that created the shared rows this Plan moves (docstring text, helper import site) | Dependencies, REQ-001 |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | `:51-52` the current helper rows that regeneration must relocate | REQ-005 |
| `tests/agent/services/test_session_transition.py` | `:257`, `:261`, `:361` patch targets proven relocation-neutral | REQ-004 |

## Acceptance Criteria
- AC-1 (REQ-003): `rg "from agent.commands.mixin_base import" scripts/ tests/` reports only the seven `MixinBase` imports plus `MixinBase` - no helper import anywhere; `rg "from agent.session_lifecycle import"` hits `session_transition.py`, `conversation_service.py`, `test_session_correlation_refresh.py`, and `repl_input_loop.py` (or a recorded no-op note if replrev008 procedures have not landed).
- AC-2 (REQ-001, REQ-002): each helper has exactly one definition, in `scripts/agent/session_lifecycle.py` (`rg -n "def reset_session_stats|def refresh_session_correlation" scripts/` - one match each); `scripts/agent/commands/mixin_base.py` contains no `def` other than the class body (`MixinBase` only; AC-3).
- AC-3 (REQ-002): `MixinBase` and its module docstring are absent from the diff hunk except the deleted helper block; the `_out: OutputPort = CliOutputPort()` line is byte-identical.
- AC-4 (REQ-007): the four target suites pass with identical collected counts before/after (baselines above); `PYTHONPATH=scripts uv run lint-imports` green with `.importlinter` absent from the diff; `uv run mypy scripts/agent` and `uv run ruff check scripts/agent` green.
- AC-5 (REQ-004): `git diff` shows no change in `tests/agent/services/test_session_transition.py` or `tests/agent/services/test_conversation_service.py`; in `test_session_correlation_refresh.py` the only diff line is the import at `:13`.
- AC-6 (REQ-005): regenerated `agent_14` lists `reset_session_stats` and `refresh_session_correlation` against `scripts/agent/session_lifecycle.py` and no longer against `mixin_base.py`; the regeneration diff touches only the generated files and the manifest.
- AC-7 (REQ-006): `agent_04_01` contains the one ownership sentence and no `.importlinter` decision text; `uv run python tools/check_docs_quality.py` green.
- AC-8 (all): `uv run pytest tests/agent -q` and full `uv run pytest` pass at execution-time baselines (no test-count delta from this Plan); `uv run python tools/run_validation_gates.py --full` green.

## Tests
- No test added or deleted: the Plan moves one import line per affected file and the suites must collect identically before and after (Issue Testing Expectations bullet 1). Expected collections at execution time (after replrev008 procedures land): `tests/agent/test_session_correlation_refresh.py` + `tests/agent/services/test_conversation_service.py` 23 at HEAD (replrev008 `_01` adds pinned cases; re-captured), `test_session_transition.py` 19, `tests/agent/commands` 463, `tests/agent/test_repl.py` 104 (startup path lock).
- Behavior locks (byte-identical): `TestHelperGuards` and the flow tests in `test_session_correlation_refresh.py` (`:32-45` helper calls, both `is None` no-ops, single `str` call), the spy assertions at `tests/agent/services/test_session_transition.py:257-261`, `:361` and `tests/agent/services/test_conversation_service.py:214` patch targets.
- Before/after comparison: run the four target suites before the code change (HEAD or post-replrev008 state) and after, expecting identical results (Issue Testing Expectations bullet 1).
- Static: `PYTHONPATH=scripts uv run lint-imports`, `uv run mypy scripts/agent`, `uv run ruff check scripts/agent`.

## Documentation Impact
Required: `agent_14` regeneration (helper rows relocate to `scripts/agent/session_lifecycle.py`; `agent_13` re-checked by the same `--manifests` pipeline, expected unchanged - recorded); one ownership sentence in `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` ("Key Constraints / Separation of State Scopes"). Not touched: `skills/DESIGN.md` and `rules/env.md` - the direction-contract decision (Issue Unresolved Question 1) is explicitly deferred out of this Plan; if a later decision enforces it, it records there, not here.

## Assumptions
- Owner-confirmed decision (Issue Unresolved Question 2, per the batch recommendation policy): destination is a new state-layer module `scripts/agent/session_lifecycle.py`, not `agent.context`. Evidence: `agent/context.py` is 485 lines and already at the `skills/DESIGN.md` File Split Rule trigger (over 400 lines with four responsibilities); adding lifecycle behavior worsens the trigger, while a dedicated module imports nothing at runtime (TYPE_CHECKING-only `AgentContext`) and nothing imports back into it - verified cycle-free. Both layers already import top-level `agent.*` modules, so the direction is downward for every caller.
- Issue Unresolved Question 1 is deliberately not decided here (per the Issue's own Out-of-Scope and the AI instruction "Do not add an importlinter contract"): the Plan keeps direction as a documented convention; a contract row in `.importlinter` remains a separate future decision to be recorded in `skills/DESIGN.md` and `rules/env.md`.
- Execution-order assumption: replrev008's three procedures executed before this Plan (declared `Depends on`; verified landed at HEAD 146f02001 via commit 64c51e0b8). Consequences pinned: `mixin_base.py`'s `refresh_session_correlation` docstring moves as the text `_02` left it (startup carve-out at `scripts/agent/commands/mixin_base.py:33-35`); `repl_input_loop.py` carries the helper import from `agent.commands.mixin_base` at `scripts/agent/repl_input_loop.py:17` that this Plan repoints, with the startup call at `:122`. The un-landed contingency did not trigger.
- Step 8b overlap judgment (sequencing): `tools/finalize_plan.py --stage post-freeze` reported 2 overlaps, both non-conflicting: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` (with Frozen `sessrev010` and `sessrev011` - their title-truncation/target-ownership rows; 006 adds one sentence under "Key Constraints / Separation of State Scopes", a different section) and `scripts/agent/repl_input_loop.py` (with Frozen `sessrev003` - its `:27` `SchemaMissingError` import repoint; 006 edits the helper-import line created by replrev008 procedure `_03`, a different row). The declared predecessor is replrev008's executed procedures (not a Frozen-plan target row); the later `sessrev012` will share the `session_transition.py` import block - 006 lands first, declared there. All are sequencing, not design conflicts; each lands in its own commit.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The exact `repl_input_loop.py` import line and `mixin_base.py` docstring text at execution time (produced by replrev008 procedures `_02`/`_03`) | Resolved during revalidation at HEAD 146f02001 | Verified landed (commit 64c51e0b8): import at `scripts/agent/repl_input_loop.py:17`, call at `:122`, post-`_02` docstring at `scripts/agent/commands/mixin_base.py:30-38`; re-confirm at execution start | False |
| UNK-02 | Whether `generate_reference_table.py --manifests` also churns unrelated manifest rows (e.g., rows added by replrev008 edits) | Manifest diff not inspectable pre-execution | Gate step reviews the regeneration diff and reports every changed row; unrelated churn is reported, not hidden | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/session_lifecycle.py` | Create | High: new state-layer module on the session-change path; every session reset and correlation refresh flows through it | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/agent/commands/mixin_base.py` | Modify | Medium: two module-level helpers deleted; every mixin's import line stays but the module's public surface shrinks | 1 | High (92% single author) | not applicable (rsynced) |
| `scripts/agent/services/session_transition.py` | Modify | Low: import line repointed only | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/conversation_service.py` | Modify | Low: import line repointed only | 1 | High (90% single author) | not applicable (rsynced) |
| `scripts/agent/repl_input_loop.py` | Modify | Low: import line repointed only (row depends on replrev008 procedures landing first) | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_session_correlation_refresh.py` | Modify | Low: import line repointed only | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low: tool-owned regeneration | 30 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify | Low: one prose sentence added | 4 | High (100% single author) | not applicable (rsynced) |

## Design

This task is classified as **Path A**. It is a byte-identical relocation of two module-level functions with a mechanical import sweep, zero behavior change, zero test-count delta, and characterization already provided by the pinned guard tests. Path B was rejected: no redesign, no API change, no migration of callers beyond import lines, and the Issue's AI instruction ("Move the two functions and nothing else") forbids anything larger.

**Design decision 1 (new state-layer module, not `agent.context`).**
- **Decision**: create `scripts/agent/session_lifecycle.py` (about 40 lines) as the destination.
- **Alternatives considered**: append to `agent.context` (rejected - 485 lines, File Split Rule trigger, four existing responsibilities); put helpers under `agent/services/` (rejected - the command layer legitimately imports services lazily, but a *startup* caller `repl_input_loop` plus future command use would import service behavior for a pure state mutation; the state layer is the neutral spot both Issue Intent and `skills/DESIGN.md` boundaries favor); keep in `mixin_base` with a re-export (rejected - `check_compat_shims.py` bans re-export shims and the Issue's whole point is removing the edge).
- **Compatibility impact**: none external - the functions are module-level, not class members; every caller imports by name.

**Design decision 2 (byte-identical move, docstring caller list as the only text edit).**
- **Decision**: bodies and signatures unchanged; only `reset_session_stats`'s stale caller list is corrected; `refresh_session_correlation`'s docstring moves verbatim after replrev008 `_02`.
- **Alternatives considered**: folding the helpers into `SessionTransitionService` methods (rejected - `clear_conversation` and the startup path need them without a service instance; the Issue pins "relocation, not a redesign"); modernizing the bodies (rejected - Constraint: keep pinned no-op conditions).
- **Compatibility impact**: zero runtime behavior delta; mypy sees the same signatures at new module paths.

**Consumer scan.** Import sites: `scripts/agent/services/session_transition.py:29`, `scripts/agent/services/conversation_service.py:14`, `tests/agent/test_session_correlation_refresh.py:13`, plus replrev008's `repl_input_loop.py` import (dependency). Patch targets: four consuming-module patches (`tests/agent/services/test_session_transition.py:257/:261/:361`, `tests/agent/services/test_conversation_service.py:214`) verified relocation-neutral. `MixinBase` importers (seven `cmd_*` modules) do not touch the helpers. Manifest consumers: `agent_14:51-52` (regenerated). No other references found (`rg reset_session_stats|refresh_session_correlation` census).

**Predictable fallout check.** ruff/isort will order the new imports (verified by `ruff check`); mypy tracks the new module paths (no `TYPE_CHECKING` cycle); `lint-imports` is unchanged by construction (no contract edits, no cross-layer additions - the new module sits inside `agent` and imports only `agent.context` under TYPE_CHECKING). `agent_13` regeneration is a no-op (census). Test counts unchanged in all four target suites; `test_docstrings` baseline additions: none (both docstrings already exist and stay; `check_docstrings_baseline.txt` additions are safe if the checker counts the new module header). Whole-suite delta: zero.

**Architecture analysis.** The change removes exactly the two upward edges `services -> commands` in the session path; the remaining edges are downward (`services -> agent.session_lifecycle -> TYPE_CHECKING agent.context`, `commands -> commands.mixin_base`). Lazy imports in `cmd_context.py`/`cmd_session.py` that once papered over the cycle are untouched and remain valid (they now cross edges that no longer close a loop through `mixin_base`). `PYTHONPATH=scripts uv run lint-imports` reported anyway as a gate.

**Historical analysis.** Churn and bus factor come from `tools/fill_affected_areas.py`, recorded in the `Affected areas` table. replrev008 (Frozen plan, executed procedures) intentionally left the helpers in `mixin_base` because its contract permitted the import; this Plan is the recorded follow-up its design doc anticipated. `cliplc006` era created `MixinBase` as an annotation-only base; this relocation restores that self-description.

**Validation quality baseline.** The helpers' behavior is already pinned by `TestHelperGuards` (guards, single `str` call) and by the four relocation-neutral patch targets that prove the call flows; no test pins the module path except `tests/agent/test_session_correlation_refresh.py:13`, so the relocation's risk surface is exactly the import sweep. `lint-imports`/`ruff`/`mypy` green at HEAD.

**Operational dependency inspection.** `deploy/deploy.sh` rsyncs `scripts/` and `docs/`; the new module file is rsynced automatically with the scripts tree; no config key, no migration, no restart beyond the standard cycle. No operator-visible behavior change.

**Persisted schema check**: N/A. No stored format or table change.

## Implementation steps
1. **Phase 1: Confirm replrev008 landing, re-read files, re-capture baselines**
   - [ ] Confirm replrev008's three procedures have landed (verified at HEAD 146f02001: commit 64c51e0b8; re-confirm at execution); re-read `mixin_base.py`, `repl_input_loop.py`, and the four test files at the then-current tree; re-capture the `## Tests` baselines before the change. (Dependencies, REQ-007 precondition)
2. **Phase 2: Create `session_lifecycle.py`, delete the helpers from `mixin_base.py`, and sweep all import sites**
   - [ ] Create `scripts/agent/session_lifecycle.py` with both helpers (REQ-001), delete them from `mixin_base.py` (REQ-002), and repoint `scripts/agent/services/session_transition.py:29`, `scripts/agent/services/conversation_service.py:14`, `scripts/agent/repl_input_loop.py:17` (import line), and `tests/agent/test_session_correlation_refresh.py:13` in the same commit (REQ-003, REQ-004). Run `uv run ruff check scripts/agent`, `uv run mypy scripts/agent`, and the four target suites. (REQ-001..REQ-004, REQ-007)
   - [ ] Target files edited by this commit: `scripts/agent/session_lifecycle.py` (new), `scripts/agent/commands/mixin_base.py`, `scripts/agent/services/session_transition.py`, `scripts/agent/services/conversation_service.py`, `scripts/agent/repl_input_loop.py`, `tests/agent/test_session_correlation_refresh.py`.
3. **Phase 3: Regenerate the index and add the `agent_04_01` ownership sentence**
   - [ ] Run `uv run python tools/generate_reference_table.py --manifests` (review the diff, UNK-02) and add the `agent_04_01` ownership sentence. Run `uv run python tools/check_docs_quality.py`. (REQ-005, REQ-006)
   - [ ] Target files edited by this commit: `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`.
4. **Phase 4: Run all gates, greps, and report the census**
   - [ ] Run `PYTHONPATH=scripts uv run lint-imports`, `uv run pytest tests/agent -q`, full `uv run pytest`, the AC-1/AC-2 greps, and the AC-5 diff check (no changes in the two services test files). Confirm `.importlinter`, `agent_12`, and both services-test files are absent from the diff. Report the census. (AC-1..AC-8)

### Release units
**Unit**: relocation with its import sweep | **Phases**: 1, 2 | **Reason**: a moved definition with old-path imports is red in every suite at once; the new module, the deletions, and all four import repoints are one atomic commit (Issue AI Implementation Instruction: "Update every import site and every test patch target in the same commit").
**Unit**: generated index and ownership docs | **Phases**: 3, 4 | **Reason**: regeneration reflects the code commit and the sentence describes it; gates close the Plan.

## Validation plan
| Target | What to Run | Expected Result |
|---|---|---|
| Edge removal | `rg -rn "from agent.commands.mixin_base import" scripts/agent/services/` | No match (AC-1) |
| Single definition | `rg -n "def reset_session_stats|def refresh_session_correlation" scripts/` | Exactly one match each, both in `scripts/agent/session_lifecycle.py` |
| MixinBase clean | `rg -n "^def |^class " scripts/agent/commands/mixin_base.py` | Only `class MixinBase` |
| Patch-target neutrality | `git diff -- tests/agent/services/test_session_transition.py tests/agent/services/test_conversation_service.py` | Empty |
| Target suites before/after | `uv run pytest tests/agent/test_session_correlation_refresh.py tests/agent/services/test_session_transition.py tests/agent/services/test_conversation_service.py tests/agent/commands -q` (run twice) | Identical results, identical counts |
| Import direction | `PYTHONPATH=scripts uv run lint-imports`; `git diff -- .importlinter` | Green; `.importlinter` absent from the diff |
| Static gates | `uv run ruff check scripts/agent`, `uv run mypy scripts/agent`, `uv run python tools/check_module_size.py` | All green (new module small) |
| Generated index | `uv run python tools/generate_reference_table.py --manifests`, then `--check`; `git diff -- docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Helper rows relocated to `session_lifecycle.py`; `agent_13` unchanged |
| Docs | `uv run python tools/check_docs_quality.py` | Green |
| Whole batch | `uv run pytest tests/agent -q` then full `uv run pytest`, `uv run python tools/run_validation_gates.py --full` | Execution-time baselines, all green, zero delta |

## Risks
- **Risk**: replrev008 procedures land in a different order or shape than the declared dependency assumes, leaving a helper import from `agent.commands.mixin_base` after this Plan runs. **Mitigation**: AC-1's repo-wide grep is the gate - any surviving helper import fails the Plan; step 1 re-reads the actual files before editing (UNK-01).
- **Risk**: a future (or overlooked) import path patches `agent.commands.mixin_base.reset_session_stats` in a test outside the census. **Mitigation**: census re-run at execution (step 1) with `rg reset_session_stats|refresh_session_correlation` across `tests/`; AC-2/AC-1 greps catch any survivor.
- **Risk**: manifest regeneration churn unrelated rows (replrev008 edits landing between freeze and execution). **Mitigation**: UNK-02 - the regeneration diff is reviewed row-by-row and unrelated churn is reported in the completion report.
- **Residual**: the direction-contract question (Issue Q1) stays open by decision; no risk to this Plan, but the convention remains unenforced until a separate decision.

## Execution Status
**Status**: Completed

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm replrev008 landing, re-read files, re-capture baselines | Completed | 2026-12-15T22:22:03Z | 2026-12-17 | All anchors held at HEAD fda419eb4; baselines re-captured: combined pair 23->26 (9+17), tests/agent/commands 463->470 (drift from later test commits since 146f02001), test_repl 104, session_transition 19 |
| 2 | Create `session_lifecycle.py`, delete the helpers from `mixin_base.py`, and sweep all import sites | Completed | 2026-12-15T22:22:03Z | 2026-12-17 | Commit 7502e0c71: module + deletion + four import repoints atomic; new-module docstring needs check_docstrings em-dash format (drift recorded); isort placements :31/:17/:26/:17; all 619 suite tests identical before/after |
| 3 | Regenerate the index and add the `agent_04_01` ownership sentence | Completed | 2026-12-15T22:22:03Z | 2026-12-17 | Commit 6cb05fbf9: regeneration moved rows to agent_13 :154-155 not agent_14 (top-level module, AC-6 intent holds; UNK-02 no unrelated churn); one ownership sentence in agent_04_01 Separation of State Scopes |
| 4 | Run all gates, greps, and report the census | Completed | 2026-12-15T22:22:03Z | 2026-12-17 | Full gates Pass at base fda419eb4; tests/agent 5783 zero delta; lint-imports 10 kept / 0 broken; .importlinter absent from diff |

### Blocker Log
| Date | Blocker | Impact | Resolution / Status |
|---|---|---|---|
| - | None recorded | - | - |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| Follow-up: none - Question 2 (destination) was resolved by adversarial verification with the File Split Rule evidence; Question 1 (direction contract) is deliberately deferred per the Issue's Out-of-Scope | 4 | Issue candidate | Not created - deferred | — | — |
| implementations/20261216-071505_01_scripts_agent_session_lifecycle.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261216-071505_02_scripts_agent_commands_mixin_base.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261216-071505_03_scripts_agent_services_session_transition.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261216-071505_04_scripts_agent_services_conversation_service.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261216-071505_05_scripts_agent_repl_input_loop.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261216-071505_06_tests_agent_test_session_correlation_refresh.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261216-071505_07_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261216-071505_08_docs_23_agent_agent_04_01_state-and-persistence-state-model.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-111830_sessrev006_move-session-stat-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-191808
- **Evidence revision**: e18fd344008ca18b8eae989dfe809b1ca66fe823 - the 40-hex HEAD at which the evidence was verified
- **Related target files**: `scripts/agent/session_lifecycle.py`, `scripts/agent/commands/mixin_base.py`, `scripts/agent/services/session_transition.py`, `scripts/agent/services/conversation_service.py`, `scripts/agent/repl_input_loop.py`, `tests/agent/test_session_correlation_refresh.py`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
- **Source verification**: the Issue's `## Adversarial Verification (2026-12-15)` pinned the helper and import-site census, corrected the replrev008 dependency wording (archived issue, Frozen plan, three procedures named - since executed in commit 64c51e0b8), proved the three consuming-module patch targets relocation-neutral, confirmed the cross-layer-only `.importlinter` contracts, pinned `agent_14:51-52` as the generated-index row, and decided Question 2 toward a dedicated `session_lifecycle.py` via the `agent.context` 485-line split trigger

- Finding: the only services-to-commands import edge in the session path exists to reach two session-lifecycle helpers stranded in the CLI mixin base - fixed by relocating them byte-identically into a new state-layer module `agent.session_lifecycle`, repointing the four import sites in one commit, and recording the ownership rule in the state-model docs.
- Evidence: `scripts/agent/commands/mixin_base.py:19-39`, `scripts/agent/services/session_transition.py:29`, `:83`, `:187`, `:195`, `scripts/agent/services/conversation_service.py:14`, `:48`, `scripts/agent/repl_input_loop.py:17` and `:122`, `scripts/agent/context.py` (485 lines), `tests/agent/test_session_correlation_refresh.py:13`, `tests/agent/services/test_session_transition.py:257-261`, `:361`, `tests/agent/services/test_conversation_service.py:214`, `.importlinter`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md:51-52`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:166-168`, `plans/done/20261215-115012_replrev008_dedup-session-correlation-refresh.md`, `implementations/20261215-121053_01..03_*.md`; collected-count baselines recorded in `## Tests`
- Related done work: `plans/done/20261215-115012_replrev008_dedup-session-correlation-refresh.md` (declared execution predecessor).
- Related open issues: the `sessrev007` Plan (created next in this batch) and the later `sessrev012` Plan will declare this Plan as their predecessor (007: change location then semantics; 012: shared `session_transition.py` import block - 006 lands first).

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes bullet 1, Implementation Intent; verification's destination decision | `scripts/agent/session_lifecycle.py` | 2 | AC-2 | `TestHelperGuards` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes bullet 3, Constraint bullet 3, AC 3 | `scripts/agent/commands/mixin_base.py` | 2 | AC-2, AC-3 | MixinBase-clean grep row | Explicit in issue |
| REQ-003 | Issue Required Changes bullet 2 and AC 1; verification's replrev008 procedure census | `scripts/agent/services/session_transition.py`, `scripts/agent/services/conversation_service.py`, `scripts/agent/repl_input_loop.py` | 2 | AC-1 | Edge-removal grep row | Explicit in issue |
| REQ-004 | Issue Constraint bullets 1-2; verification's patch-target neutrality finding | `tests/agent/test_session_correlation_refresh.py` | 2 | AC-5 | Patch-target neutrality row | Confirmed by repository evidence |
| REQ-005 | Issue Documentation Impact (regenerate) | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 3 | AC-6 | Generated-index row | Explicit in issue |
| REQ-006 | Issue Documentation Impact (ownership rule) | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | 3 | AC-7 | Docs validation row | Explicit in issue |
| REQ-007 | Issue Acceptance Criteria 4, Testing Expectations bullet 1, Constraint bullet 4 | all target rows | 2, 4 | AC-4, AC-8 | Before/after suites, lint-imports row | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261216-071505 -->
