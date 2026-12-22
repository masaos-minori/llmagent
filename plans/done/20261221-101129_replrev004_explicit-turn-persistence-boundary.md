## Goal
- Replace the ambient `TurnState.persistence_boundary` hand-off with an explicit boundary parameter on the components that write through it, give `TurnPersistence` one public `AgentSession` repository seam, and resolve the idle-vs-running ambiguity recorded as UNK-01 by removing the field.

## Priority
Medium

## Scope
- **In-Scope**: the recorded decision; the public `AgentSession` seam; the consumer migration; the `TurnState` field removal; the `session_transition.py` UNK-01 record update; test fixture updates in the suites that set the field or call the changed signatures.
- **Out-of-Scope**: the command-path compression ownership split (replrev005); compensation semantics; the session repository schema; the `HistoryManager` on `HistorySelectionPolicy._protect_tail_start` case (see Unknowns; recommended as an accepted contract, not moved here).
- **Dependencies**: wfaudit013 (archived, landed) — the posture on production-path asserts the four assert sites must now follow; histlock001 (archived, landed) — history swap stays lock-guarded through `swap_history`; no open Plan or Issue blocks it; the open Plan for the command-path compression ownership split (replrev005) touches the same history-compression files and is sequenced in Assumptions.

## Background
`scripts/agent/context.py:265` declares `persistence_boundary: TurnPersistence | None = None`; `scripts/agent/orchestrator.py:193` assigns it at turn start and never clears it. Verified readers at current source: `llm_turn_runner.py:157` (assert), `conversation_state_manager.py:150` and `:330` (asserts), `workflow_engine_adapter.py:423` (`TurnBoundaryMissingError`, defined `:50`), `tool_round_completion.py:132` (assert, not the silent skip the Issue states — confirmed in Step 2; all four current failure surfaces are `# noqa: B101` asserts plus the adapter exception). `scripts/agent/services/session_transition.py:11-13` carries UNK-01 as an open question and notes turn activity is decided by `current_turn_id` instead. `scripts/agent/turn_persistence.py` reaches `session._message_repo` at `:142` `:179` `:197` `:216` `:265` `:266` `:285` `:292`; `scripts/agent/session.py` has public wrappers for `save`, `save_many`, `replace_messages` (`:160` `:170` `:177`) but none for `get_valid_roles`, `save_phase_grouped`, `capture_session_image`, `restore_session_image`, `delete_messages_from`. `session.turn_boundary()` (`session.py:215-233`) never returns `None`: it raises on a degraded session, otherwise constructs the boundary. All write consumers are turn-scoped: `append_user_message` and `handle_history_compression` are called only from the adapter prepare stage (`:345-348`), `complete_round` from the runner, and `run` from `LlmTurnExecutor.handle_llm_turn` (`llm_turn_executor.py:76-96`).

## Problem
A turn-scoped collaborator travels as mutable ambient state: no signature records which components require it, the same missing-boundary failure surfaces as an assert, a domain exception, or would-have-been a skip, the never-cleared field leaves the idle-vs-running distinction undecidable, and the turn path cannot be unit-constructed without the whole context.

## Reason for Change
The repository records this ambiguity as UNK-01 in shipped code; the assert-as-contract posture was already adjudicated by wfaudit013; the four different failure surfaces for one missing dependency make turn-path refactors unsafe.

## Implementation Intent
Recorded decision (proceeding on recommendations; owner may override — see Unknowns): write consumers take `TurnPersistence` as a required non-Optional parameter; the ambient field is removed because no reader remains after the migration (nothing left to report or shut down from); the missing-boundary failure becomes impossible by construction since `session.turn_boundary()` never returns `None` and the parameter is required — the four asserts and `TurnBoundaryMissingError` are retired, with the recorded note that no audit-visible `error_kind` ever derived from it (`test_adapter_guards.py:71` pins that it never reaches `audit_stage_completed`); `TurnPersistence` switches to public `AgentSession` methods that keep the repository contracts the boundary relies on: five new wrappers, a session-id-explicit counterpart of `replace_messages`, and the written-count return of `save` and `save_many` (Step 3a: the existing wrappers return `None` and cannot serve the boundary as they are). No consumer is left as a hybrid read; if a consumer cannot take an explicit boundary without an import cycle, stop and report.

## Requirements
- `REQ-001`: The recorded decision stands as stated in Implementation Intent, and no consumer reads `persistence_boundary` to decide whether to persist.
- `REQ-002`: Persistence-writing call sites (`append_user_message`, `handle_history_compression`, `complete_round`, `execute_all_tool_calls`, `run`, `handle_llm_turn`, `execute_turn`, and the adapter's private turn helpers `_run_turn_entry`, `_prepare_turn_input`, `_run_execute_attempt`) take the boundary as a required parameter.
- `REQ-003`: Missing boundary cannot happen by construction; the four assert sites and `TurnBoundaryMissingError` are removed, and the single remaining turn-entry failure surface (`session.turn_boundary()` raising on a degraded session, `session.py:236`) stays as is.
- `REQ-004`: `TurnPersistence` writes through public `AgentSession` methods only; the public seam keeps the repository contracts the boundary relies on (written-count returns, the explicit session id of the boundary); no `_message_repo` private reach remains in `turn_persistence.py`, and a test pins that.
- `REQ-005`: UNK-01 is resolved in source: the field is removed and `session_transition.py` no longer carries the open question; the test that pins the removed field is removed.
- `REQ-006`: Compensation semantics, the lock-guarded history swap (`swap_history`, histlock001), and the audit fields stay unchanged; targeted turn-path tests pass and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` is clean.
- `REQ-007`: The generated API reference matches the changed public surface: `registry/manifests/agent_api.yaml` and `docs/23_agent/agent_13_reference-api-generated.md` no longer list `TurnBoundaryMissingError` and carry the new `complete_round` and `execute_all_tool_calls` signatures.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/session.py` | Modify: add the public seam the boundary needs: `save` and `save_many` return the written count, new `save_phase_grouped`, `get_valid_roles`, `capture_session_image`, `restore_session_image`, `delete_messages_from`, and a session-id-explicit `replace_session_messages` | REQ-004; the existing `save` and `save_many` wrappers return `None` while `TurnPersistence._commit_write` needs the repository's written count, and `replace_messages` uses the current session id and skips silently, which is not the boundary's contract | REQ-004 | `scripts/agent/session.py:169-198` (`save`, `save_many` return `None`; `replace_messages` guards `session_id`), `scripts/agent/session_message_repo.py:168-171` `:279` `:303` `:330` `:436-439` `:473` repository contracts (checked in Step 3a) | `tests/agent/test_turn_persistence.py` | Verified |
| `scripts/agent/turn_persistence.py` | Modify: route all eight reaches through the public wrappers | REQ-004; the private reaches at `:142` `:179` `:197` `:216` `:265` `:266` `:285` `:292` | REQ-004 | `scripts/agent/turn_persistence.py` `grep _message_repo` lists exactly those eight lines (checked in Step 3a) | `tests/agent/test_turn_persistence.py` | Verified |
| `tests/agent/test_turn_persistence.py` | Modify: add a source-scan test that `turn_persistence.py` has no `_message_repo` reach and pins the written-count returns of the `save`, `save_many`, and `save_phase_grouped` wrappers | REQ-004; AC-3 has no regression pin; the existing tests patch `session._message_repo` methods on a real `AgentSession` and keep working through delegation | REQ-004 | `tests/agent/test_turn_persistence.py:97` (real `AgentSession` with `_message_repo`), `:678` `:703` (`patch.object` on repository methods) (checked in Step 3a) | itself | Verified |
| `scripts/agent/conversation_state_manager.py` | Modify: `append_user_message` and `handle_history_compression` take the boundary as a required keyword-only parameter; remove both asserts | REQ-002; REQ-003; assert sites at `:150-151` `:330-332` | REQ-002; REQ-003 | `scripts/agent/conversation_state_manager.py:126` `:150-151` `:308` `:330-332` (checked in Step 3a) | `tests/agent/test_history_compression_consistency.py`, `tests/agent/test_resource_shutdown_coordinator.py` | Verified |
| `scripts/agent/tool_round_completion.py` | Modify: `complete_round` takes the boundary as a required keyword-only parameter; remove the assert | REQ-002; REQ-003; the assert at `:133` contradicts the Issue's silent-skip claim | REQ-002; REQ-003 | `scripts/agent/tool_round_completion.py:89` `:132-133` (checked in Step 3a) | `tests/agent/test_tool_round_completion.py` | Verified |
| `scripts/agent/tool_runner.py` | Modify: `execute_all_tool_calls` takes the boundary as a required keyword-only parameter and passes it to `complete_round` in `finish` | REQ-002; `complete_round` has one caller, `finish` at `:639`, reached only through `execute_all_tool_calls` (`:605`); this row was missing from the Plan | REQ-002 | `scripts/agent/tool_runner.py:605-612` `:638-646`; sole caller `scripts/agent/llm_turn_runner.py:166` (checked in Step 3a) | `tests/agent/test_tool_runner.py`, `tests/agent/test_tool_loop_guard_wiring.py`, `tests/integration/test_rag_turn_integration.py` | Verified |
| `scripts/agent/llm_turn_runner.py` | Modify: `run` takes the boundary as a required keyword-only parameter, passes it to `execute_all_tool_calls`; remove the assert | REQ-002; REQ-003; assert at `:158` | REQ-002; REQ-003 | `scripts/agent/llm_turn_runner.py:102-110` `:157-158` `:166` (checked in Step 3a) | `tests/agent/test_llm_turn_runner.py` | Verified |
| `scripts/agent/llm_turn_executor.py` | Modify: `handle_llm_turn` takes the boundary as a required keyword-only parameter and passes it to `runner.run` | REQ-002; the executor is the only path from the adapter to `run` | REQ-002 | `scripts/agent/llm_turn_executor.py:76-96` `:102` (checked in Step 3a) | `tests/agent/test_llm_turn_executor.py` | Verified |
| `scripts/agent/workflow_engine_adapter.py` | Modify: `execute_turn` takes the boundary as a required keyword-only parameter and threads it through `_run_turn_entry`, `_prepare_turn_input`, and `_run_execute_attempt` to the manager calls, the executor, and the final save; retire `TurnBoundaryMissingError` | REQ-002; REQ-003; read at `:423`, exception defined `:50`, raised `:425` | REQ-002; REQ-003 | `scripts/agent/workflow_engine_adapter.py:116-121` `:153` `:176` `:206` `:334` `:347-348` `:350` `:401` `:423-425` `:50` (checked in Step 3a) | `tests/agent/workflow/test_adapter_guards.py`, `tests/agent/test_orchestrator.py`, `tests/agent/workflow/test_no_workflow_bypass.py`, `tests/integration/test_orchestrator_integration.py` | Verified |
| `scripts/agent/orchestrator.py` | Modify: pass the boundary to `execute_turn` instead of assigning the ambient field | REQ-001; REQ-002; assignment at `:193` | REQ-001; REQ-002 | `scripts/agent/orchestrator.py:190-203` (checked in Step 3a) | `tests/agent/test_orchestrator.py`, `tests/agent/workflow/test_adapter_guards.py` | Verified |
| `scripts/agent/context.py` | Modify: remove `persistence_boundary` from `TurnState` | REQ-001; REQ-005; no reader remains after the consumer migration | REQ-001; REQ-005 | `scripts/agent/context.py:265` (checked in Step 3a) | `tests/agent/test_agent_repl_tool_exec.py` | Verified |
| `scripts/agent/services/session_transition.py` | Modify: rewrite the UNK-01 paragraph to the resolved state (field removed; idle decided by `current_turn_id`, as the paragraph already states) | REQ-005; open question at `:11-15`, reworded by commit 364714fa7 after the Plan was written | REQ-005 | `scripts/agent/services/session_transition.py:11-15` (checked in Step 3a) | `tests/agent/services/test_session_transition.py` | Verified |
| `registry/manifests/agent_api.yaml` | Modify: regenerate with `uv run python tools/generate_reference_table.py --manifests`: drop `TurnBoundaryMissingError`, update the `complete_round` and `execute_all_tool_calls` signatures | REQ-007; the manifest lists the retired class and both signatures; hand-editing is not allowed | REQ-007 | `registry/manifests/agent_api.yaml:2283-2288` `:2302-2304` `:2584-2589` (checked in Step 3a) | N/A: generated file, verified by `tools/generate_reference_table.py --check` | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify: regenerate with `uv run python tools/generate_reference_table.py --type agent` | REQ-007; the generated table lists the retired class and both signatures; the `generate_reference_table_check` gate fails otherwise | REQ-007 | `docs/23_agent/agent_13_reference-api-generated.md:251` `:254` `:271` (checked in Step 3a) | N/A: documentation only | Verified |
| `tests/agent/services/test_session_transition.py` | Modify: remove `test_a_stale_persistence_boundary_does_not_block`, which pins the removed field | REQ-005; the test sets `ctx.turn.persistence_boundary` at `:364` to prove a stale field does not block, which no longer exists | REQ-005; REQ-006 | `tests/agent/services/test_session_transition.py:360-369` (checked in Step 3a) | itself | Verified |
| `tests/agent/test_agent_repl_tool_exec.py` | Modify: fixture sets the field at `:442` and the prose pin at `:450` moves to the parameter shape; calls gain the boundary | REQ-001; REQ-006 | REQ-006 | `tests/agent/test_agent_repl_tool_exec.py:442` `:450` (checked in Step 3a) | itself | Verified |
| `tests/agent/test_history_compression_consistency.py` | Modify: `SimpleNamespace(persistence_boundary=...)` fixtures move to the parameter shape and `handle_history_compression` calls gain the boundary | REQ-001; REQ-006 | REQ-006 | `tests/agent/test_history_compression_consistency.py:256` `:296` `:382` `:464` (checked in Step 3a) | itself | Verified |
| `tests/agent/test_llm_turn_executor.py` | Modify: calls to `handle_llm_turn` gain the boundary argument | REQ-006 | REQ-006 | `tests/agent/test_llm_turn_executor.py:44` `:81` call sites (checked in Step 3a) | itself | Verified |
| `tests/agent/test_llm_turn_runner.py` | Modify: fixture assignment and the assertion through the field (`:73` `:82` `:552` `:897`) move to the parameter shape; `run` calls gain the boundary | REQ-001; REQ-006 | REQ-006 | `tests/agent/test_llm_turn_runner.py:73` `:82` `:552` `:897` (checked in Step 3a) | itself | Verified |
| `tests/agent/test_orchestrator.py` | Modify: fixture assignment (`:168`), the pin `:3864-3875` asserting the field is the sentinel, and field-through-write assertions (`:1442` `:2326` `:2341` `:2359` `:2385` `:3979`) move to the parameter shape; add the missing-boundary construction case | REQ-001; REQ-003; REQ-006 | REQ-003; REQ-006 | `tests/agent/test_orchestrator.py` 15 references to the field (checked in Step 3a) | itself | Verified |
| `tests/agent/test_resource_shutdown_coordinator.py` | Modify: fixture assignment at `:107` moves to the parameter shape; the `append_user_message` call gains the boundary | REQ-001; REQ-006 | REQ-006 | `tests/agent/test_resource_shutdown_coordinator.py:107` (checked in Step 3a) | itself | Verified |
| `tests/agent/test_tool_loop_guard_wiring.py` | Modify: fixture sets the field; `execute_all_tool_calls` calls gain the boundary | REQ-001; REQ-006 | REQ-006 | `tests/agent/test_tool_loop_guard_wiring.py` 3 references to the field (checked in Step 3a) | itself | Verified |
| `tests/agent/test_tool_round_completion.py` | Modify: fixture and calls to `complete_round` gain the boundary argument | REQ-001; REQ-006 | REQ-006 | `tests/agent/test_tool_round_completion.py` 5 references to the field (checked in Step 3a) | itself | Verified |
| `tests/agent/test_tool_runner.py` | Modify: fixture sets the field; `execute_all_tool_calls` calls gain the boundary | REQ-001; REQ-006 | REQ-006 | `tests/agent/test_tool_runner.py` 11 references to the field (checked in Step 3a) | itself | Verified |
| `tests/agent/workflow/test_adapter_guards.py` | Modify: the `TurnBoundaryMissingError` pin at `:133` is replaced by the construction case (boundary required by signature; degraded-session raise is the only turn-entry failure); `execute_turn` calls gain the boundary | REQ-003; REQ-006 | REQ-003; REQ-006 | `tests/agent/workflow/test_adapter_guards.py:23` `:71` `:115` `:133` (checked in Step 3a) | itself | Verified |
| `tests/agent/workflow/test_no_workflow_bypass.py` | Modify: the `execute_turn` calls (`:149` `:162`) gain the boundary and the stub manager methods (`:90` `:93`) take the new parameter; the ADR-001 INV-02 call-path scan at `:31` is re-run | REQ-006 | REQ-006 | `tests/agent/workflow/test_no_workflow_bypass.py:31` `:90` `:93` `:149` `:162` (checked in Step 3a) | itself | Verified |
| `tests/integration/test_orchestrator_integration.py` | Modify: fixture assignment and field-through assertions (`:75` `:252` `:468` `:484`) move to the parameter shape; the `_prepare_turn_input` calls (`:703` `:711`) gain the boundary | REQ-001; REQ-006 | REQ-006 | `tests/integration/test_orchestrator_integration.py:75` `:252` `:468` `:484` `:703` `:711` (checked in Step 3a) | itself | Verified |
| `tests/integration/test_rag_turn_integration.py` | Modify: fixture assignment (`:149` `:196` `:201`) moves to the parameter shape | REQ-001; REQ-006 | REQ-006 | `tests/integration/test_rag_turn_integration.py:149` `:196` `:201` (checked in Step 3a) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/history_selection_policy.py` | The `_protect_tail_start` case named in the Issue's Unknowns; recorded as an accepted contract under the recommended decision, not moved | REQ-004 (see Unknowns UNK-01) |
| `issues/done/20261107-203226_wfaudit013_adapter-production-asserts.md` | The adjudicated production-assert posture the removed assert sites must follow | REQ-003 |
| `plans/done/20261101-143236_histlock001_history-compression-bypasses-conversation-lock.md` | The locked history-swap path (`swap_history`) this refactor must not bypass | REQ-006 |
| `docs/10_adr/adr_01_index.md` | INV-02 test citation gate for `test_no_workflow_bypass.py`; consumer-scan candidates at `:192` `:250-251`: citation lines only, no field contract — not affected | REQ-006 |
| `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | Consumer-scan candidates at `:183` `:222`: citation lines only, no field contract — not affected | REQ-006 |
| `scripts/agent/session_message_repo.py` | The repository contracts (`save_many -> int`, `save_phase_grouped -> int`, `replace_messages -> int or None`, `restore_session_image` arguments) the new `AgentSession` seam must mirror | REQ-004 |
| `scripts/agent/commands/cmd_context.py` | Existing user of the current-session `AgentSession.replace_messages`; it must keep that wrapper unchanged | REQ-004 |
| `tools/generate_reference_table.py` | The generator that owns `registry/manifests/agent_api.yaml` and the generated reference page; hand edits are not allowed | REQ-007 |

## Acceptance Criteria
- AC-1 (REQ-001): No consumer reads `persistence_boundary` to decide whether to persist; persistence call sites take the boundary as a parameter.
- AC-2 (REQ-003): Missing boundary cannot happen by construction; the four assert sites and `TurnBoundaryMissingError` are gone, and the single turn-entry failure surface (`session.turn_boundary()` degraded raise) is asserted in a test.
- AC-3 (REQ-004): `turn_persistence.py` contains no `_message_repo` private reach, pinned by a source-scan test; all writes go through public `AgentSession` methods that return the repository's written counts.
- AC-4 (REQ-005): `session_transition.py` no longer carries the open question and no test sets the removed field.
- AC-5 (REQ-006): Targeted turn-path tests pass; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` is clean.
- AC-6 (REQ-007): `uv run python tools/generate_reference_table.py --check` reports no drift and `TurnBoundaryMissingError` is absent from `registry/manifests/agent_api.yaml`.

## Tests
- REQ-006: targeted pytest per module change-step on the suites listed in Implementation Target Files; the new construction case in `tests/agent/test_orchestrator.py` replaces the `test_adapter_guards.py:133` pin; `tests/agent/test_turn_persistence.py` gains the no-private-reach scan and the written-count pins. No full-suite run in this issue.
- REQ-006: diff-scoped coverage applies to `scripts/` lines: no changed `scripts/` lines exist at HEAD, so the implementation diff must reach `--fail-under=90` per `rules/toolchain.md` section 7.
- Pins checked in Step 3: `test_no_workflow_bypass.py` call-path scan (must be re-run after signature changes), `test_orchestrator.py:3875` field-sentinel pin (moves to the parameter shape), `test_adapter_guards.py:71` never-reaches-audit pin (replaced, recorded).

## Documentation Impact
`docs/23_agent/agent_13_reference-api-generated.md` and its source `registry/manifests/agent_api.yaml` must be regenerated (REQ-007): the generated table lists the retired `TurnBoundaryMissingError` and the signatures of `complete_round` and `execute_all_tool_calls` (Step 3a corrected the earlier `N/A`, which had grepped only for `persistence_boundary`). No hand-written page describes how components obtain the boundary or the changed parameters (grep over `docs/` for `persistence_boundary` returns nothing; pages that name `execute_turn`, `handle_llm_turn`, or `execute_all_tool_calls` do so without parameters or as a stylized flow, so they are not affected). If the contract statement is later added to turn-flow documentation, `skills/DESIGN.md` Docs content policy applies (state the contract, not per-method plumbing).

## Assumptions
- No import cycle arises from the parameter migration (all consumers already hold the boundary instance or reach it through `ctx`; the added typing imports stay within the `skills/DESIGN.md` import layer contract); the Issue's stop-and-report condition applies if this assumption fails during implementation.
- `test_no_workflow_bypass.py` remains green after the migration because the call-path structure is unchanged; only the scan entries may need re-expression.
- Step 3a finding: `AgentSession.save` and `save_many` return `None` (`scripts/agent/session.py:169-184`), but `TurnPersistence._commit_write(expected, written)` needs the repository's written count, so the seam widens their return type to `int`; their other callers ignore the value (`scripts/agent/tool_runner.py:633`). The existing `replace_messages(messages)` wrapper uses the current session id and skips silently without one (`:186-198`); the boundary rewrites under the session id it captured, so the seam adds `replace_session_messages(session_id, messages)` and leaves `replace_messages` for `scripts/agent/commands/cmd_context.py:231`.
- Step 3a finding: the boundary also has to pass through `execute_all_tool_calls` in `scripts/agent/tool_runner.py` (the only caller of `complete_round`), and through the adapter's private helpers, because `engine.run` calls closures that read it; both are rows now.
- Overlap judgment (post-freeze, `tools/check_plan_target_overlaps.py --plan`): all five findings are compatible, none is a conflict. `scripts/agent/tool_runner.py` (mcpcallrev002, mcpcallrev003, mcpcallrev004, mcpcallrev005, flowrev001) edits other symbols (`_emit_tool_result`, `_execute_with_dag`, the `_recorded_call` docstring, recorder writes); mcpcallrev004 edits the same inner `finish()` of `execute_all_tool_calls` (the reason argument), this Plan adds the `boundary` argument to the same call, so whichever lands second re-reads that call. `scripts/agent/workflow_engine_adapter.py` (flowrev001 awaits offloaded helpers in `execute_turn`, flowrev002 guards the halted write in `_run_turn_entry`) is a sequencing dependency on the signatures this Plan changes: a later edit uses the `boundary` keyword. The test-file overlaps (`test_orchestrator.py`, `test_tool_round_completion.py`, `test_tool_runner.py`) touch different tests.
- Parameter form (recommended, UNK-04): `boundary` is a required keyword-only parameter (`*, boundary: TurnPersistence`), typed with a `TYPE_CHECKING` import, so positional call sites cannot pass it by accident and a missing argument is a `TypeError` at the call.
- Sequencing with replrev005 (open, command-path compression ownership split): both touch `scripts/agent/conversation_state_manager.py` history compression; this Plan goes first because replrev005 rebases on the explicit boundary parameter (recorded as the order recommendation; confirmed when replrev005 is processed).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the private `AgentSession` reaches (`TurnPersistence` on `_message_repo`, `HistoryManager` on `HistorySelectionPolicy._protect_tail_start` at `history.py:516`) are accepted contracts or drift (`不明`, owner decision) | No recorded decision | Owner decision. Recommended: turn-persistence reaches are drift, fixed by the public wrappers in row 2; the `HistoryManager` case is an accepted module-private contract within the history pair and stays out of this Plan's rows | False |
| UNK-02 | Whether the owner wants the ambient `TurnState` field kept for reporting or removed entirely | No recorded decision; after the migration no reader remains | Owner decision. Recommended: remove the field (there is nothing left to report from); this is the decision recorded in Implementation Intent and encoded in row 1 | False |
| UNK-03 | Whether retiring `TurnBoundaryMissingError` conflicts with the taxonomy-preservation constraint | None remains — recorded here: no audit-visible `error_kind` ever derived from it (`test_adapter_guards.py:71` pins it never reaches `audit_stage_completed`), so the consolidation is within the constraint | Recorded decision (Construction, AC-2); owner may instead keep one named raise site, which would change rows 8 and 21 only | False |
| UNK-04 | Whether the new `boundary` parameter is positional or keyword-only | No recorded decision | Owner decision. Recommended: required keyword-only (see Assumptions); this changes call-site spelling only, not which rows are touched | False |
| UNK-05 | Whether `AgentSession` should widen `save` and `save_many` to return the written count or add separate count-returning methods | No recorded decision | Owner decision. Recommended: widen the return type to `int` (every other caller ignores it, and a second method name for the same operation would duplicate the seam); changes only row 1 | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/session.py` | Modify | Medium: new public methods and a widened return type of `save`/`save_many`; callers ignore the value | 7 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/turn_persistence.py` | Modify | Low: private reach routing change only, no signature change | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_turn_persistence.py` | Modify | Low: new pins, existing patches keep working through delegation | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/conversation_state_manager.py` | Modify | Medium: signature change, 2 call sites in the adapter prepare stage | 6 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/tool_round_completion.py` | Modify | Low: signature change, one caller (`finish` in `tool_runner.py`) | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/tool_runner.py` | Modify | Medium: public `execute_all_tool_calls` signature change, one production caller; module at 28129 B (gate 32768 B) | 6 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/llm_turn_runner.py` | Modify | Medium: signature change, one caller (executor) | 3 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/llm_turn_executor.py` | Modify | Medium: signature change, called from the adapter turn stage | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/workflow_engine_adapter.py` | Modify | High: public turn entry signature change plus retired exception type, ADR-001 INV-02 gate | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/orchestrator.py` | Modify | Medium: 10 importers, assignment replaced by an argument | 4 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/context.py` | Modify | High: removing a TurnState field touches 12 test files (45 consumer-scan candidates) | 15 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/services/session_transition.py` | Modify | Low: prose record update | 9 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low: generated file, regenerated by the repository tool | 63 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low: generated page, regenerated by the repository tool | 36 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_session_transition.py` | Modify | Low: one test removed | 10 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_agent_repl_tool_exec.py` | Modify | Low: fixture or call-site updates in a test file | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_history_compression_consistency.py` | Modify | Low: fixture or call-site updates in a test file | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_llm_turn_executor.py` | Modify | Low: fixture or call-site updates in a test file | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_llm_turn_runner.py` | Modify | Low: fixture or call-site updates in a test file | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_orchestrator.py` | Modify | Low: fixture or call-site updates in a test file | 15 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_resource_shutdown_coordinator.py` | Modify | Low: fixture or call-site updates in a test file | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_loop_guard_wiring.py` | Modify | Low: fixture or call-site updates in a test file | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_round_completion.py` | Modify | Low: fixture or call-site updates in a test file | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_runner.py` | Modify | Low: fixture or call-site updates in a test file | 10 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_adapter_guards.py` | Modify | Low: fixture or call-site updates in a test file | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_no_workflow_bypass.py` | Modify | Low: fixture or call-site updates in a test file | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_orchestrator_integration.py` | Modify | Low: fixture or call-site updates in a test file | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_rag_turn_integration.py` | Modify | Low: fixture or call-site updates in a test file | 2 | High (100% single author) | not applicable (rsynced) |

## Design
- Architecture (Step 3 Path B): the boundary becomes a required keyword-only parameter along one chain (orchestrator → adapter → prepare stage / executor → runner → `execute_all_tool_calls` → `complete_round`). Import graph: no new runtime edge; the migrated consumers take `TurnPersistence` as a typing-only import (TYPE_CHECKING), so the only runtime edge among the turn files stays the existing `agent.turn_persistence` → `agent.session` one, and the `context.py` field removal deletes its typing edge to `agent.turn_persistence`. All the affected modules are in the `agent` layer (`rules/env.md` Architecture), so `lint-imports` cannot see an intra-layer cycle; the stop-and-report rule covers the runtime-import case.
- Consumer scan (`persistence_boundary` via `tools/scan_change_consumers.py`, re-run in Step 3a): 8 `scripts/` candidates, all target rows; 11 test files reference the field, all target rows, plus the signature-call suites `tests/agent/test_llm_turn_executor.py` and `tests/agent/test_tool_loop_guard_wiring.py`; `tests/agent/test_conversation_state_manager.py` was dropped because it calls none of the changed methods (the earlier Plan listed it without a call site). Step 3a added `scripts/agent/tool_runner.py` (the only caller of `complete_round`), `registry/manifests/agent_api.yaml` and `docs/23_agent/agent_13_reference-api-generated.md` (generated from the manifest, listing the retired class and two signatures), and `tests/agent/services/test_session_transition.py` (pins the removed field). ADR citation candidates stay `not affected: citation lines only, no field contract`.
- Public seam (Step 3a): `AgentSession` already wraps `save`, `save_many`, and `replace_messages`, but not with the repository contracts the boundary uses (see Assumptions); the seam keeps the old `replace_messages(messages)` for `scripts/agent/commands/cmd_context.py` and adds `replace_session_messages(session_id, messages)` for the boundary.
- Predictable fallout: module sizes far below the 32768 B gate (largest target `context.py` 22503 B, headroom 10265 B; `llm_turn_runner.py` 23001 B); the five new wrappers add roughly 1 kB to `session.py`. Pinned counts covered in Tests.
- Historical analysis (30-day churn, from `tools/fill_affected_areas.py`): `context.py` 16, `test_tool_runner.py` 12, `test_orchestrator.py` 15, `session.py` / `session_transition.py` / `test_conversation_state_manager.py` / `test_llm_turn_runner.py` 7, adapter 6, csm 6, `test_history_compression_consistency.py` 6, orchestrator 5, runner 3, turn_persistence 2, `test_adapter_guards.py` 2, `llm_turn_executor.py` 2, `test_no_workflow_bypass.py` 3, integration suites 4 each, `tool_round_completion.py` 0.
- Operational dependency inspection: no MCP server, DB, port, or package change; not applicable. Persisted-schema check: not applicable (`AgentSession` wrappers add no schema change).

## Implementation steps
1. **Phase 1: Public repository seam**
   - [ ] Add the public seam to `AgentSession`: five new wrappers, `replace_session_messages`, and the written-count return of `save` and `save_many` (REQ-004; `scripts/agent/session.py`).
   - [ ] Update `TurnPersistence` writes to go through the public methods; remove private reaches (REQ-004; `scripts/agent/turn_persistence.py`).
   - [ ] Add the no-private-reach scan and the written-count pins (REQ-004; `tests/agent/test_turn_persistence.py`).
2. **Phase 2: Consumer migration**
   - [ ] Change `append_user_message` and `handle_history_compression` to take the boundary as a required keyword-only parameter; remove both asserts (REQ-002; REQ-003; `scripts/agent/conversation_state_manager.py`).
   - [ ] Change `complete_round` to take the boundary as a required keyword-only parameter; remove the assert (REQ-002; REQ-003; `scripts/agent/tool_round_completion.py`).
   - [ ] Change `execute_all_tool_calls` to take the boundary and pass it to `complete_round` (REQ-002; `scripts/agent/tool_runner.py`).
   - [ ] Change `run` to take the boundary and pass it to `execute_all_tool_calls`; remove the assert (REQ-002; REQ-003; `scripts/agent/llm_turn_runner.py`).
   - [ ] Change `handle_llm_turn` to carry the boundary through to the runner (REQ-002; `scripts/agent/llm_turn_executor.py`).
   - [ ] Change `execute_turn` to take the boundary, thread it through the adapter's private helpers, and retire `TurnBoundaryMissingError` (REQ-002; REQ-003; `scripts/agent/workflow_engine_adapter.py`).
   - [ ] Change the orchestrator to pass the boundary to `execute_turn` instead of assigning the ambient field (REQ-001; REQ-002; `scripts/agent/orchestrator.py`).
3. **Phase 3: Field removal and record**
   - [ ] Remove `persistence_boundary` from `TurnState` (REQ-001; REQ-005; `scripts/agent/context.py`).
   - [ ] Rewrite the UNK-01 paragraph to the resolved state (REQ-005; `scripts/agent/services/session_transition.py`).
4. **Phase 4: Generated API reference**
   - [ ] Update the manifest and the generated page by regenerating them: `uv run python tools/generate_reference_table.py --manifests`, then `--type agent` (REQ-007; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`).
5. **Phase 5: Tests**
   - [ ] Remove the stale-field test (REQ-005; `tests/agent/services/test_session_transition.py`).
   - [ ] Move fixture assignments, field-through assertions, and call sites to the parameter shape (REQ-001; REQ-006; `tests/agent/test_agent_repl_tool_exec.py`, `tests/agent/test_history_compression_consistency.py`, `tests/agent/test_llm_turn_executor.py`, `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_orchestrator.py`, `tests/agent/test_resource_shutdown_coordinator.py`, `tests/agent/test_tool_loop_guard_wiring.py`, `tests/agent/test_tool_round_completion.py`, `tests/agent/test_tool_runner.py`, `tests/agent/workflow/test_no_workflow_bypass.py`, `tests/integration/test_orchestrator_integration.py`, `tests/integration/test_rag_turn_integration.py`).
   - [ ] Replace the `TurnBoundaryMissingError` pin with the construction case in `tests/agent/workflow/test_adapter_guards.py` and add the missing-boundary construction case in `tests/agent/test_orchestrator.py` (REQ-003; REQ-006).
6. **Phase 6: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run targeted pytest on the turn-path suites, `uv run python tools/generate_reference_table.py --check`, and the fast validation gates for the changed files, including the mypy form named by AC-5 (REQ-006; REQ-007).

### Release units
**Unit**: explicit-turn-boundary | **Phases**: 2, 3, 4, 5 | **Reason**: a required boundary parameter breaks every caller, fixture, and the generated-reference gate until all four phases land together

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Turn path (rows 1-12) | Unit per module, then targeted integration | `uv run pytest tests/agent/test_llm_turn_runner.py tests/agent/test_llm_turn_executor.py tests/agent/test_conversation_state_manager.py tests/agent/test_turn_persistence.py tests/agent/test_tool_round_completion.py tests/agent/workflow/` | All green with the boundary as a parameter |
| `tests/integration/` turn suites | Integration | `uv run pytest tests/integration/test_orchestrator_integration.py tests/integration/test_rag_turn_integration.py` | Field-through assertions pass in the parameter shape |
| All changed files | Static checks | `uv run python tools/run_validation_gates.py` | ruff clean; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` clean; diff-cover reaches `--fail-under=90` on changed `scripts/` lines |
| Generated reference (rows 13-14) | Drift check | `uv run python tools/generate_reference_table.py --check` | No drift; `TurnBoundaryMissingError` absent from the manifest |

## Risks
- **Risk**: the 14 test suites encode the ambient shape; the migration could silently break fixtures that rely on `MagicMock` auto-attributes → **Mitigation**: the test rows are executed per change-step (Phase 2), and the pins listed in Tests are moved explicitly rather than relying on mock auto-attributes.
- **Risk**: a consumer cannot take an explicit boundary without an import cycle → **Mitigation**: the Issue's stop-and-report rule; no new runtime import edge is planned, only typing imports, and Assumptions records this.
- **Risk**: removing `TurnBoundaryMissingError` could change an audit-visible `error_kind` → **Mitigation**: recorded in UNK-03 that the type never reached `audit_stage_completed`; the retired-taxonomy note lives in this Plan.
- **Risk**: Phases 2 to 5 cannot be validated one by one (a required parameter breaks callers, fixtures, and the generated-reference gate until all land) → **Mitigation**: declared as the release unit `explicit-turn-boundary`; Phase 1 is additive and passes alone, so it is validated and committed first.
- **Risk**: widening `AgentSession.save` and `save_many` to return the count could break a caller that relies on `None` → **Mitigation**: the only other caller ignores the value (`scripts/agent/tool_runner.py:633`), and `mypy` reports a mismatch.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the public seam, route TurnPersistence through it, add its pins | Completed | 20261222-160731 | 20261222-161554 | Phase 1 closed by the plan batch seq 01-03: filtered full suite rc=0, 20273 passed, 1 skipped (156 deselected of 20430 collected) |
| 2 | Migrate consumers to the explicit boundary parameter | Completed | — | 20261222-171648 |  |
| 3 | Remove the ambient field and rewrite the UNK-01 paragraph | Completed | — | 20261222-171648 |  |
| 4 | Regenerate the manifest and the generated reference page | Completed | — | 20261222-171648 |  |
| 5 | Move test fixtures and add the construction cases | Completed | — | 20261222-171648 |  |
| 6 | Deploy hand-off and targeted verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-103203_01_scripts_agent_session.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-103203_02_scripts_agent_turn_persistence.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-103203_03_tests_agent_test_turn_persistence.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-103203_04_scripts_agent_conversation_state_manager.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-103203_05_scripts_agent_tool_round_completion.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-103203_06_scripts_agent_tool_runner.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-103203_07_scripts_agent_llm_turn_runner.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-103203_08_scripts_agent_llm_turn_executor.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-103203_09_scripts_agent_workflow_engine_adapter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-103203_10_scripts_agent_orchestrator.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-103203_11_scripts_agent_context.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261222-103203_12_scripts_agent_services_session_transition.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261222-103203_13_registry_manifests_agent_api.yaml.md | 4 | Procedure | Completed | — | — |
| implementations/20261222-103203_14_docs_23_agent_agent_13_reference-api-generated.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261222-103203_20_tests_agent_test_orchestrator.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261222-103203_25_tests_agent_workflow_test_adapter_guards.py.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-010541_replrev004_explicit-turn-persistence-boundary.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-101129
- **Evidence revision**: 0c3ef37841fe6c9db300cf99a96f1fe53e866f25
- **Related target files**: `scripts/agent/session.py`, `scripts/agent/turn_persistence.py`, `tests/agent/test_turn_persistence.py`, `scripts/agent/conversation_state_manager.py`, `scripts/agent/tool_round_completion.py`, `scripts/agent/tool_runner.py`, `scripts/agent/llm_turn_runner.py`, `scripts/agent/llm_turn_executor.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/orchestrator.py`, `scripts/agent/context.py`, `scripts/agent/services/session_transition.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`, `tests/agent/services/test_session_transition.py`, `tests/agent/test_agent_repl_tool_exec.py`, `tests/agent/test_history_compression_consistency.py`, `tests/agent/test_llm_turn_executor.py`, `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_orchestrator.py`, `tests/agent/test_resource_shutdown_coordinator.py`, `tests/agent/test_tool_loop_guard_wiring.py`, `tests/agent/test_tool_round_completion.py`, `tests/agent/test_tool_runner.py`, `tests/agent/workflow/test_adapter_guards.py`, `tests/agent/workflow/test_no_workflow_bypass.py`, `tests/integration/test_orchestrator_integration.py`, `tests/integration/test_rag_turn_integration.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent decision; field and assignment verified at `scripts/agent/context.py:265`, `scripts/agent/orchestrator.py:193` | `scripts/agent/context.py`, `scripts/agent/orchestrator.py` | Phase 3, Phase 2 | AC-1 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-002 | Required Changes; call chains verified at adapter `:347-348` `:401` `:423`, runner `:157` `:166`, executor `:76-96`, csm `:150` `:330`, round completion `:132`, `tool_runner.py:639` | `scripts/agent/conversation_state_manager.py`, `scripts/agent/tool_round_completion.py`, `scripts/agent/tool_runner.py`, `scripts/agent/llm_turn_runner.py`, `scripts/agent/llm_turn_executor.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/orchestrator.py` | Phase 2 | AC-1 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria; asserts verified at runner `:158`, csm `:150-151` `:330-332`, round completion `:133`; single surface at `scripts/agent/session.py:236` | `scripts/agent/workflow_engine_adapter.py`, `tests/agent/workflow/test_adapter_guards.py` | Phase 2, Phase 5 | AC-2 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-004 | Required Changes; wrapper contracts verified at `scripts/agent/session.py:169-198` against `scripts/agent/session_message_repo.py`, reaches at `scripts/agent/turn_persistence.py` eight sites | `scripts/agent/session.py`, `scripts/agent/turn_persistence.py`, `tests/agent/test_turn_persistence.py` | Phase 1 | AC-3 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-005 | Acceptance Criteria; open question verified at `scripts/agent/services/session_transition.py:11-15`, stale-field test at `tests/agent/services/test_session_transition.py:360` | `scripts/agent/services/session_transition.py`, `tests/agent/services/test_session_transition.py` | Phase 3, Phase 5 | AC-4 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-006 | Constraints + Testing Expectations | the test files of rows 15-28 | Phase 5 | AC-5 | Validation plan row 3 | Explicit in issue |
| REQ-007 | Step 3a: the generated reference lists the retired class and two signatures (`registry/manifests/agent_api.yaml:2284-2288` `:2302-2304` `:2584-2589`; `docs/23_agent/agent_13_reference-api-generated.md:251` `:254` `:271`) | `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md` | Phase 4 | AC-6 | Validation plan row 4 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-103203 -->
