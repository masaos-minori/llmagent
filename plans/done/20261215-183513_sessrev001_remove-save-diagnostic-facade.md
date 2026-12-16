## Goal
- Delete the dead `AgentSession.save_diagnostic()` method together with the `DiagnosticStore` instance it alone serves: remove the `diagnostics_cfg` keyword, the `build_agent_config().diagnostics` fallback, and the store construction from `AgentSession.__init__`, replace the two test classes that exercised the facade with an absence guard, and correct the one doc line that still lists the method, so `AgentContext.diagnostics` (or a caller-built store from `ctx.cfg.diagnostics`) is the single owner of session-diagnostic writes.

## Priority
Medium

## Scope
- **In-Scope**: deleting `save_diagnostic()` (`scripts/agent/session.py:223-232`); deleting the `diagnostics_cfg` parameter (`:167`), the fallback build (`:184-185`), and the `DiagnosticStore` construction (`:186-188`) from `__init__` plus the `__init__` docstring paragraphs describing them (`:172-176`); dropping the now-unused imports `build_agent_config` (`:18`), `DiagnosticStore` (`:19`), and the `TYPE_CHECKING` `DiagnosticsConfig` (`:25`); deleting `TestSaveDiagnosticIsolation` (`tests/agent/test_agent_session.py:868-900`) and adding one absence-guard test in the style of `test_delete_last_turn_absent_from_facade` (`:863-865`); deleting `TestSaveDiagnosticRoutesToDiagnosticsTable` (`tests/agent/test_regression_diagnostic_persist.py:154-213`) and the file's docstring bullet naming the facade (`:8`); editing `docs/23_agent/agent_12_reference-api.md:182` and the AgentSession section's ownership wording.
- **Out-of-Scope**: `AgentContext.diagnostics` and `DiagnosticStore` behavior, capacity, and fail-closed policy (Issue Out-of-Scope); `SessionPersister`'s diagnostic read/write paths; the `except Exception` best-effort diagnostic writes in `scripts/agent/llm_turn_runner.py` (Issue Out-of-Scope); the `SessionTransitionService.for_context()` `DiagnosticStore` fallback at `scripts/agent/services/session_transition.py:97` (Constraint - unrelated live path, stays); the live `DiagnosticStore` construction sites `scripts/agent/orchestrator.py:91` and `scripts/agent/repl.py:83` (verification's four-site census; only the dead `scripts/agent/session.py:186` site is removed); the module-level `SQLiteHelper` import name at `scripts/agent/session.py:15` (Constraint - test-patch convention).
- **Dependencies**: one ordering dependency on an already Frozen Plan, recorded as the `Depends on` bullet below; no dependency on a non-Frozen plan.
  - **Depends on**: `plans/20261215-181516_sessrev009_recheck-stale-lazy-imports.md` | shared target row | `scripts/agent/session.py`: `sessrev009` moves `SessionTarget` out of the module and deletes the then-unused `dataclass` import at `:11`, editing the same import block (`:10-26`) this Plan edits (deleting `:18`, `:19`, `:25`). Landing after `sessrev009` keeps the two import-block changes in separate, independently revertable commits and avoids re-verifying which import lines survive.

## Background
- `AgentSession.save_diagnostic()` (`scripts/agent/session.py:223-232`) warns and returns when `session_id is None`, else writes `self._diagnostic_store.save(self.session_id, kind="llm_transport_error", content=content)`. Verification confirmed no production caller: the only production construction site is `scripts/agent/context.py:431` (`AgentSession(db_config=self.cfg.db)` - no `diagnostics_cfg` passed), and no `scripts/agent/commands/` or REPL path calls the method (Unresolved Question 1 resolved).
- `__init__` accepts `diagnostics_cfg: DiagnosticsConfig | None = None` (`:167`), falls back to `build_agent_config().diagnostics` (`:184-185`), and constructs `DiagnosticStore(diagnostics_cfg=..., db_config=...)` (`:186-188`); the `__init__` docstring (`:172-176`) documents the REQ-001 "validated config snapshot, no per-operation `agent.toml` read" contract that motivated the fallback - the same contract the live paths already satisfy through injected `ctx.cfg.diagnostics` (diagstore002, closed: commit `edc79f698`, all 12 procedures in `implementations/done/`).
- Production diagnostic writes are context-owned: `LLMTurnRunner` writes through `ctx.diagnostics.save(...)` / `save_partial_completion(...)`, and `SessionPersister` receives its store as a constructor parameter (`for_context()` at `scripts/agent/services/session_transition.py:96-100`, REPL/shutdown from `ctx.cfg.diagnostics`). Verification census of live `DiagnosticStore` sites: `scripts/agent/orchestrator.py:91` (wired to `ctx.diagnostics` at `:94`), `scripts/agent/repl.py:83`, `scripts/agent/session.py:186` (the dead one), `scripts/agent/services/session_transition.py:97` (conditional fallback).
- Test coverage of the facade: `TestSaveDiagnosticIsolation` (`tests/agent/test_agent_session.py:868-900`, two tests replacing `session._diagnostic_store` with a `MagicMock`) and - the Issue's search claim was wrong, verification correction - `TestSaveDiagnosticRoutesToDiagnosticsTable` (`tests/agent/test_regression_diagnostic_persist.py:154-213`, two tests calling `session.save_diagnostic()` against a fake SQLite with `agent.session.SQLiteHelper`, `agent.session_message_repo.SQLiteHelper`, and `agent.diagnostic_store.SQLiteHelper` patched). The file's remaining tests (`:79-151`, `DiagnosticStore.fetch` / `session_id=None` regression coverage) do not touch the facade.
- Absence-guard precedent: `test_delete_last_turn_absent_from_facade` (`tests/agent/test_agent_session.py:863-865`) - a single `assert not hasattr(AgentSession, "delete_last_turn")` guarding the earlier `delete_last_turn` facade removal.
- Docs: the only listing of the method is `docs/23_agent/agent_12_reference-api.md:182` (the AgentSession Primary API line); verification confirmed `agent_13_reference-api-generated.md` and `agent_14_reference-api-subpackages-generated.md` do not list it (the generated manifest records module-level classes/functions by class-level signature, not methods), and `docs/23_agent/agent_09_01_data-layer-session-db.md` documents the `session_diagnostics` table but no constructor contract naming `diagnostics_cfg` (Unresolved Question 2 resolved: no conflict).

## Problem
- Every `AgentSession` - including the production `AgentContext` instance, which never passes `diagnostics_cfg` - runs a startup-time `build_agent_config()` (fail-closed on a malformed `[diagnostics]` table) and builds a `DiagnosticStore` that nothing reads, duplicating the diagstore002 injection contract in a dead second owner and making it impossible to tell from `AgentSession`'s API which store a diagnostic write reaches.

## Reason for Change
- Dead code with a live side effect: the config build fails closed at construction time for a store nobody uses, and any future diagnostics-config change must be made in two owners. The removal is cheap and has an in-repo precedent (`delete_last_turn` plus its absence guard).

## Implementation Intent
- Delete, do not replace: the facade persists messages only; `AgentContext.diagnostics` (or a caller-built store from `ctx.cfg.diagnostics`) remains the only owner of session-diagnostic writes. The isolation property the deleted tests asserted (a diagnostic never enters the `messages` table) is already owned by the `DiagnosticStore` and `LLMTurnRunner` suites (`test_llm_turn_runner.py` 63, `test_llm_partial_completion.py`) plus the remaining `test_regression_diagnostic_persist.py` tests; this Plan preserves it as an absence guard, not as a reimplementation.
- Stop condition from the Issue's AI Implementation Instruction: if a caller passing `diagnostics_cfg` is found at implementation time, stop and report instead of changing the signature.

## Requirements
- `REQ-001`: `AgentSession.save_diagnostic()` is deleted (`scripts/agent/session.py:223-232`); `rg "save_diagnostic" scripts/` reports no match (Issue AC bullet 1).
- `REQ-002`: `AgentSession.__init__` has no `diagnostics_cfg` parameter, performs no `build_agent_config()` call and no `DiagnosticStore` construction, and its docstring no longer describes a diagnostics fallback; `scripts/agent/session.py` no longer imports `build_agent_config` (`:18`), `DiagnosticStore` (`:19`), or `DiagnosticsConfig` (`:25`); the module-level `SQLiteHelper` import (`:15`) and every other import stay (Issue AC bullet 2, Constraints bullet 3).
- `REQ-003`: the `diagnostics_cfg`-caller scan is re-run at implementation time (`rg -n "diagnostics_cfg" scripts/ tests/`): the only expected hits are `session.py` (deleted lines) and, if any, none in `scripts/agent/commands/`; `scripts/agent/context.py:431` already passes `db_config` only. If any construction site passes `diagnostics_cfg`, stop and report (Issue Constraints bullet 1, AI Implementation Instruction).
- `REQ-004`: `tests/agent/test_agent_session.py`: `TestSaveDiagnosticIsolation` (`:868-900`) is deleted and replaced by one absence-guard test `test_save_diagnostic_absent_from_facade` asserting `not hasattr(AgentSession, "save_diagnostic")`, placed beside `test_delete_last_turn_absent_from_facade` (`:863-865`) in its style; every other test in the file is byte-identical.
- `REQ-005`: `tests/agent/test_regression_diagnostic_persist.py`: `TestSaveDiagnosticRoutesToDiagnosticsTable` (`:154-213`) is deleted, the module docstring bullet naming `AgentSession.save_diagnostic()` (`:8`) is removed, and the remaining tests (`:79-151`) are byte-identical (verification's "facts the issue omits" row).
- `REQ-006`: `docs/23_agent/agent_12_reference-api.md`: the AgentSession Primary API line (`:182`) drops `save_diagnostic(content)`, and the AgentSession section states the ownership boundary in one sentence (diagnostic writes are owned by the context's `DiagnosticStore`; the facade persists messages only); no method catalogs are added. `agent_13`/`agent_14` are regenerated only if `tools/generate_reference_table.py --check` reports drift (verification: they do not list the method today).
- `REQ-007`: the completion report records the REQ-003 scan result and the verification census (four `DiagnosticStore` sites at HEAD, one removed; `scripts/agent/orchestrator.py:91`, `scripts/agent/repl.py:83`, `scripts/agent/services/session_transition.py:97` live paths byte-identical in the diff).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/session.py` | Modify: delete `save_diagnostic()`, the `diagnostics_cfg` parameter, the config fallback, the store construction, the docstring paragraphs, and the three unused imports | The dead facade and the store it alone serves are the finding | REQ-001, REQ-002 | `scripts/agent/session.py:18`, `:19`, `:25`, `:163-188`, `:223-232` | `tests/agent/test_agent_session.py` | Pending |
| `tests/agent/test_agent_session.py` | Modify: delete `TestSaveDiagnosticIsolation`, add `test_save_diagnostic_absent_from_facade` | The Issue's replacement instruction plus the `delete_last_turn` absence-guard convention | REQ-004 | `tests/agent/test_agent_session.py:863-865`, `:868-900` | itself | Pending |
| `tests/agent/test_regression_diagnostic_persist.py` | Modify: delete `TestSaveDiagnosticRoutesToDiagnosticsTable` and the docstring bullet naming the facade | Verification found this second facade-calling suite the Issue's search missed | REQ-005 | `tests/agent/test_regression_diagnostic_persist.py:8`, `:154-213` | itself | Pending |
| `docs/23_agent/agent_12_reference-api.md` | Modify: drop the method from the Primary API line and state the store-ownership boundary | The only doc listing of the method | REQ-006 | `docs/23_agent/agent_12_reference-api.md:182` | docs gates | Pending |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/context.py` | `:431` is the only production `AgentSession` construction site and the REQ-003 no-`diagnostics_cfg` proof; read, not edited (it is an Issue Target Area but verification shows no edit is required there) | REQ-003, REQ-007 |
| `scripts/agent/services/session_transition.py` | `:96-100` is the live `DiagnosticStore` fallback that must stay byte-identical (Constraints bullet 2) | Out-of-Scope, REQ-007 |
| `tests/agent/test_agent_session.py` `:863-865` | The absence-guard style to copy | REQ-004 |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | `:27-96` documents the `session_diagnostics` table; verification confirmed no constructor contract names `diagnostics_cfg`; read to confirm no doc conflict (Unresolved Question 2) | REQ-006 |
| `plans/done/20261114-161816_diagstore002_diagnostic-store-fail-closed.md` | The closed plan whose injection contract the removed fallback duplicated; read to confirm no pending procedure references `save_diagnostic` | Background, REQ-002 |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-002): `rg "save_diagnostic" scripts/ tests/` reports no match; `rg -n "diagnostics_cfg|_diagnostic_store|build_agent_config|DiagnosticStore|DiagnosticsConfig" scripts/agent/session.py` reports no match; `rg -n "SQLiteHelper" scripts/agent/session.py` still shows the module-level import.
- AC-2 (REQ-002): `AgentSession.__init__` contains no config build and no store construction (diff review), and `uv run ruff check scripts/agent` plus `uv run mypy scripts/agent` are clean with the three imports removed (no unused-import or undefined-name findings).
- AC-3 (REQ-003): the implementation-time scan output is recorded; zero callers pass `diagnostics_cfg`.
- AC-4 (REQ-004, REQ-005): `uv run pytest tests/agent/test_agent_session.py -q` collects 67 (68 at HEAD: -2 deleted, +1 guard) and `uv run pytest tests/agent/test_regression_diagnostic_persist.py -q` collects 4 (6 - 2); all pass; the guard test asserts `not hasattr(AgentSession, "save_diagnostic")`; baselines re-captured at execution time after `sessrev013`, `sessrev009`, `sessrev010`, `sessrev011` land.
- AC-5 (REQ-006): `agent_12:182` no longer lists the method and the ownership sentence is present; `agent_13`/`agent_14` are absent from the diff unless `tools/generate_reference_table.py --check` reports drift, and the report records the check result.
- AC-6 (REQ-007): `git diff -- scripts/agent/orchestrator.py scripts/agent/repl.py scripts/agent/services/session_transition.py scripts/agent/llm_turn_runner.py scripts/agent/diagnostic_store.py` is empty.
- AC-7 (all): `uv run pytest tests/agent -k "session or diagnostic" -q` passes (Issue Testing Expectations), `uv run pytest tests/agent -q` and full `uv run pytest` pass at execution-time baselines - 2 net removals, `uv run python tools/run_validation_gates.py --full` green.

## Tests
- New (one): `test_save_diagnostic_absent_from_facade` in `tests/agent/test_agent_session.py`, mirroring `test_delete_last_turn_absent_from_facade` (`:863-865`).
- Deleted (four): `TestSaveDiagnosticIsolation`'s two tests (`tests/agent/test_agent_session.py:871`, `:885`) and `TestSaveDiagnosticRoutesToDiagnosticsTable`'s two tests (`tests/agent/test_regression_diagnostic_persist.py:155`, `:184`). Net suite delta: -1 test in `test_agent_session.py`, -2 in `test_regression_diagnostic_persist.py`, -1 for `tests/agent` overall from this Plan.
- Suites that must stay green without edits: `tests/agent/test_llm_turn_runner.py` (63), `tests/agent/test_llm_partial_completion.py`, `tests/agent/test_session_persister.py` (38), `tests/agent/services/test_session_transition.py` (19) - the Issue's Testing Expectations list; plus `tests/agent/test_session_message_repo.py` (79) and the `patch("agent.session.SQLiteHelper")` convention users across the session tests (Constraints bullet 3).
- Baselines recorded at HEAD `e18fd3440`: `test_agent_session.py` 68, `test_regression_diagnostic_persist.py` 6, `tests/agent` 5746 (5747 after `sessrev013`); re-captured at execution time.

## Documentation Impact
Required, one file. `docs/23_agent/agent_12_reference-api.md`: the AgentSession Primary API line (`:182`) drops `save_diagnostic(content)` and the section states the ownership boundary - diagnostic writes are owned by the context's `DiagnosticStore`, the facade persists messages only (Issue Documentation Impact; no method catalogs). Generated indexes: verification confirmed `agent_13_reference-api-generated.md` and `agent_14_reference-api-subpackages-generated.md` do not list the method (the manifest records class-level signatures), so regeneration is expected to be a no-op; the gate step runs `tools/generate_reference_table.py --check` and regenerates with `--manifests` only if it reports drift. No change to `agent_09_01` (verification: no constructor contract there).

## Assumptions
- Owner-confirmed decisions (both Issue Needs-confirmation items were resolved by adversarial verification, so no open owner question remains): Question 1 - no operator-facing caller exists (`scripts/agent/context.py:431` is the only construction site; `scripts/agent/commands/` and REPL never call the method); Question 2 - no documented constructor contract conflicts (nothing in `agent_09_01` names `diagnostics_cfg`). REQ-003 keeps the re-scan as an execution-time stop condition in case the tree moves.
- The isolation property is not re-pinned by a new test: verification's resolution is that the `DiagnosticStore`/`LLMTurnRunner` suites plus the remaining regression file already own it; the absence guard prevents resurrection, which is what the Issue's Implementation Intent states.
- Step 8b overlap judgment (sequencing): `tools/finalize_plan.py --stage post-freeze` reported 3 overlaps, all against declared predecessors or non-conflicting rows: with the Frozen `sessrev009` Plan on `scripts/agent/session.py` (009 edits the import block and `SessionTarget` location; this Plan deletes three imports and the store lines - different lines, same block, declared `Depends on` bullet); with the Frozen `sessrev013` Plan on `tests/agent/test_agent_session.py` and `tests/agent/test_regression_diagnostic_persist.py` (013 repoints fixture/schema imports; this Plan deletes test classes and adds the guard - different rows in the same files, landed after 013 in the batch order); and with `sessrev009` on `tests/agent/test_agent_session.py` (009 repoints the `SessionTarget` import line; this Plan edits the test classes). All are sequencing, not design conflicts.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the tree between freeze and execution adds a `diagnostics_cfg` caller (for example a new construction site from a queued Plan) | Scan is valid at HEAD `e18fd3440` only | REQ-003 re-scan at implementation time with stop-and-report behavior (Issue Constraints bullet 1) | False |
| UNK-02 | Whether the generated manifest/docs drift after the `agent_12` edit (verification says no method-level entries exist, but the check has not been re-run at execution time) | `tools/generate_reference_table.py --check` output at execution time | Gate step runs the check; regenerate only on drift and report the changed rows | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/session.py` | Modify | Medium: public constructor keyword removed on a facade shared with three other Plans | 3 | High (93% single author) | not applicable (rsynced) |
| `tests/agent/test_agent_session.py` | Modify | Low: two tests replaced by one guard | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_regression_diagnostic_persist.py` | Modify | Low: two tests deleted | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_12_reference-api.md` | Modify | Low: one line and one sentence | 3 | High (100% single author) | not applicable (rsynced) |

## Design

This task is classified as **Path A**. It is a single dead-code deletion with a pinned stop condition, four test deletions, one guard test in an established style, and one doc line; the architecture is unchanged (an owner is removed, not moved). Path B was rejected: nothing is relocated, no contract changes shape, and the only sequencing is the shared import block with `sessrev009`, which is a declared dependency.

**Design decision 1 (delete the store, not repurpose it).**
- **Decision**: remove `_diagnostic_store`, `diagnostics_cfg`, and the fallback build entirely.
- **Alternatives considered**: keeping `diagnostics_cfg` for future callers - rejected: `scripts/agent/context.py:431` is the only production construction site and the live paths inject through `ctx.cfg.diagnostics` (diagstore002 closed); keeping the store and having `save_diagnostic` delegate to `ctx.diagnostics` - rejected: that recreates the facade the Issue removes and gives `AgentSession` a dependency on `AgentContext`, which the import-layer contract forbids (session is below context).
- **Compatibility impact**: `AgentSession.__init__` loses a public keyword; zero callers pass it (REQ-003), so no call site changes are needed.

**Design decision 2 (absence guard instead of re-pinning behavior).**
- **Decision**: replace the deleted coverage with `not hasattr` guards, following `test_delete_last_turn_absent_from_facade`.
- **Alternatives considered**: moving the routing tests to a `DiagnosticStore`-level test - rejected: `tests/agent/test_regression_diagnostic_persist.py:79-151` and the `LLMTurnRunner` suites already cover the live store paths; duplicating them for a deleted method adds a test for code that no longer exists.
- **Compatibility impact**: net -1 test in `tests/agent`; the guard fails loudly if the method is ever reintroduced without a plan.

**Design decision 3 (keep the patch-name constraint visible in the diff).**
- **Decision**: the `SQLiteHelper` module-level import at `:15` stays untouched even though it sits next to the three deleted imports.
- **Alternatives considered**: consolidating the import block during the edit - rejected: `patch("agent.session.SQLiteHelper")` is the established convention across the session tests (Constraints bullet 3), and gratuitous import reshuffling collides with `sessrev009`'s edits on the same block.
- **Compatibility impact**: zero; AC-1 checks the name survives.

**Consumer scan.** `save_diagnostic` consumers: `scripts/agent/session.py:223` (definition), `tests/agent/test_agent_session.py:879`, `:893`, `tests/agent/test_regression_diagnostic_persist.py:177`, `:206` (all four deleted here). `diagnostics_cfg` consumers: `session.py` only (`scripts/agent/context.py:431` does not pass it). `_diagnostic_store` consumers: `scripts/agent/session.py:186`, `:230`, plus test mocks at `tests/agent/test_agent_session.py:877`, `:891` - all deleted. Live `DiagnosticStore` sites (`scripts/agent/orchestrator.py:91`, `scripts/agent/repl.py:83`, `scripts/agent/services/session_transition.py:97`) are absent from the diff (AC-6).

**Predictable fallout check.** Deleting the fallback removes a startup-time `build_agent_config()` side effect from `AgentSession.__init__`; no test asserts that build for `AgentSession` (the diagstore002 tests target injection sites, verified closed). `tests/agent/test_session_persister.py` builds its own sinks/stores and never constructs `AgentSession` with diagnostics. The `agent_13`/`agent_14` generated tables record class-level signatures only (verification), so `agent_12` is the only manual doc row. Baselines: `test_agent_session.py` 68, `test_regression_diagnostic_persist.py` 6, `tests/agent` 5746; re-captured at execution.

**Architecture analysis.** Import edges removed from `agent.session`: `agent.session -> agent.config_builders` and `agent.session -> agent.diagnostic_store` (`:18-19`), plus the type-only `agent.session -> agent.config_dataclasses` edge (`:25`). This strictly shrinks the lower-layer surface; `agent.session` already keeps `db.config`, `db.helper`, `shared.types`, and the `agent.services.models` / `agent.session_message_repo` / `agent.turn_persistence` edges. Expected lint-imports effect: fewer module-level edges, no contract broken (`PYTHONPATH=scripts uv run lint-imports` reports "Contracts: 10 kept, 0 broken" at HEAD; reported anyway). No new edge is added anywhere.

**Dependency graphing.** Inside the Plan: code deletion + test replacement in one commit (the suite must be green at every commit), doc edit second. Cross-plan: after `sessrev009` (declared `Depends on` on the shared `session.py` import block); `sessrev002` targets `scripts/agent/session_message_repo.py` and shares no target row with this Plan. `compute_plan_dependency_order.py` re-derives the batch order after all 13 `sessrev` plans freeze. Verified that no file outside the target rows needs an edit (see the predictable fallout check).

**Historical analysis.** Churn and bus factor come from `tools/fill_affected_areas.py`, recorded in the `Affected areas` table. `diagstore002` (`plans/done/20261114-161816_*`, commit `edc79f698`) moved config injection into `DiagnosticStore` consumers but left this construction site; the Issue's Dependencies line about re-verification after diagstore002 is satisfied (verification: all 12 procedures in `implementations/done/`, no pending procedure names `save_diagnostic`). The `delete_last_turn` removal is the precedent for the guard style.

**Validation quality baseline.** Facade behavior is today covered only by tests that mock away the store (`tests/agent/test_agent_session.py:877`, `:891`) or fake the SQLite patch trio (`tests/agent/test_regression_diagnostic_persist.py:171-173`) - coverage that tests the facade, not the ownership question; the live-write paths are covered by `test_llm_turn_runner.py` (63) and the remaining regression file. `ruff` and `mypy` are green at HEAD.

**Operational dependency inspection.** `deploy/deploy.sh` rsyncs `scripts/` and `docs/`; no config key, no migration, no service restart beyond the standard cycle. Removing the fallback removes one fail-closed startup check per `AgentSession` instance; the live config-validation path (`AgentContext` build, `scripts/agent/orchestrator.py:91`) is untouched, so malformed `[diagnostics]` tables still fail closed at context construction.

**Persisted schema check**: N/A. No table or stored format changes. The deleted method wrote `kind="llm_transport_error"` rows through a store nothing read; the live writers (`LLMTurnRunner` via `ctx.diagnostics`) keep writing identical rows. No manifest under `registry/manifests/` names the method (manifests record class-level signatures).

## Implementation steps
1. **Phase 1: Re-capture baselines and run the no-caller scan**
   - [ ] Re-capture the `## Tests` baselines against the then-current tree (after `sessrev013`, `sessrev009`, `sessrev010`, `sessrev011` land) and run the REQ-003 scan (`rg -n "diagnostics_cfg" scripts/ tests/`): zero construction sites pass the keyword, or stop and report (the Issue's stop condition).
2. **Phase 2: Delete the method, store, docstring half, and imports**
   - [ ] In `scripts/agent/session.py`: delete `save_diagnostic()` and the store half of `__init__` (`:184-188`) plus the docstring paragraphs (`:172-176`) and the three imports (`:18`, `:19`, `:25`), keeping `SQLiteHelper` (`:15`) and every other import; land this together with phase 3's test edits in one commit so the suite is green at every commit. (REQ-001, REQ-002)
   - [ ] Target files edited by this commit: `scripts/agent/session.py`.
3. **Phase 3: Replace the facade tests with the absence guard**
   - [ ] In `tests/agent/test_agent_session.py`: delete `TestSaveDiagnosticIsolation` and add `test_save_diagnostic_absent_from_facade` beside the precedent guard; in `tests/agent/test_regression_diagnostic_persist.py`: delete `TestSaveDiagnosticRoutesToDiagnosticsTable` and the docstring bullet at `:8`. Run both modules at baseline -2 +1 and -2. (REQ-004, REQ-005)
   - [ ] Target files edited by this commit: `tests/agent/test_agent_session.py`, `tests/agent/test_regression_diagnostic_persist.py`.
4. **Phase 4: Correct `agent_12` and run the docs gates**
   - [ ] Edit `docs/23_agent/agent_12_reference-api.md:182` (drop the method) and add the one ownership sentence to the AgentSession section. Run `uv run python tools/check_docs_quality.py` and `uv run python tools/generate_reference_table.py --check`; regenerate `agent_13`/`agent_14` only if the check reports drift (`UNK-02`). (REQ-006)
   - [ ] Target files edited by this commit: `docs/23_agent/agent_12_reference-api.md`.
5. **Phase 5: Run the gates and report scan results**
   - [ ] Run the full gate sequence in `## Validation plan`, confirm AC-6's paths are empty in the diff, and report the REQ-003 scan result, the store-census fact, and `UNK-01` / `UNK-02` outcomes. (REQ-007, AC-1 to AC-7)

### Release units
**Unit**: facade deletion with its test replacement | **Phases**: 1, 2, 3 | **Reason**: the method, its store, the four facade tests, and the absence guard are one deletion; splitting them leaves a commit where a suite references a deleted method.

**Unit**: doc correction and gates | **Phases**: 4, 5 | **Reason**: the doc line describes the state the code commit creates; the gate run and scan report are the completion hand-off.

## Validation plan
| Target | What to Run | Expected Result |
|---|---|---|
| Facade gone | `rg "save_diagnostic" scripts/ tests/`; `rg -n "diagnostics_cfg\|_diagnostic_store\|build_agent_config\|DiagnosticStore\|DiagnosticsConfig" scripts/agent/session.py` | No match in either |
| Patch-name constraint | `rg -n "SQLiteHelper" scripts/agent/session.py` | Module-level import present |
| No-caller proof | `rg -n "diagnostics_cfg" scripts/ tests/` at implementation time | No construction site passes the keyword |
| Facade suites | `uv run pytest tests/agent/test_agent_session.py tests/agent/test_regression_diagnostic_persist.py -q` | 67 and 4 collected at HEAD-relative baselines (re-captured at execution), all pass |
| Issue suite | `uv run pytest tests/agent -k "session or diagnostic" -q` | All pass |
| Untouchable paths | `git diff -- scripts/agent/orchestrator.py scripts/agent/repl.py scripts/agent/services/session_transition.py scripts/agent/llm_turn_runner.py scripts/agent/diagnostic_store.py` | Empty |
| Static gates | `uv run ruff check scripts/agent`, `uv run mypy scripts/agent`, `uv run python tools/check_module_size.py`, `PYTHONPATH=scripts uv run lint-imports` | All green; contract count unchanged (report touched contracts, expected: none) |
| Docs | `uv run python tools/check_docs_quality.py`, `uv run python tools/generate_reference_table.py --check` | Gates green; regeneration only on reported drift (`UNK-02`) |
| Whole batch | `uv run pytest tests/agent -q` then full `uv run pytest`, `uv run python tools/run_validation_gates.py --full` | Execution-time baselines minus this Plan's net tests, all green |

## Risks
- **Risk**: a queued Plan or new code adds an `AgentSession(diagnostics_cfg=...)` call between freeze and execution, making the signature removal breaking. **Mitigation**: REQ-003's execution-time scan with stop-and-report behavior (the Issue's explicit instruction); the dependency order places this Plan after `sessrev009` and alongside the remaining `sessrev` plans, whose verified rows never pass the keyword.
- **Risk**: deleting the four tests weakens the "diagnostics never enter `messages`" property. **Mitigation**: the live writers' coverage (`test_llm_turn_runner.py` 63, `test_llm_partial_completion.py`, `tests/agent/test_regression_diagnostic_persist.py:79-151`) is untouched and owns the property end to end; AC-4 pins the remaining counts.
- **Risk**: the `agent_12` edit and generated-index drift interact with other `sessrev` doc rows (`agent_13` regenerated by `sessrev009`). **Mitigation**: `agent_12` is hand-maintained (unguarded), `agent_13`/`agent_14` are tool-regenerated only on drift; each Plan's regeneration runs inside its own gate step, and `check_docs_quality` guards cross-file consistency.
- **Residual**: none - both Issue Needs-confirmation questions were resolved by verification.

## Execution Status
**Status**: Completed

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-capture baselines and run the no-caller scan | Completed | 2026-12-15T21:11:02Z | 2026-12-16 | Baselines re-captured at 9c094999f: test_agent_session 69, regression_persist 6, tests/agent 5773; REQ-003 scan clean (sole site context.py:431, no diagnostics_cfg caller) |
| 2 | Delete the method, store, docstring half, and imports | Completed | 2026-12-15T21:11:02Z | 2026-12-16 | REQ-001, REQ-002; AC-1, AC-2; commit 7656f735a; AC-1 note: only tests/ matches are the guard's three lines |
| 3 | Replace the facade tests with the absence guard | Completed | 2026-12-15T21:11:02Z | 2026-12-16 | REQ-004, REQ-005; AC-4; commit 7656f735a; 69 to 68 and 6 to 4; -k session-or-diagnostic 585 |
| 4 | Correct `agent_12` and run the docs gates | Completed | 2026-12-15T21:11:02Z | 2026-12-16 | REQ-006; AC-5; commit e514b4a06; Ownership bullet added; UNK-02 no reference drift |
| 5 | Run the gates and report scan results | Completed | 2026-12-15T21:11:02Z | 2026-12-16 | Full gates Pass at base 9c094999f8f248a69a0826db3410f9bcf53310fe; AC-6 paths empty; REQ-007 census: four sites at HEAD, dead session.py site removed, live orchestrator.py:91-92 / repl.py:83 / session_transition.py:97-98 untouched; UNK-01: no diagnostics_cfg caller appeared |

### Blocker Log
| Date | Blocker | Impact | Resolution / Status |
|---|---|---|---|
| - | None recorded | - | - |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| Follow-up: none - both Issue Needs-confirmation questions were resolved by adversarial verification (no external caller; no constructor-contract conflict) | 5 | Issue candidate | Not created - resolved | — | — |
| implementations/20261216-060700_01_scripts_agent_session.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261216-060700_02_tests_agent_test_agent_session.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261216-060700_03_tests_agent_test_regression_diagnostic_persist.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261216-060700_04_docs_23_agent_agent_12_reference-api.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-111825_sessrev001_remove-save-diagnostic-facade.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-183513
- **Evidence revision**: e18fd344008ca18b8eae989dfe809b1ca66fe823 - the 40-hex HEAD at which the evidence was verified
- **Related target files**: `scripts/agent/session.py`, `tests/agent/test_agent_session.py`, `tests/agent/test_regression_diagnostic_persist.py`, `docs/23_agent/agent_12_reference-api.md`
- **Source verification**: the Issue's `## Adversarial Verification (2026-12-15)` confirmed the dead facade and the single construction site, corrected the test-search claim (`test_regression_diagnostic_persist.py` also calls the method) and the store-instance census (four sites, not two), resolved both Needs-confirmation questions, and confirmed the diagstore002 dependency is satisfied

- Finding: `AgentSession` builds a `DiagnosticStore` (with a startup-time config fallback) that only a dead facade method uses, duplicating the closed diagstore002 injection contract in a second, invisible owner - fixed by deleting the method and the store half of `__init__`, guarding against resurrection, and correcting the one doc line that still lists the method.
- Evidence: `scripts/agent/session.py:18`, `:19`, `:25`, `:163-188`, `:223-232`, `scripts/agent/context.py:431`, `scripts/agent/orchestrator.py:91`, `:94`, `scripts/agent/repl.py:83`, `scripts/agent/services/session_transition.py:96-100`, `tests/agent/test_agent_session.py:863-865`, `:868-900`, `tests/agent/test_regression_diagnostic_persist.py:8`, `:85-149`, `:154-213`, `plans/done/20261114-161816_diagstore002_diagnostic-store-fail-closed.md`, `docs/23_agent/agent_12_reference-api.md:182`, `docs/23_agent/agent_09_01_data-layer-session-db.md:27-96`; collected-count baselines recorded in `## Tests`
- Related done work: `plans/done/20261114-161816_diagstore002_diagnostic-store-fail-closed.md` (the injection contract the removed fallback duplicated); `plans/20261215-181516_sessrev009_recheck-stale-lazy-imports.md` (declared predecessor for the shared `session.py` import block).
- Related open issues: no other `sessrev` Plan shares this Plan's target rows (`sessrev002` targets `scripts/agent/session_message_repo.py`).

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes bullet 1 | `scripts/agent/session.py` | 2 | AC-1 | Validation "Facade gone" | Explicit in issue |
| REQ-002 | Issue Required Changes bullet 2 | `scripts/agent/session.py` | 2 | AC-1, AC-2 | Static gates row | Explicit in issue |
| REQ-003 | Issue Constraints bullet 1 and AI Implementation Instruction (stop condition) | N/A: execution-time scan | 1, 5 | AC-3 | Validation "No-caller proof" | Explicit in issue |
| REQ-004 | Issue Required Changes bullet 3; precedent at `tests/agent/test_agent_session.py:863-865` | `tests/agent/test_agent_session.py` | 3 | AC-4 | The guard test | Explicit in issue |
| REQ-005 | Verification's omitted-facts row (`TestSaveDiagnosticRoutesToDiagnosticsTable`) | `tests/agent/test_regression_diagnostic_persist.py` | 3 | AC-4 | Facade suites row | Derived from confirmed evidence |
| REQ-006 | Issue Required Changes bullet 4 and Documentation Impact | `docs/23_agent/agent_12_reference-api.md` | 4 | AC-5 | Docs validation row | Explicit in issue |
| REQ-007 | Verification's store census and Constraints bullet 2 | N/A: report plus no-edit gates | 5 | AC-6 | Validation "Untouchable paths" | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261216-060700 -->
