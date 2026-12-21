## Goal
- Replace the ambient `TurnState.persistence_boundary` hand-off with an explicit boundary parameter on the components that write through it, give `TurnPersistence` one public `AgentSession` repository seam, and resolve the idle-vs-running ambiguity recorded as UNK-01 by removing the field.

## Priority
Medium

## Scope
- **In-Scope**: the recorded decision; the public `AgentSession` seam; the consumer migration; the `TurnState` field removal; the `session_transition.py` UNK-01 record update; test fixture updates in the suites that set the field or call the changed signatures.
- **Out-of-Scope**: the command-path compression ownership split (replrev005); compensation semantics; the session repository schema; the `HistoryManager` on `HistorySelectionPolicy._protect_tail_start` case (see Unknowns; recommended as an accepted contract, not moved here).
- **Dependencies**: wfaudit013 (archived, landed) — the posture on production-path asserts the four assert sites must now follow; histlock001 (archived, landed) — history swap stays lock-guarded through `swap_history`; no open dependency.

## Background
`scripts/agent/context.py:265` declares `persistence_boundary: TurnPersistence | None = None`; `scripts/agent/orchestrator.py:193` assigns it at turn start and never clears it. Verified readers at current source: `llm_turn_runner.py:157` (assert), `conversation_state_manager.py:150` and `:330` (asserts), `workflow_engine_adapter.py:423` (`TurnBoundaryMissingError`, defined `:50`), `tool_round_completion.py:132` (assert, not the silent skip the Issue states — confirmed in Step 2; all four current failure surfaces are `# noqa: B101` asserts plus the adapter exception). `scripts/agent/services/session_transition.py:11-13` carries UNK-01 as an open question and notes turn activity is decided by `current_turn_id` instead. `scripts/agent/turn_persistence.py` reaches `session._message_repo` at `:142` `:179` `:197` `:216` `:265` `:266` `:285` `:292`; `scripts/agent/session.py` has public wrappers for `save`, `save_many`, `replace_messages` (`:160` `:170` `:177`) but none for `get_valid_roles`, `save_phase_grouped`, `capture_session_image`, `restore_session_image`, `delete_messages_from`. `session.turn_boundary()` (`session.py:215-233`) never returns `None`: it raises on a degraded session, otherwise constructs the boundary. All write consumers are turn-scoped: `append_user_message` and `handle_history_compression` are called only from the adapter prepare stage (`:345-348`), `complete_round` from the runner, and `run` from `LlmTurnExecutor.handle_llm_turn` (`llm_turn_executor.py:76-96`).

## Problem
A turn-scoped collaborator travels as mutable ambient state: no signature records which components require it, the same missing-boundary failure surfaces as an assert, a domain exception, or would-have-been a skip, the never-cleared field leaves the idle-vs-running distinction undecidable, and the turn path cannot be unit-constructed without the whole context.

## Reason for Change
The repository records this ambiguity as UNK-01 in shipped code; the assert-as-contract posture was already adjudicated by wfaudit013; the four different failure surfaces for one missing dependency make turn-path refactors unsafe.

## Implementation Intent
Recorded decision (proceeding on recommendations; owner may override — see Unknowns): write consumers take `TurnPersistence` as a required non-Optional parameter; the ambient field is removed because no reader remains after the migration (nothing left to report or shut down from); the missing-boundary failure becomes impossible by construction since `session.turn_boundary()` never returns `None` and the parameter is required — the four asserts and `TurnBoundaryMissingError` are retired, with the recorded note that no audit-visible `error_kind` ever derived from it (`test_adapter_guards.py:71` pins that it never reaches `audit_stage_completed`); `TurnPersistence` switches to public `AgentSession` wrappers, with the five missing wrappers added. No consumer is left as a hybrid read; if a consumer cannot take an explicit boundary without an import cycle, stop and report.

## Requirements
- `REQ-001`: The recorded decision stands as stated in Implementation Intent, and no consumer reads `persistence_boundary` to decide whether to persist.
- `REQ-002`: Persistence-writing call sites (`append_user_message`, `handle_history_compression`, `complete_round`, `run`, `handle_llm_turn`, `execute_turn`) take the boundary as a required parameter.
- `REQ-003`: Missing boundary cannot happen by construction; the four assert sites and `TurnBoundaryMissingError` are removed, and the single remaining turn-entry failure surface (`session.turn_boundary()` raising on a degraded session, `session.py:229`) stays as is.
- `REQ-004`: `TurnPersistence` writes through public `AgentSession` methods only; the five missing wrappers are added; no `_message_repo` private reach remains in `turn_persistence.py`.
- `REQ-005`: UNK-01 is resolved in source: the field is removed and `session_transition.py` no longer carries the open question.
- `REQ-006`: Compensation semantics, the lock-guarded history swap (`swap_history`, histlock001), and the audit fields stay unchanged; targeted turn-path tests pass and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` is clean.

## Implementation Target Files
**Freeze status**: Draft

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/context.py` | Modify: remove `persistence_boundary` from `TurnState` | REQ-001; REQ-005; no reader remains after the consumer migration | REQ-001; REQ-005 | `scripts/agent/context.py:265` (checked in Step 2) | `tests/agent/test_agent_repl_tool_exec.py` | Verified |
| `scripts/agent/session.py` | Modify: add the five public repository wrappers (`get_valid_roles`, `save_phase_grouped`, `capture_session_image`, `restore_session_image`, `delete_messages_from`) | REQ-004; these calls are private reaches today while `save`/`save_many`/`replace_messages` already have public wrappers | REQ-004 | `scripts/agent/session.py:160-233` wrapper inventory (checked in Step 2) | `tests/agent/test_turn_persistence.py` | Verified |
| `scripts/agent/turn_persistence.py` | Modify: route all eight reaches through the public wrappers | REQ-004; the private reaches at `:142` `:179` `:197` `:216` `:265` `:266` `:285` `:292` | REQ-004 | `scripts/agent/turn_persistence.py` reaches listed above (checked in Step 2) | `tests/agent/test_turn_persistence.py` | Verified |
| `scripts/agent/conversation_state_manager.py` | Modify: `append_user_message` and `handle_history_compression` take the boundary as a required parameter; remove both asserts | REQ-002; REQ-003; assert sites at `:150-151` `:330-332` | REQ-002; REQ-003 | `scripts/agent/conversation_state_manager.py:126` `:308` `:150` `:330` (checked in Step 2) | `tests/agent/test_conversation_state_manager.py` | Verified |
| `scripts/agent/tool_round_completion.py` | Modify: `complete_round` takes the boundary as a required parameter; remove the assert | REQ-002; REQ-003; assert at `:133` contradicts the Issue's silent-skip claim (confirmed in Step 2) | REQ-002; REQ-003 | `scripts/agent/tool_round_completion.py:89` `:132-133` (checked in Step 2) | `tests/agent/test_tool_round_completion.py` | Verified |
| `scripts/agent/llm_turn_runner.py` | Modify: `run` takes the boundary as a required parameter; remove the assert | REQ-002; REQ-003; assert at `:158` | REQ-002; REQ-003 | `scripts/agent/llm_turn_runner.py:102` `:157-158` (checked in Step 2) | `tests/agent/test_llm_turn_runner.py` | Verified |
| `scripts/agent/llm_turn_executor.py` | Modify: `handle_llm_turn` carries the boundary through to the runner | REQ-002; the executor is the only path from the adapter to `run`, so the parameter must pass through it | REQ-002 | `scripts/agent/llm_turn_executor.py:76-96` (checked in Step 2) | `tests/agent/test_llm_turn_executor.py` | Verified |
| `scripts/agent/workflow_engine_adapter.py` | Modify: `execute_turn` takes the boundary as a required parameter, passes it to the prepare-stage manager calls and the executor, and retires `TurnBoundaryMissingError` | REQ-002; REQ-003; read at `:423`, exception defined `:50`, raised `:425` | REQ-002; REQ-003 | `scripts/agent/workflow_engine_adapter.py:345-348` `:423-425` `:50` (checked in Step 2) | `tests/agent/workflow/test_adapter_guards.py` | Verified |
| `scripts/agent/orchestrator.py` | Modify: pass the boundary to `execute_turn` instead of assigning the ambient field | REQ-001; REQ-002; assignment at `:193` | REQ-001; REQ-002 | `scripts/agent/orchestrator.py:190-197` (checked in Step 2) | `tests/agent/test_orchestrator.py` | Verified |
| `scripts/agent/services/session_transition.py` | Modify: rewrite the UNK-01 paragraph to the resolved state (field removed; idle decided by `current_turn_id` as the paragraph already states) | REQ-005; open question at `:11-13` | REQ-005 | `scripts/agent/services/session_transition.py:11-13` (checked in Step 2) | `tests/agent/services/test_session_transition.py` | Verified |
| `tests/agent/test_agent_repl_tool_exec.py` | Modify: fixture sets the field at `:442` and the prose pin at `:450` must move to the parameter shape | REQ-001; REQ-006 | REQ-006 | `tests/agent/test_agent_repl_tool_exec.py:442` `:450` (consumer scan, Step 3) | itself | Verified |
| `tests/agent/test_conversation_state_manager.py` | Modify: calls to the changed method signatures gain the boundary argument | REQ-006 | REQ-006 | `tests/agent/test_conversation_state_manager.py` calls `append_user_message` / compression methods (consumer scan, Step 3) | itself | Verified |
| `tests/agent/test_history_compression_consistency.py` | Modify: `SimpleNamespace(persistence_boundary=...)` fixtures move to the parameter shape | REQ-001; REQ-006 | REQ-006 | `tests/agent/test_history_compression_consistency.py:256` `:296` `:382` `:464` (consumer scan, Step 3) | itself | Verified |
| `tests/agent/test_llm_turn_executor.py` | Modify: calls to `handle_llm_turn` gain the boundary argument | REQ-006 | REQ-006 | `tests/agent/test_llm_turn_executor.py` call sites (consumer scan, Step 3) | itself | Verified |
| `tests/agent/test_llm_turn_runner.py` | Modify: fixture assignment and the assertion through the field (`:73` `:82` `:552` `:897`) move to the parameter shape | REQ-001; REQ-006 | REQ-006 | `tests/agent/test_llm_turn_runner.py` candidates (consumer scan, Step 3) | itself | Verified |
| `tests/agent/test_orchestrator.py` | Modify: fixture assignment (`:166`), the pin `:3814` asserting the field is the sentinel, and field-through-write assertions (`:1440` `:2265` `:2280` `:2298` `:2324`) move to the parameter shape; add the missing-boundary construction case | REQ-001; REQ-003; REQ-006 | REQ-003; REQ-006 | `tests/agent/test_orchestrator.py` candidates (consumer scan, Step 3) | itself | Verified |
| `tests/agent/test_resource_shutdown_coordinator.py` | Modify: fixture assignment at `:107` | REQ-006 | REQ-006 | `tests/agent/test_resource_shutdown_coordinator.py:107` (consumer scan, Step 3) | itself | Verified |
| `tests/agent/test_tool_loop_guard_wiring.py` | Modify: fixture sets the field | REQ-006 | REQ-006 | `tests/agent/test_tool_loop_guard_wiring.py` candidate (consumer scan, Step 3) | itself | Verified |
| `tests/agent/test_tool_round_completion.py` | Modify: fixture and calls to `complete_round` gain the boundary argument | REQ-006 | REQ-006 | `tests/agent/test_tool_round_completion.py` candidate (consumer scan, Step 3) | itself | Verified |
| `tests/agent/test_tool_runner.py` | Modify: fixture sets the field | REQ-006 | REQ-006 | `tests/agent/test_tool_runner.py` candidate (consumer scan, Step 3) | itself | Verified |
| `tests/agent/workflow/test_adapter_guards.py` | Modify: the `TurnBoundaryMissingError` pin at `:133` is replaced by the construction case (boundary required by signature; degraded-session raise is the only turn-entry failure) | REQ-003; REQ-006 | REQ-003; REQ-006 | `tests/agent/workflow/test_adapter_guards.py:23` `:71` `:133` (checked in Step 2) | itself | Verified |
| `tests/agent/workflow/test_no_workflow_bypass.py` | Modify: the ADR-001 INV-02 call-path scan lists the changed method names; re-run and update the scan entries for the new signatures | REQ-006 | REQ-006 | `tests/agent/workflow/test_no_workflow_bypass.py` (ADR-001 INV-02 gate, `docs/10_adr/adr_01_index.md:192` citation; consumer scan, Step 3) | itself | Verified |
| `tests/integration/test_orchestrator_integration.py` | Modify: fixture assignment and field-through assertions (`:75` `:252` `:468` `:484`) move to the parameter shape | REQ-006 | REQ-006 | `tests/integration/test_orchestrator_integration.py` candidates (consumer scan, Step 3) | itself | Verified |
| `tests/integration/test_rag_turn_integration.py` | Modify: fixture assignment (`:149` `:196` `:201`) moves to the parameter shape | REQ-006 | REQ-006 | `tests/integration/test_rag_turn_integration.py` candidates (consumer scan, Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/history_selection_policy.py` | The `_protect_tail_start` case named in the Issue's Unknowns; recorded as an accepted contract under the recommended decision, not moved | REQ-004 (see Unknowns UNK-01) |
| `issues/done/20261107-203226_wfaudit013_adapter-production-asserts.md` | The adjudicated production-assert posture the removed assert sites must follow | REQ-003 |
| `plans/done/20261101-143236_histlock001_history-compression-bypasses-conversation-lock.md` | The locked history-swap path (`swap_history`) this refactor must not bypass | REQ-006 |
| `docs/10_adr/adr_01_index.md` | INV-02 test citation gate for `test_no_workflow_bypass.py`; consumer-scan candidates at `:192` `:250-251`: citation lines only, no field contract — not affected | REQ-006 |
| `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | Consumer-scan candidates at `:183` `:222`: citation lines only, no field contract — not affected | REQ-006 |

## Acceptance Criteria
- AC-1 (REQ-001): No consumer reads `persistence_boundary` to decide whether to persist; persistence call sites take the boundary as a parameter.
- AC-2 (REQ-003): Missing boundary cannot happen by construction; the four assert sites and `TurnBoundaryMissingError` are gone, and the single turn-entry failure surface (`session.turn_boundary()` degraded raise) is asserted in a test.
- AC-3 (REQ-004): `turn_persistence.py` contains no `_message_repo` private reach; all writes go through public `AgentSession` methods.
- AC-4 (REQ-005): `session_transition.py` no longer carries the open question.
- AC-5 (REQ-006): Targeted turn-path tests pass; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` is clean.

## Tests
- REQ-006: targeted pytest per module change-step on the suites listed in Implementation Target Files; the new construction case in `tests/agent/test_orchestrator.py` replaces the `test_adapter_guards.py:133` pin. No full-suite run in this issue.
- REQ-006: diff-scoped coverage applies to `scripts/` lines: no changed `scripts/` lines exist at HEAD, so the implementation diff must reach `--fail-under=90` per `rules/toolchain.md` section 7.
- Pins checked in Step 3: `test_no_workflow_bypass.py` call-path scan (must be re-run after signature changes), `test_orchestrator.py:3814` field-sentinel pin (moves to the parameter shape), `test_adapter_guards.py:71` never-reaches-audit pin (replaced, recorded).

## Documentation Impact
N/A: no documentation change is required. No documentation page currently describes how components obtain the persistence boundary (grep over `docs/` for `persistence_boundary` returned nothing), so nothing becomes inaccurate. The recorded decision lives in this Plan; if the contract statement is later added to turn-flow documentation, `skills/DESIGN.md` Docs content policy applies (state the contract, not per-method plumbing).

## Assumptions
- No import cycle arises from the parameter migration (all consumers already hold the boundary instance or reach it through `ctx`; the added typing imports stay within the `skills/DESIGN.md` import layer contract); the Issue's stop-and-report condition applies if this assumption fails during implementation.
- `test_no_workflow_bypass.py` remains green after the migration because the call-path structure is unchanged; only the scan entries may need re-expression.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the private `AgentSession` reaches (`TurnPersistence` on `_message_repo`, `HistoryManager` on `HistorySelectionPolicy._protect_tail_start` at `history.py:516`) are accepted contracts or drift (`不明`, owner decision) | No recorded decision | Owner decision. Recommended: turn-persistence reaches are drift, fixed by the public wrappers in row 2; the `HistoryManager` case is an accepted module-private contract within the history pair and stays out of this Plan's rows | False |
| UNK-02 | Whether the owner wants the ambient `TurnState` field kept for reporting or removed entirely | No recorded decision; after the migration no reader remains | Owner decision. Recommended: remove the field (there is nothing left to report from); this is the decision recorded in Implementation Intent and encoded in row 1 | False |
| UNK-03 | Whether retiring `TurnBoundaryMissingError` conflicts with the taxonomy-preservation constraint | None remains — recorded here: no audit-visible `error_kind` ever derived from it (`test_adapter_guards.py:71` pins it never reaches `audit_stage_completed`), so the consolidation is within the constraint | Recorded decision (Construction, AC-2); owner may instead keep one named raise site, which would change rows 8 and 21 only | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/context.py` | Modify | High: removing a TurnState field touches 14 test fixtures (46 consumer-scan candidates) | 16 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/session.py` | Modify | Medium: new public wrappers; existing callers keep the same contract | 7 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/turn_persistence.py` | Modify | Low: private reach routing change only, no signature change | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/conversation_state_manager.py` | Modify | Medium: signature change, 3 call sites in the adapter prepare stage | 6 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/tool_round_completion.py` | Modify | Low: signature change, called only from the runner | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/llm_turn_runner.py` | Modify | Medium: signature change, one caller (executor) | 3 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/llm_turn_executor.py` | Modify | Medium: signature change, called from the adapter turn stage | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/workflow_engine_adapter.py` | Modify | High: public turn entry signature change plus retired exception type, ADR-001 INV-02 gate | 6 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/orchestrator.py` | Modify | Medium: 10 importers, assignment replaced by an argument | 5 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/services/session_transition.py` | Modify | Low: prose record update | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_agent_repl_tool_exec.py` | Modify | Low: fixture move | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_conversation_state_manager.py` | Modify | Low: call-site updates | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_history_compression_consistency.py` | Modify | Low: fixture move | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_llm_turn_executor.py` | Modify | Low: call-site updates | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_llm_turn_runner.py` | Modify | Low: fixture and assertion moves | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_orchestrator.py` | Modify | Medium: field-sentinel pin and field-through assertions move; new construction case | 15 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_resource_shutdown_coordinator.py` | Modify | Low: fixture move | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_loop_guard_wiring.py` | Modify | Low: fixture move | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_round_completion.py` | Modify | Low: fixture and call-site updates | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_runner.py` | Modify | Low: fixture move | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_adapter_guards.py` | Modify | Medium: retired-exception pin replaced by the construction case | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_no_workflow_bypass.py` | Modify | Medium: ADR-001 INV-02 blocking CI gate, call-path scan re-run | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_orchestrator_integration.py` | Modify | Medium: integration pins move | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_rag_turn_integration.py` | Modify | Low: fixture move | 4 | High (100% single author) | not applicable (rsynced) |

## Design
- Architecture (Step 3 Path B): the boundary becomes a required parameter on six call chains (orchestrator → adapter → prepare stage / executor → runner; round completion). Import graph: no new runtime edge; the migrated consumers take `TurnPersistence` as a typing-only import (TYPE_CHECKING), so the only runtime edge among the turn files stays the existing `agent.turn_persistence` → `agent.session` one, and the `context.py` field removal deletes its typing edge to `agent.turn_persistence`. All the affected modules are in the `agent` layer (`rules/env.md` Architecture), so `lint-imports` cannot see an intra-layer cycle; the stop-and-report rule covers the runtime-import case.
- Consumer scan (`persistence_boundary` via `tools/scan_change_consumers.py`): 8 `scripts/` candidates — all become target rows; 46 test candidates across 12 files plus 2 signature-call suites (`test_conversation_state_manager.py`, `test_llm_turn_executor.py`) — all become target rows; 6 ADR citation candidates — `not affected: citation lines only, no field contract`; `test_no_workflow_bypass.py` becomes a row because its ADR-001 INV-02 scan lists the changed method names.
- Predictable fallout: module sizes far below the 32768 B gate (largest target `context.py` 22503 B, headroom 10265 B; `llm_turn_runner.py` 23001 B); the five new wrappers add roughly 1 kB to `session.py`. Pinned counts covered in Tests.
- Historical analysis (30-day churn, from `tools/fill_affected_areas.py`): `context.py` 16, `test_tool_runner.py` 12, `test_orchestrator.py` 15, `session.py` / `session_transition.py` / `test_conversation_state_manager.py` / `test_llm_turn_runner.py` 7, adapter 6, csm 6, `test_history_compression_consistency.py` 6, orchestrator 5, runner 3, turn_persistence 2, `test_adapter_guards.py` 2, `llm_turn_executor.py` 2, `test_no_workflow_bypass.py` 3, integration suites 4 each, `tool_round_completion.py` 0.
- Operational dependency inspection: no MCP server, DB, port, or package change; not applicable. Persisted-schema check: not applicable (`AgentSession` wrappers add no schema change).

## Implementation steps
1. **Phase 1: Public repository seam**
   - [ ] Add the five public wrappers to `AgentSession` (REQ-004; `scripts/agent/session.py`).
   - [ ] Route `TurnPersistence` writes through the public wrappers; remove private reaches (REQ-004; `scripts/agent/turn_persistence.py`).
2. **Phase 2: Consumer migration**
   - [ ] `append_user_message` and `handle_history_compression` take the boundary as a required parameter; remove both asserts (REQ-002; REQ-003; `scripts/agent/conversation_state_manager.py`).
   - [ ] `complete_round` takes the boundary as a required parameter; remove the assert (REQ-002; REQ-003; `scripts/agent/tool_round_completion.py`).
   - [ ] `run` takes the boundary as a required parameter; remove the assert (REQ-002; REQ-003; `scripts/agent/llm_turn_runner.py`).
   - [ ] `handle_llm_turn` carries the boundary through to the runner (REQ-002; `scripts/agent/llm_turn_executor.py`).
   - [ ] `execute_turn` takes the boundary as a required parameter, passes it to the prepare-stage calls and the executor, and retires `TurnBoundaryMissingError` (REQ-002; REQ-003; `scripts/agent/workflow_engine_adapter.py`).
   - [ ] Pass the boundary to `execute_turn` instead of assigning the ambient field (REQ-001; REQ-002; `scripts/agent/orchestrator.py`).
   - Targeted pytest on the corresponding suite after each change-step per the Issue's AI Implementation Instruction.
3. **Phase 3: Field removal and record**
   - [ ] Remove `persistence_boundary` from `TurnState` (REQ-001; REQ-005; `scripts/agent/context.py`).
   - [ ] Rewrite the UNK-01 paragraph to the resolved state (REQ-005; `scripts/agent/services/session_transition.py`).
4. **Phase 4: Tests**
   - [ ] Move fixture assignments and field-through assertions to the parameter shape in the 12 consumer-scan suites plus the 2 signature-call suites; add the missing-boundary construction case replacing the `test_adapter_guards.py:133` pin (REQ-003; REQ-006).
5. **Phase 5: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run targeted pytest on the turn-path suites and the fast validation gates for the changed files, including the mypy form named by AC-5 (REQ-006).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Turn path (rows 1-10) | Unit per module, then targeted integration | `uv run pytest tests/agent/test_llm_turn_runner.py tests/agent/test_llm_turn_executor.py tests/agent/test_conversation_state_manager.py tests/agent/test_turn_persistence.py tests/agent/test_tool_round_completion.py tests/agent/workflow/` | All green with the boundary as a parameter |
| `tests/integration/` turn suites | Integration | `uv run pytest tests/integration/test_orchestrator_integration.py tests/integration/test_rag_turn_integration.py` | Field-through assertions pass in the parameter shape |
| All changed files | Static checks | `uv run python tools/run_validation_gates.py` | ruff clean; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` clean; diff-cover reaches `--fail-under=90` on changed `scripts/` lines |

## Risks
- **Risk**: the 14 test suites encode the ambient shape; the migration could silently break fixtures that rely on `MagicMock` auto-attributes → **Mitigation**: the test rows are executed per change-step (Phase 2), and the pins listed in Tests are moved explicitly rather than relying on mock auto-attributes.
- **Risk**: a consumer cannot take an explicit boundary without an import cycle → **Mitigation**: the Issue's stop-and-report rule; no new runtime import edge is planned, only typing imports, and Assumptions records this.
- **Risk**: removing `TurnBoundaryMissingError` could change an audit-visible `error_kind` → **Mitigation**: recorded in UNK-03 that the type never reached `audit_stage_completed`; the retired-taxonomy note lives in this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add public wrappers and route TurnPersistence through them | Pending | — | — | |
| 2 | Migrate consumers to the explicit boundary parameter | Pending | — | — | |
| 3 | Remove the ambient field and rewrite the UNK-01 paragraph | Pending | — | — | |
| 4 | Move test fixtures and add the construction case | Pending | — | — | |
| 5 | Deploy hand-off and targeted verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-010541_replrev004_explicit-turn-persistence-boundary.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-101129
- **Evidence revision**: 9f687a55ed489b2de5dddf1718ef1e8cead41e42
- **Related target files**: `scripts/agent/context.py`, `scripts/agent/session.py`, `scripts/agent/turn_persistence.py`, `scripts/agent/conversation_state_manager.py`, `scripts/agent/tool_round_completion.py`, `scripts/agent/llm_turn_runner.py`, `scripts/agent/llm_turn_executor.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/orchestrator.py`, `scripts/agent/services/session_transition.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent decision; field and assignment verified at `scripts/agent/context.py:265`, `scripts/agent/orchestrator.py:193` | `scripts/agent/context.py`, `scripts/agent/orchestrator.py` | Phase 3, Phase 2 | AC-1 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-002 | Required Changes; call chains verified at adapter `:345-348` `:423`, runner `:157`, executor `:76-96`, csm `:150` `:330`, round completion `:132` | `scripts/agent/conversation_state_manager.py`, `scripts/agent/tool_round_completion.py`, `scripts/agent/llm_turn_runner.py`, `scripts/agent/llm_turn_executor.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/orchestrator.py` | Phase 2 | AC-1 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria; asserts verified at runner `:158`, csm `:150-151` `:330-332`, round completion `:133`; single surface at `scripts/agent/session.py:229` | `scripts/agent/workflow_engine_adapter.py`, `tests/agent/workflow/test_adapter_guards.py` | Phase 2, Phase 4 | AC-2 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-004 | Required Changes; wrapper inventory verified at `scripts/agent/session.py:160-233`, reaches at `scripts/agent/turn_persistence.py` eight sites | `scripts/agent/session.py`, `scripts/agent/turn_persistence.py` | Phase 1 | AC-3 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-005 | Acceptance Criteria; open question verified at `scripts/agent/services/session_transition.py:11-13` | `scripts/agent/services/session_transition.py` | Phase 3 | AC-4 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-006 | Constraints + Testing Expectations | 14 test suites (rows 11-24) | Phase 4 | AC-5 | Validation plan row 3 | Explicit in issue |
