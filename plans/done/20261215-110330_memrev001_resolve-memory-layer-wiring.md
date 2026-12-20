## Goal
- Wire the Episodic Memory layer for production (owner decision of 2026-12-15, Option A): construct `MemoryServices` in the agent factory when `use_memory_layer` is true and inject it as an optional `AppServices.memory`; extract and persist episodic events inside the existing `persist_snapshot` shutdown step and at session transitions; and record the per-turn consumer decision.

## Priority
High

## Scope
- **In-Scope**: build the facade in `scripts/agent/factory.py` (embedding client from `MemoryConfig`, store, retriever, injection and ingestion services scoped by the resolved branch); add the optional `AppServices.memory` attribute; add `SessionPersister.persist_session_memories` and call it from the REPL persist step and from the session-transition finalization; add the factory, persister, REPL, and transition tests; add the wiring statement to `agent_11_01`.
- **Out-of-Scope**: building and appending the per-turn memory block (the unreachable budget stage Issue, `memrev008`), the `/stats` counters and mode display (`memrev005`), plumbing the remaining `MemoryConfig` keys into the policy objects and deleting the duplicated literals (`memrev002`), the dedup threshold (`memrev003`), module merges and vocabulary deletions, deleting any memory module, and the production-enablement calibration.
- **Dependencies**: Sequencing-only: land after the embedding byte-order change (`memrev004`), the SQL-constants consolidation (`memrev007`), and the project-parameter removal (`memrev006`), so the construction does not wire an argument that is then deleted and the first production blob and statements are the corrected ones; the dedup threshold decision (`memrev003`) must be recorded before the layer runs in production. The per-turn injection Plan (`memrev008`), the counters Plan (`memrev005`), and the config-plumbing Plan (`memrev002`) build on the construction site this Plan adds and land after it. No blocking dependency.

## Background
Owner decision recorded in the Issue on 2026-12-15: "Episodic Memoryを本番環境で利用します" (wire the layer; dormancy rejected). Today no production code constructs `MemoryServices`, `AppServices` has no `memory` attribute, and the persist step (`scripts/agent/repl.py:115-123`) writes session diagnostics only. The construction and the callers were removed by the legacy-memory cutover commit `34e285b12` (2026-12-05); its parent holds the previous implementation (`_build_memory_services`, `_resolve_branch_for_memory`, `SessionPersister.persist_session_memories`, the `session_transition` finalization, and the per-turn injection step), and the session API it used (`memory_finalized_count`, `record_memory_finalized`, `scripts/agent/session.py:131-142`) still exists unused.

## Problem
The memory subsystem cannot run in production, so its documented behavior and 13 test modules certify nothing at runtime. Verification against the tree and the cutover history settled the Issue's open design questions and found gaps it does not mention. (1) Per-turn consumer: `ConversationStateManager.handle_memory_injection` (`scripts/agent/conversation_state_manager.py:152-159`) is the one hook both the Orchestrator and the workflow engine adapter (`workflow_engine_adapter.py:338`) already call, so it is the consumer of `on_user_prompt`; it currently runs only the Repository Context half. (2) Production entry points: the workflow engine runs inside the same REPL process and shares that hook, so wiring the REPL process covers both; no separate workflow wiring is needed. (3) Scope inputs the Issue omits: retrieval filters rows by exact `repository` and `branch` equality (`retriever.py:_build_filters`), and the legacy builder resolved the branch once at startup through `shared.git_helper.get_repo_info()` with `""` (global scope) on failure or detached HEAD, leaving `repository` empty; the plan restores that. (4) Session transitions: the legacy design also finalized memory when a session was left via `/new`, `/load`, or `/clear new` (`session_transition._finalize_old_session`), and `memory_finalized_count` exists to prevent finalizing the same history again at exit; without that hook a session switched away from never reaches memory. (5) The persist step wraps the body in `asyncio.wait_for(..., timeout=window)` under a write-gate authorization (`resource_shutdown_coordinator.py:405-428`), so a memory call placed after diagnostics is bounded by the same window and its failure is recorded as `FAILED` without stopping later steps. (6) A stale test, `tests/agent/test_repl.py:160-183`, still stubs `ctx.services.memory.on_session_stop` and `memory_finalized_count` from the removed design and must be rewritten for the real call.

## Reason for Change
The owner decided to use Episodic Memory in production; the layer, its docs, and its manifest already assume this wiring.

## Implementation Intent
Restore the proven construction shape from `34e285b12^` in a smaller form, and place extraction where the Issue requires: inside the existing persist step, after the diagnostics write, through a `SessionPersister` method that reuses the legacy guards (no session, stale generation, spent deadline, already finalized, critical capacity) and records `memory_finalized` after success. Construction passes the embedding client's full configuration (`memory_embed_url` through `build_embed_url`, timeout, `memory_local_only`, `memory_embed_enabled`) because the local-only rule is a safety setting, and leaves the policy objects and retriever parameters at their package defaults for the config-plumbing Plan.

## Requirements
- `REQ-001`: `factory.py` builds `MemoryServices` when `ctx.cfg.memory.use_memory_layer` is true (lazy imports) from an `EmbeddingClient` (configured URL, timeout, local-only, enabled flag, shared HTTP client), a `MemoryStore` with the store embedding dimension, a `HybridRetriever`, and the injection and ingestion services scoped by the resolved branch, and returns `None` when the flag is false.
- `REQ-002`: The branch is resolved once at construction with `shared.git_helper.get_repo_info()`, using `""` on failure or a detached HEAD, and `repository` stays empty, exactly as the legacy builder did.
- `REQ-003`: `AppServices` gains an optional `memory: MemoryServices | None = None` attribute outside the required-services invariant loop, documented as intentionally absent when the layer is disabled, and `build_agent_context` passes it.
- `REQ-004`: `SessionPersister.persist_session_memories(snapshot, *, deadline)` converts the snapshot history to `HistoryMessage`, skips with a logged reason for no session, a stale generation, a spent deadline, an unchanged finalized history, or critical capacity, calls `memory.on_session_stop(session_id, history, turn_id)`, contains `RuntimeError`, `sqlite3.Error`, and `OSError` as a warning, and records `record_memory_finalized` only after success.
- `REQ-005`: `AgentREPL._persist_session_state` calls `persist_session_memories` after `persist_session_diagnostics` with the same snapshot and deadline, inside the existing `persist_snapshot` step, and an unexpected exception from it is recorded by the coordinator as `FAILED` without changing the report shape of other steps.
- `REQ-006`: `SessionTransitionService._finalize_old_session` calls `persist_session_memories` before `persist_session_diagnostics` with one snapshot; a failure only warns and the transition completes.
- `REQ-007`: The per-turn consumer of `on_user_prompt` is `ConversationStateManager.handle_memory_injection`, covering the Orchestrator and the workflow engine adapter; this Plan records the decision and leaves the block building to the injection Plan.
- `REQ-008`: With `use_memory_layer = false` the behavior is unchanged: `memory` is `None`, the persister skips, and nothing imports the memory package at startup.
- `REQ-009`: `agent_11_01` states once where the layer is constructed, where extraction runs, and which hook consumes retrieval; the manifest and docstring claims that `MemoryServices` is injected into `AppServices.memory` become true without edit.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/context.py` | Modify | Add the optional `memory` attribute to `AppServices`, outside the invariant loop, with its docstring | REQ-003, REQ-008; AC-1 | `scripts/agent/context.py:336-393` defines `AppServices` with `repository_context` as the precedent for an optional attribute (checked in Step 3) | `tests/agent/test_agent_factory.py` | Verified |
| `scripts/agent/factory.py` | Modify | Add `_build_memory_services` and the branch resolver, and pass `memory=` to `AppServices` | REQ-001, REQ-002, REQ-003, REQ-008; AC-1, AC-2 | `scripts/agent/factory.py:162-195` builds `AppServices` with no memory service; the removed builder is recoverable from `34e285b12^` (checked in Step 3) | `tests/agent/test_agent_factory.py` | Verified |
| `tests/agent/test_agent_factory.py` | Modify | Add tests: the facade is reached through `AppServices.memory` after `build_agent_context`, is `None` when disabled, wires the embedding client configuration, and resolves the branch with the empty fallback | REQ-001, REQ-002, REQ-003, REQ-008; AC-1, AC-2 | `tests/agent/test_agent_factory.py:97-260` builds the context with mocked configuration; no test references `MemoryServices` (checked in Step 2) | itself | Verified |
| `scripts/agent/session_persister.py` | Modify | Add `persist_session_memories` with its history conversion and guards | REQ-004; AC-3 | `scripts/agent/session_persister.py:113-165,140-161` hold the persister, the snapshot, and `_capacity_refuses_write`; the legacy method is recoverable from `34e285b12^` (checked in Step 3) | `tests/agent/test_session_persister.py` | Verified |
| `tests/agent/test_session_persister.py` | Modify | Add tests for the guards, the history conversion, the finalized record, and failure containment of `persist_session_memories` | REQ-004; AC-3 | `tests/agent/test_session_persister.py` covers `persist_session_diagnostics` only (checked in Step 2) | itself | Verified |
| `scripts/agent/repl.py` | Modify | Call `persist_session_memories` after the diagnostics write in `_persist_session_state` | REQ-005; AC-4 | `scripts/agent/repl.py:115-123` is the persist step body; the coordinator bounds it (checked in Step 3) | `tests/agent/test_repl.py` | Verified |
| `tests/agent/test_repl.py` | Modify | Rewrite the stale persist test and add tests: memory runs inside the persist step with the shared snapshot and deadline, and a failure is contained by the coordinator | REQ-005; AC-4 | `tests/agent/test_repl.py:128-183` asserts the diagnostics call and carries the stale `memory_finalized_count` stub (checked in Step 2) | itself | Verified |
| `scripts/agent/services/session_transition.py` | Modify | Finalize memory before diagnostics for the old session | REQ-006; AC-5 | `scripts/agent/services/session_transition.py:147-160` finalizes diagnostics only; the legacy version also finalized memory (checked in Step 3) | `tests/agent/services/test_session_transition.py` | Verified |
| `tests/agent/services/test_session_transition.py` | Modify | Add tests that the old session's memory is finalized from the same snapshot and that a memory failure only warns | REQ-006; AC-5 | `tests/agent/services/test_session_transition.py:135-200` cover the diagnostics finalization and its failure path (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | State the construction site, the extraction points, and the per-turn consumer once | REQ-007, REQ-009; AC-6 | `agent_11_01_memory-overview-and-modes.md:51-60` is the Episodic Memory section (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/services.py` | The facade's constructor and `on_session_stop`/`on_user_prompt` contracts | REQ-001 |
| `scripts/agent/memory/embedding_client.py` | `EmbeddingClientConfig` and the local-only check raised at construction | REQ-001 |
| `scripts/agent/memory/retriever.py` | Hard repository and branch filters the scope resolution must match | REQ-002 |
| `scripts/shared/git_helper.py` | `get_repo_info` used for the branch | REQ-002 |
| `scripts/agent/session.py` | `memory_finalized_count` and `record_memory_finalized` (`:131-142`) | REQ-004 |
| `scripts/agent/resource_shutdown_coordinator.py` | Runs the persist step under `asyncio.wait_for` and a write-gate authorization (`:405-428`) | REQ-005 |
| `scripts/agent/conversation_state_manager.py` | `handle_memory_injection` is the recorded per-turn consumer (`:152-159`) | REQ-007 |
| `scripts/agent/workflow_engine_adapter.py` | Calls `handle_memory_injection` at `:338` | REQ-007 |
| `scripts/agent/startup_banner.py` | Only current reader of `use_memory_layer`; unchanged | REQ-008 |
| `config/agent.toml` | `use_memory_layer = true` and `memory_embed_url` already set; unchanged | REQ-008 |

## Acceptance Criteria
- AC-1: after `build_agent_context` with `use_memory_layer = true`, `ctx.services_required.memory` is a `MemoryServices` constructed by the factory (not by the test), and it is `None` when the flag is false; `AppServices` accepts a container built without it (REQ-001, REQ-003, REQ-008).
- AC-2: the embedding client receives the configured URL, timeout, local-only, and enabled values; the branch resolves to the current branch, to `""` on failure and on a detached HEAD, and `repository` is empty (REQ-001, REQ-002).
- AC-3: `persist_session_memories` skips with a logged reason in each guarded case, calls `on_session_stop` with `HistoryMessage` items otherwise, records the finalized count only after success, and contains `RuntimeError`, `sqlite3.Error`, and `OSError` (REQ-004).
- AC-4: the REPL persist step calls the memory persist after diagnostics inside `persist_snapshot`, with the one snapshot and one deadline; a raised exception is recorded as `FAILED` by the coordinator and later steps still run (REQ-005).
- AC-5: a session transition finalizes the old session's memory before diagnostics from one snapshot, and a memory failure only warns (REQ-006).
- AC-6: `agent_11_01` states the wiring once; `rg -n "injected into AppServices|ctx\.services\.memory" docs registry scripts` shows only true claims; `uv run python tools/check_docstrings.py`, `uv run ruff check .`, `uv run mypy scripts`, and `PYTHONPATH=scripts uv run lint-imports` (10 kept, 0 broken) pass (REQ-007, REQ-009).

## Tests
- Characterization first: run `tests/agent/test_repl.py`, `tests/agent/test_resource_shutdown_coordinator.py`, `tests/agent/test_agent_factory.py`, `tests/agent/test_session_persister.py`, and `tests/agent/services/test_session_transition.py` green before any edit, so a memory failure cannot change the shutdown report shape unnoticed (REQ-005).
- Factory: build with the existing mocked `ctx`, assert the facade type, the `AppServices` route, the `None` case, the embedding configuration, and the branch fallbacks by patching `shared.git_helper.get_repo_info` (REQ-001, REQ-002, REQ-003).
- Persister and REPL: the guards, the finalized record, the shared snapshot and deadline, and failure containment (REQ-004, REQ-005); rewrite the stale `test_repl.py:160-183` test.
- Transition: finalization order and failure warning (REQ-006).
- Out of band, not run in this cycle: the production-host checks in Unknowns (embedding endpoint reachability, dedup calibration).

## Documentation Impact
Required: `agent_11_01` gains the single wiring statement (REQ-007, REQ-009), located through `docs/00_index.md` task-scope mapping; the edit follows `skills/python-documentation/SKILL.md` and the doc gates of `rules/tool-gates.md`; docs stay in English. Verified without edit: `agent_10_01:83` and `agent_10_06:67` (persist step writes memory), `agent_11_03:92`, `agent_01:62`, `agent_02:152`, and the manifest and docstring `injected into AppServices.memory` become true with this Plan; `agent_12:78,207-217` (per-turn `on_user_prompt`) becomes true only when the injection Plan lands, so land that Plan next.

## Assumptions
- Owner decision of 2026-12-15 (Option A) as recorded in the Issue; this Plan records the answers to its open design questions as recommended defaults the owner may overrule.
- `repository` stays empty and only the branch scopes events, as in the legacy builder; a branch switch inside a long session leaves the construction-time branch in force (documented limitation).
- The remaining `MemoryConfig` keys (policies, retriever parameters) stay at package defaults here; the config-plumbing Plan passes them at this same construction site.
- Re-extracting a whole history after a `/load` resume increments recurrence of already stored identical events (the canonical path's exact-hash behavior); the finalized-count guard prevents duplicates within a process only; slicing by the finalized count was considered and rejected because a mid-turn boundary could split a user and assistant pair.
- Overlap with other Frozen Plans on these files: none at planning time.
- Overlap on `docs/23_agent/agent_11_01_memory-overview-and-modes.md` with the dedup threshold Plan was judged compatible in Step 8b: this Plan edits the Episodic Memory section (lines 51-60), that Plan edits the duplicate-link sentence near line 113; land one at a time.
- Overlap with the unreachable budget stage Plan on `scripts/agent/context.py`, `tests/agent/test_repl.py`, and `agent_11_01` was judged compatible in Step 8b: different classes, tests, and passages (see that Plan); this Plan lands first.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the embedding endpoint (`memory_embed_url` in `config/agent.toml`) is reachable from the production host | This host cannot reach the LLM or embedding servers, so it was not exercised | Operational check on the production host before enabling; startup already fails readiness when the endpoint is unreachable | False |
| UNK-02 | Whether `repository` scoping should be introduced (for example the repository directory name) | No product requirement states it; the legacy builder left it empty | Keep empty; raise a separate Issue if multi-repository sharing of one memory store becomes a need | False |
| UNK-03 | Whether extraction should run only on the unfinalized slice of history after a resume | Pair-splitting risk at a mid-turn boundary and the recurrence side effect are both unmeasured | Keep whole-history semantics now; revisit with measured recurrence inflation | False |
| UNK-04 | Dedup threshold calibration before first production run | Recorded in the dedup Issue; the embedding model and normalization are not known | Condition of production enablement owned by the threshold Plan | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/context.py` | Modify | Medium | 9 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/factory.py` | Modify | High | 10 | High (94% single author) | not applicable (rsynced) |
| `tests/agent/test_agent_factory.py` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/session_persister.py` | Modify | Medium | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_session_persister.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/repl.py` | Modify | High | 6 | High (92% single author) | not applicable (rsynced) |
| `tests/agent/test_repl.py` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/session_transition.py` | Modify | Medium | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_session_transition.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: ten targets, a new optional field on `AppServices`, a new persister method, and a startup construction path.

Architecture: `PYTHONPATH=scripts uv run lint-imports` reports 10 kept, 0 broken at HEAD `886ebaef7`. The factory gains imports of `agent.memory.*` (intra-`agent`) and `shared.git_helper` and `shared.llm_client.build_embed_url` (`agent -> shared`, allowed); the persister gains an import of `agent.memory.models.HistoryMessage`. Memory imports stay lazy inside the builder, so a disabled layer imports nothing (REQ-008). No new cross-package edge.

Dependency graph: `rg` shows `AppServices` is constructed in `factory.py` and in tests that use keyword arguments, so an optional keyword with a default breaks none. The persist step is registered once (`repl.py:114`) and run by the coordinator; the transition service is constructed with the persister.

Consumer scan (new `AppServices` field and new persister method): every candidate is a row or a reference row.

Predictable fallout check: module size - `factory.py`, `session_persister.py`, `repl.py` all far under 32768 B (`session_persister.py` grows by about 2 KB); generated blocks - `AppServices` is not a manifest entry with fields (`agent_api.yaml` lists classes only) and the memory manifest summary already says the facade is injected into `AppServices.memory`; skill size, tool inventory, pinned counts: not affected.

Historical analysis (`fill_affected_areas.py`) supplies churn and bus factor; operational dependency inspection: no port, database file, lock, or dependency change in the code; the embedding endpoint is an existing configured URL, noted in Unknowns. Persisted schema check: no DDL change; `episodic_events` already exists in the session schema.

Validation quality baseline (HEAD `886ebaef7`, 2026-12-15): `radon cc -s` `build_agent_context` A (1), `persist_session_diagnostics` C (13), `_persist_session_state` A (2), `_finalize_old_session` A (3), `AppServices` A (5); the new code is small guard functions. diff-cover: new `scripts/` lines are covered by the new factory, persister, REPL, and transition tests; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Construct and inject the facade**
   - [ ] Characterize the factory tests, add the optional `AppServices.memory` attribute, and build the services in the factory with the embedding configuration and the resolved branch; add the factory tests (REQ-001, REQ-002, REQ-003, REQ-008; `scripts/agent/context.py`, `scripts/agent/factory.py`, `tests/agent/test_agent_factory.py`)
2. **Phase 2: Extract at the persist step**
   - [ ] Add `persist_session_memories` with its tests, then call it after the diagnostics write in the REPL persist step and rewrite the stale REPL test (REQ-004, REQ-005; `scripts/agent/session_persister.py`, `tests/agent/test_session_persister.py`, `scripts/agent/repl.py`, `tests/agent/test_repl.py`)
3. **Phase 3: Finalize at session transitions**
   - [ ] Finalize the old session's memory before diagnostics in the transition service and test it (REQ-006; `scripts/agent/services/session_transition.py`, `tests/agent/services/test_session_transition.py`)
4. **Phase 4: Document the wiring**
   - [ ] Add the single wiring statement and the per-turn consumer decision to `agent_11_01` and run the doc gates (REQ-007, REQ-009; `docs/23_agent/agent_11_01_memory-overview-and-modes.md`)
5. **Phase 5: Verification and deployment hand-off**
   - [ ] Run the validation plan; the code changes are rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`); confirm the embedding endpoint on the production host first (UNK-01) (REQ-008; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/factory.py`, `scripts/agent/context.py` | Unit | `uv run pytest tests/agent/test_agent_factory.py tests/agent/test_startup_component_init.py` | Pass; facade reached through `AppServices` |
| `scripts/agent/session_persister.py`, `scripts/agent/repl.py` | Unit | `uv run pytest tests/agent/test_session_persister.py tests/agent/test_repl.py tests/agent/test_resource_shutdown_coordinator.py` | Pass; failure contained by the coordinator |
| `scripts/agent/services/session_transition.py` | Unit | `uv run pytest tests/agent/services/test_session_transition.py` | Pass |
| `scripts/` | Static and contract | `uv run ruff check .`; `uv run mypy scripts`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_docstrings.py`; `uv run python tools/check_module_size.py` | Clean; 10 kept, 0 broken; ALL OK |
| `docs/23_agent/` | Doc gates | `uv run python tools/run_validation_gates.py`; `uv run python tools/generate_reference_table.py --check` | All applicable doc checkers pass; no drift |
| `scripts/agent/` | Suite and coverage | `uv run pytest tests/agent tests/agent/memory`; `rules/toolchain.md` section 7 sequence | Pass; at or above 90% |

## Risks
- **Risk**: a memory failure changes the shutdown report or blocks later steps → **Mitigation**: the call sits after diagnostics inside the coordinator-bounded step; known errors are contained in the persister and an unexpected one is recorded `FAILED`; characterization tests run first.
- **Risk**: extraction at shutdown exhausts the step window and cancels the memory write mid-flight → **Mitigation**: `asyncio.wait_for` cancels cleanly, `save_event` writes inside a transaction, and the finalized count is recorded only after success.
- **Risk**: `memory_local_only` with a non-local URL raises at construction and aborts startup → **Mitigation**: this is the documented fail-fast behavior and is covered by a factory test.
- **Risk**: events are scoped by a stale branch after a checkout inside a long session → **Mitigation**: documented limitation; revisit per UNK-02.
- **Risk**: docs claim per-turn injection before the injection Plan lands → **Mitigation**: land the injection Plan immediately after this one; the interim gap is stated in Documentation Impact.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: construct and inject the facade (rows 1-3) | Completed | — | 20261215-144532 |  |
| 2 | Phase 2: extract at the persist step (rows 4-7) | Completed | — | 20261215-144532 |  |
| 3 | Phase 3: finalize at session transitions (rows 8-9) | Completed | — | 20261215-144532 |  |
| 4 | Phase 4: document the wiring (row 10) | Completed | — | 20261215-144532 |  |
| 5 | Phase 5: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision; check the embedding endpoint first; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-112429_01_scripts_agent_context.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-112429_02_scripts_agent_factory.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-112429_03_tests_agent_test_agent_factory.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-112429_04_scripts_agent_session_persister.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112429_06_scripts_agent_repl.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112429_08_scripts_agent_services_session_transition.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-112429_10_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/done/20261214-192201_memrev001_resolve-memory-layer-wiring.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-110330
- **Evidence revision**: 886ebaef748e455dd5af6d27328b4803999ddf23
- **Related target files**: `scripts/agent/context.py`, `scripts/agent/factory.py`, `tests/agent/test_agent_factory.py`, `scripts/agent/session_persister.py`, `tests/agent/test_session_persister.py`, `scripts/agent/repl.py`, `tests/agent/test_repl.py`, `scripts/agent/services/session_transition.py`, `tests/agent/services/test_session_transition.py`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | Issue Required Changes (Option A); `context.py:336-393` | `scripts/agent/context.py` | 1 | AC-1 | `tests/agent/test_agent_factory.py` | Confirmed by repository evidence |
| REQ-008 | Issue Constraints and the enable-switch requirement | `scripts/agent/context.py` | 1 | AC-1 | `tests/agent/test_agent_factory.py` | Explicit in issue |
| REQ-001 | Issue Implementation Intent (Option A); legacy `_build_memory_services` at `34e285b12^` | `scripts/agent/factory.py` | 1 | AC-1, AC-2 | `tests/agent/test_agent_factory.py` | Confirmed by repository evidence |
| REQ-002 | Step 2 history evidence; `retriever.py` hard filters | `scripts/agent/factory.py` | 1 | AC-1, AC-2 | `tests/agent/test_agent_factory.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes (Option A); `context.py:336-393` | `scripts/agent/factory.py` | 1 | AC-1, AC-2 | `tests/agent/test_agent_factory.py` | Confirmed by repository evidence |
| REQ-008 | Issue Constraints and the enable-switch requirement | `scripts/agent/factory.py` | 1 | AC-1, AC-2 | `tests/agent/test_agent_factory.py` | Explicit in issue |
| REQ-001 | Issue Implementation Intent (Option A); legacy `_build_memory_services` at `34e285b12^` | `tests/agent/test_agent_factory.py` | 1 | AC-1, AC-2 | `tests/agent/test_agent_factory.py` | Confirmed by repository evidence |
| REQ-002 | Step 2 history evidence; `retriever.py` hard filters | `tests/agent/test_agent_factory.py` | 1 | AC-1, AC-2 | `tests/agent/test_agent_factory.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes (Option A); `context.py:336-393` | `tests/agent/test_agent_factory.py` | 1 | AC-1, AC-2 | `tests/agent/test_agent_factory.py` | Confirmed by repository evidence |
| REQ-008 | Issue Constraints and the enable-switch requirement | `tests/agent/test_agent_factory.py` | 1 | AC-1, AC-2 | `tests/agent/test_agent_factory.py` | Explicit in issue |
| REQ-004 | Legacy `persist_session_memories` at `34e285b12^`; `session.py:131-142` | `scripts/agent/session_persister.py` | 2 | AC-3 | `tests/agent/test_session_persister.py` | Confirmed by repository evidence |
| REQ-004 | Legacy `persist_session_memories` at `34e285b12^`; `session.py:131-142` | `tests/agent/test_session_persister.py` | 2 | AC-3 | `tests/agent/test_session_persister.py` | Confirmed by repository evidence |
| REQ-005 | Issue Acceptance Criteria; `repl.py:115-123`, `resource_shutdown_coordinator.py:405-428` | `scripts/agent/repl.py` | 2 | AC-4 | `tests/agent/test_repl.py` | Confirmed by repository evidence |
| REQ-005 | Issue Acceptance Criteria; `repl.py:115-123`, `resource_shutdown_coordinator.py:405-428` | `tests/agent/test_repl.py` | 2 | AC-4 | `tests/agent/test_repl.py` | Confirmed by repository evidence |
| REQ-006 | Legacy `session_transition` at `34e285b12^`; current `_finalize_old_session` | `scripts/agent/services/session_transition.py` | 3 | AC-5 | `tests/agent/services/test_session_transition.py` | Confirmed by repository evidence |
| REQ-006 | Legacy `session_transition` at `34e285b12^`; current `_finalize_old_session` | `tests/agent/services/test_session_transition.py` | 3 | AC-5 | `tests/agent/services/test_session_transition.py` | Confirmed by repository evidence |
| REQ-007 | Issue Unresolved Questions; `handle_memory_injection` callers | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 4 | AC-6 | N/A | Derived from confirmed evidence |
| REQ-009 | Issue Documentation Impact (Option A); `agent_11_01:51-60` | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 4 | AC-6 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-112429 -->
