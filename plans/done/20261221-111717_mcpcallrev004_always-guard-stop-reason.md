## Goal
- Make the round's stop reason a derived fact: record guard activation where the guard trips, and pass that derived value to `finish()` instead of the hardcoded `ToolCallStopReason.GUARD_STOP`.

## Priority
Low

## Scope
- **In-Scope**: a guard-activation state on `ToolLoopGuard` (`scripts/agent/tool_loop_guard.py`) set at the two runner break sites; `execute_all_tool_calls` passes the derived reason to `finish()` (`scripts/agent/tool_runner.py`); one new test in `tests/agent/test_tool_runner.py` locking the no-guard-fired case.
- **Out-of-Scope**: `ToolCallStopReason` members and existing stop texts (unchanged); the pairing algorithm itself (`scripts/agent/tool_result_pairing.py` is reference only, no change); the cancelled-round dispatch-state partition in `complete_round` (unchanged); guard threshold tuning; `ROUND_INFLIGHT` keep-or-remove (the sibling docs-drift Issue); adding a new stop-reason member (the Issue's instruction: do not generalize the taxonomy).
- **Dependencies**: `N/A: none` — the predecessor Issue named in Background is landed, so it is the reason the current label is accidentally true, not an ordering dependency.

## Background
Verified at current source (Step 2):
- `scripts/agent/tool_runner.py:682` ends the normal path with `await finish(ToolCallStopReason.GUARD_STOP)` regardless of guard state; `finish` is the closure at `:650` that calls `complete_round`. The Issue is correct.
- The trip sites are `scripts/agent/tool_runner.py:206` (`_run_group_calls`, sequential group break) and `:558` (`_run_plan_batches`, post-batch break), both via `guard.scan_empty_result_repeat()`, which is a pure scan that records nothing (`scripts/agent/tool_loop_guard.py:233-240`); the guard hint is written only by `check_empty_result_repeat` (`:242-258`) after the round. So the fact "the guard tripped during this round" is currently not held anywhere (checked in Step 2).
- `scripts/agent/tool_result_pairing.py:21-32` `_STOP_TEXT` and `pair_round_results` (`:35-55`) apply `_STOP_TEXT[stop_reason]` to every unanswered declared id; `complete_round` uses it at `scripts/agent/tool_round_completion.py:111-125`. `reason` is used nowhere else in the round — no audit, stats, or snapshot record reads it (checked in Step 2), so the reason value is observable only through synthesized row text.
- `ToolLoopGuard` is imported in `scripts/agent/tool_runner.py` under `TYPE_CHECKING` only (`:73`); a new method or attribute on the instance is reachable at runtime without a runtime import change (checked in Step 2). The guard is constructed per turn (`:105`), so an instance-level flag is per-turn state (checked in Step 2).
- Scheduler validation means only guard activation leaves unanswered ids today (`build_execution_groups` raises `DuplicateToolCallIdError` / `MissingToolSpecError`); preparation-side rejection answers ids before execution (the landed predecessor). So the change is behavior-preserving at HEAD: no existing test can produce a false label.
- Existing guard tests genuinely trip the guard, so they stay green under derivation: `tests/agent/test_tool_runner.py:1154` (`TestMidRoundGuardStop`, guard fires, post-round check records the hint) and `:1182` (guard trips after the second empty result, `call_read_3` never dispatched) (checked in Step 2). No test asserts the label without the guard firing (checked in Step 2).
- Adversarial correction (Step 3a, this pass): one `ToolLoopGuard` serves every round of a turn (`scripts/agent/llm_turn_executor.py:94` builds it once; `scripts/agent/llm_turn_runner.py` loops `for turn in range(ctx.cfg.tool.max_tool_turns)` and calls `execute_all_tool_calls` each round), and the per-tool empty counts reset to 0 on any non-empty result (`scripts/agent/tool_loop_guard.py:222-228`). A never-cleared instance flag set in round 1 would therefore stay true in a later round whose guard condition no longer holds, and label that round's unanswered ids "stopped by a loop guard" — the false fact this Plan exists to remove. The flag must be round-scoped: cleared by `begin_round()` at the start of `execute_all_tool_calls`. The earlier Risk that the instance is per turn was too weak (it answers cross-turn reuse, not cross-round reuse).
- Adversarial note on the Issue's "the guard check only guards the reason text": that is true only for the no-unanswered-id case. For a no-guard-fired round *with* unanswered ids the reason value is the whole observable outcome, so a value must be chosen — recorded as a decision below (UNK-01). Today that combination is unreachable, which is why the change is latent-risk hygiene rather than a behavior fix.
- Documentation Impact confirmed as no change: `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md:75` states the row text reflects the stop reason and dispatch state, and `:99` states a mid-round trip ends the remaining calls and those ids are synthesized — both stay accurate when the reason is derived; no test pins the wording (checked in Step 2).
- Path A: 3 target rows (≤3-file threshold), no docs row.

## Problem
The round's stop reason is asserted from a constant rather than from the mechanism that ended the round. The data flow cannot distinguish a guard-stopped round from any other stopped round, so a false "stopped by a loop guard" row would be written to history and the persisted batch the moment a second early-exit path exists.

## Reason for Change
History rows and audit-visible text should state established facts. The repository's pattern is to derive reported state from the mechanism that produced it; here the label is accidentally true only by accident of the current control flow.

## Implementation Intent
Recorded decisions (recommendations; owner may override — see Unknowns):
- Guard state: add a round-scoped activation flag on `ToolLoopGuard`: `begin_round()` clears it (called at the start of `execute_all_tool_calls`), `mark_fired()` sets it, and `round_stop_reason()` returns `GUARD_STOP` when it is set and `ROUND_NOT_COMPLETED` otherwise. The flag is set at the two runner break sites (`:206` `:558`), which is where the trip is observable; `scan_empty_result_repeat()` itself stays a pure scan (its "records nothing" contract at `:234` is preserved by setting the flag at the call site, not inside the scan).
- Label for the no-fire case: `execute_all_tool_calls` passes `ToolCallStopReason.ROUND_NOT_COMPLETED` when the guard did not fire. Rationale: it is the only existing member that is factually true for a round that ends with unanswered ids without a guard trip, it adds no taxonomy (the Issue's instruction), and its text plus the dispatch-state partition in `complete_round` (`:111-125`) are accurate for both the never-dispatched and the dispatched-but-unanswered sub-cases. No observable change at HEAD because no such round exists.
- New test locks the negative case: a round with an unanswered declared id and no guard trip must produce the not-completed text, not the guard text (the guard's flag stays false). The existing guard tests keep their assertions and additionally assert the flag is set.

## Requirements
- `REQ-001`: `ToolLoopGuard` holds the per-round activation fact, cleared by `begin_round()` at the start of each round and set at the two runner trip sites; `scan_empty_result_repeat()`'s record-nothing contract is unchanged.
- `REQ-002`: `finish()` receives the derived reason: guard text when the guard fired, the round-not-completed text when it did not; no `ToolCallStopReason` member or stop text is added or changed.
- `REQ-003`: Pairing behavior for genuinely guard-stopped rounds is unchanged (existing guard tests stay green).
- `REQ-004`: A test asserts that a round ending with unanswered ids and no guard firing cannot produce the guard text; `state.collected` and pairing semantics are otherwise unchanged. The flag and negative-case assertions live in `tests/agent/test_tool_runner.py` (the Path A row count), so `tests/agent/test_tool_loop_guard.py` stays reference-only and its existing pins must pass without edit.
- `REQ-005`: Static checks stay clean; the `TYPE_CHECKING`-only import in `scripts/agent/tool_runner.py` is not turned into a runtime import.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_loop_guard.py` | Modify: add the per-round activation flag and its reader (`round_stop_reason()` / `mark_fired()`); the scan itself stays record-nothing | REQ-001; the activation fact has no holder today | REQ-001; REQ-002 | `scripts/agent/tool_loop_guard.py:105-129` (instance state), `:233-240` pure scan, `:242-258` hint-only recorder (checked in Step 2) | covered by the companion tests of the `scripts/agent/tool_runner.py` row (flag assertion, Path A row placement); no test file of its own | Verified |
| `scripts/agent/tool_runner.py` | Modify: call `begin_round()` at round start, mark activation at `:206` and `:558`; `finish()` at `:682` receives the derived reason instead of the constant | REQ-002; REQ-005; the hardcoded label is the issue's target | REQ-002 | `scripts/agent/tool_runner.py:206` `:558` `:650` `:682`; `TYPE_CHECKING` import at `:73` (checked in Step 2) | `tests/agent/test_tool_runner.py` | Verified |
| `tests/agent/test_tool_runner.py` | Modify: add the no-guard-fired negative test; assert activation on the two existing guard tests | REQ-004; the negative case is currently untestable because no test can produce it | REQ-003; REQ-004 | `tests/agent/test_tool_runner.py:1154` `:1182` (both trip the guard, checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/tool_result_pairing.py` | Consumer of the reason: `_STOP_TEXT` (`:21-32`) and `pair_round_results` (`:35-55`); not modified | REQ-003 |
| `scripts/agent/tool_round_completion.py` | The reason-branch partition (`:111-125`) that the no-fire label routes through; confirms `reason` is used only for row text | REQ-002; Background |
| `tests/agent/test_tool_result_pairing.py` | Passes `GUARD_STOP` explicitly (`:13` `:55`); must stay green with no change | REQ-003 |
| `tests/agent/test_tool_round_completion.py` | Guard-stop pins (`:116` `:135` `:202` `:210` `:329` `:343`) must stay green | REQ-003 |
| `tests/agent/test_tool_loop_guard.py` | Existing guard pins must stay green without edit; confirms no test asserts guard state shape that a new instance flag would break | REQ-003; Path A row placement |
| `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` | Confirms the stop-reason sentences (`:75` `:99`) stay accurate without edit | Documentation Impact |

## Acceptance Criteria
- AC-1 (REQ-001): the guard's activation flag is cleared at round start and set by both runner trip sites (sequential-group break and post-batch break); `rg` shows no change to `scan_empty_result_repeat`'s record-nothing behavior.
- AC-2 (REQ-002): `finish()` is called with the derived reason; no literal `finish(ToolCallStopReason.GUARD_STOP)` remains; members and texts unchanged.
- AC-3 (REQ-003): existing guard tests (`tests/agent/test_tool_runner.py:1154` `:1182`) and the pairing and round-completion pins stay green without edit.
- AC-4 (REQ-004): the new tests show a round with an unanswered id and no guard trip yields the round-not-completed text and never the guard text, including a second round on a guard whose flag was set in the first round.
- AC-5 (REQ-005): ruff clean; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding.

## Tests
- REQ-004: targeted pytest on `tests/agent/test_tool_runner.py` (new negative case plus activation assertions on the existing guard tests). No full-suite run. `tests/agent/test_tool_loop_guard.py`, `tests/agent/test_tool_result_pairing.py`, and `tests/agent/test_tool_round_completion.py` run unchanged to confirm AC-3: the flag and negative-case assertions are placed in the runner test module so no additional test file becomes a target row.
- REQ-005: fast validation gates for the changed files.
- diff-cover: two `scripts/` target rows change, so the implementation diff must reach `--fail-under=90` per `rules/toolchain.md` section 7; the new negative test plus the activation assertions are the covering tests for the added guard reader and the derived-label call site.

## Documentation Impact
None: the stop-reason sentences in `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` (`:75` `:99`) remain accurate under derivation (verified in Step 2); no test pins the wording. Per `docs/00_index.md` task-scope mapping, the agent tool-execution doc is the page that would have needed an update if the vocabulary changed — it does not.

## Assumptions
- Post-freeze overlap judgment (Step 8b): `scripts/agent/tool_runner.py` and `tests/agent/test_tool_runner.py` are also targeted by plans `20261221-110131` (Mcpcallrev002, tool-result log emitter), `20261221-111017` (Mcpcallrev003, discarded DAG ordering), and `20261221-112226` (Mcpcallrev005, stale docstring citations) — **compatible** with all three. Mcpcallrev002 changes only `_emit_tool_result` log content and reads a length constant from `agent.tool_result_audit`; Mcpcallrev003 removes `_execute_with_dag`'s sort/return and the helper accumulations but keeps both guard-trip breaks, which is the state this Plan reads; Mcpcallrev005 changes only `_recorded_call`'s docstring citation text. The three changes touch different functions or different aspects of the same break sites, no shared symbol, and the guard-trip behavior this Plan derives is preserved under either; no ordering dependency is required between them.
- The no-fire label is `ROUND_NOT_COMPLETED` (recorded decision, UNK-01); the alternative of a `None` reason with a pairing guard is rejected as a larger change (pairing signature change) contrary to the Issue's smallest-change instruction.
- The change is behavior-preserving at HEAD because no reachable round can have unanswered ids without a guard trip (verified in Background); the value is proven by the new test on an injected early-exit shape, not by a production-reachable round.
- The negative test injects the no-trip shape by preventing dispatch (patching the batch runner or the plan) rather than by changing guard thresholds.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Which value labels a round that ends with unanswered ids without a guard trip: reuse `ROUND_NOT_COMPLETED` (no taxonomy change) or introduce a dedicated member | No recorded preference; the Issue explicitly forbids generalizing the taxonomy but does not name the value for the no-fire case | Owner decision. Recommended: reuse `ROUND_NOT_COMPLETED` (this Plan's choice), since its text and the dispatch-state partition are accurate and no member is added; override: add a dedicated member and update `_STOP_TEXT`, which contradicts the Issue's instruction and requires new docs coverage | False |
| UNK-02 | Whether activation is recorded by the guard (flag set through a `mark_fired()` call at the trip sites) or by the runner holding a local variable | No recorded preference; the Issue's Implementation Intent allows either ("stop_reason() (or fired-flag)") | Owner decision. Recommended: guard-owned flag, because the trip fact belongs to the guard and the two sites are guard scans; override: runner-local flag, which keeps `scripts/agent/tool_loop_guard.py` unchanged and drops one target row | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_loop_guard.py` | Modify | Low: one instance flag plus its reader; no caller outside the runner | 1 | High (98% single author) | not applicable (rsynced) |
| `scripts/agent/tool_runner.py` | Modify | Medium: the reason label reaches history and the persisted batch through pairing | 7 | High (95% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_runner.py` | Modify | Low: two new cases plus assertions on two existing tests | 12 | High (100% single author) | not applicable (rsynced) |

## Design
- Path A direct verification (3 rows): one new piece of state on the guard, one derived-label call site, no new module, no new import edge. `scripts/agent/tool_runner.py` keeps `ToolLoopGuard` as a `TYPE_CHECKING` import (`:73`), so no runtime dependency is added and no import-layer contract changes; `lint-imports` reports 10 contracts KEPT at HEAD.
- Ownership: the guard owns the fact that it tripped; the runner only reads it. The pairing module stays a pure consumer of the reason, which is the current contract (`pair_round_results` takes the reason as a parameter).
- Consumer scan (`rg`, Step 2): `scan_empty_result_repeat` has three readers — the two runner trip sites (in scope) and `check_empty_result_repeat` inside the guard (`:244`), which keeps its record-nothing-plus-hint behavior; `ToolLoopGuard` instances are created by `handle_llm_turn` and by tests, no other consumer reads guard state. No symbol renamed or removed.
- Predictable fallout: no docs pins; the round-completion and pairing test modules stay green without edit; no baseline rows change. `tests/agent/test_tool_loop_guard.py` is reference-only: the flag assertion is placed in `tests/agent/test_tool_runner.py` (the target row), so the Path A row count stays 3 and no test file outside the target rows changes.

## Implementation steps
1. **Phase 1: Guard state**
   - [ ] Add the round-scoped activation flag, `begin_round()`, `mark_fired()`, and `round_stop_reason()` to `ToolLoopGuard` (REQ-001; `scripts/agent/tool_loop_guard.py`).
2. **Phase 2: Derived label**
   - [ ] Call `begin_round()` at the start of `execute_all_tool_calls`, mark activation at `:206` and `:558` in the runner, and pass the derived reason to `finish()` (REQ-002; `scripts/agent/tool_runner.py`).
3. **Phase 3: Tests**
   - [ ] Add the no-guard-fired negative test, the second-round stale-flag test, and the activation assertions; keep the existing guard pins (REQ-003; REQ-004; `tests/agent/test_tool_runner.py`).
4. **Phase 4: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run the targeted pytest set in Tests and the fast validation gates for the changed files, including the mypy form named by AC-5 (REQ-003; REQ-004; REQ-005; all target files).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/test_tool_runner.py` | Unit (new negative case plus activation assertions) | `uv run pytest tests/agent/test_tool_runner.py` | No-guard-fired round yields the round-not-completed text; guard-fired rounds still yield the guard text |
| `tests/agent/test_tool_loop_guard.py` | Unit (existing pins, unchanged) | `uv run pytest tests/agent/test_tool_loop_guard.py` | Guard pins green with no edit; flag assertions are in the runner test module |
| `scripts/agent/tool_result_pairing.py` | Unit (existing pins, unchanged) | `uv run pytest tests/agent/test_tool_result_pairing.py` | Pairing pins green |
| `scripts/agent/tool_round_completion.py` | Unit (existing pins, unchanged) | `uv run pytest tests/agent/test_tool_round_completion.py` | Guard-stop and cancelled-round pins green |
| All changed files | Static checks | `uv run python tools/run_validation_gates.py` | ruff clean; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding; diff-cover reaches `--fail-under=90` on changed `scripts/` lines |

## Risks
- **Risk**: labeling a normally completed round with `ROUND_NOT_COMPLETED` when the guard did not fire could read as a false fact in the no-unanswered-id case → **Mitigation**: the value is only observable through synthesized rows, and no synthesized row exists when every id is answered (verified: `reason` is read only by pairing, `tool_round_completion.py:111-125`); the recorded decision is stated in Implementation Intent so the semantics are explicit.
- **Risk**: the flag could outlive the round that set it, because one guard serves all rounds of a turn and the empty counts reset on success, producing a stale activation fact in a later round → **Mitigation**: `begin_round()` clears the flag at the start of every `execute_all_tool_calls`; a second new test sets the flag in round 1 and shows round 2 with an injected unanswered id yields the round-not-completed text.
- **Risk**: setting the flag inside `scan_empty_result_repeat()` would break its documented record-nothing contract (`:234`) and could change the hint-ordering behavior pinned at `tests/agent/test_tool_runner.py:1176-1178` → **Mitigation**: set the flag at the trip call sites, not inside the scan; the mid-round/post-round hint-ordering pin stays green.
- **Risk**: the new negative test relies on an injected early-exit shape that production cannot reach today, so it could be read as pinning an unreachable path → **Mitigation**: the test pins the derivation rule (fact-based label), not the existence of the path; the plan states this distinction.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Guard activation flag and reader | Completed | — | 20261222-215755 |  |
| 2 | Derived reason at the runner label site | Completed | — | 20261222-215755 |  |
| 3 | Negative test plus activation assertions | Completed | — | 20261222-215755 |  |
| 4 | Deploy hand-off and targeted verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-171707_1_scripts_agent_tool_loop_guard.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-171707_2_scripts_agent_tool_runner.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-025652_mcpcallrev004_always-guard-stop-reason.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-111717
- **Evidence revision**: c41e54eacbf2affc772215d858f745ac8da3ed32
- **Related target files**: `scripts/agent/tool_loop_guard.py`, `scripts/agent/tool_runner.py`, `tests/agent/test_tool_runner.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes + Implementation Intent; trip sites verified at `scripts/agent/tool_runner.py:206` `:558`, record-nothing scan verified at `scripts/agent/tool_loop_guard.py:233-240` | `scripts/agent/tool_loop_guard.py` | Phase 1 | AC-1 | Validation plan row 1 (flag assertion placed there) | Confirmed by repository evidence |
| REQ-002 | Required Changes; label site verified at `scripts/agent/tool_runner.py:670`, consumer text at `scripts/agent/tool_result_pairing.py:21-32` | `scripts/agent/tool_runner.py` | Phase 2 | AC-2 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-003 | Constraints; guard pins verified at `tests/agent/test_tool_runner.py:1154` `:1182` and `tests/agent/test_tool_round_completion.py` rows | `tests/agent/test_tool_runner.py` | Phase 3 | AC-3 | Validation plan rows 1 and 4 | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria + Testing Expectations; negative case has no existing test (verified in Step 2), injection approach recorded in Assumptions | `tests/agent/test_tool_runner.py` | Phase 3 | AC-4 | Validation plan row 1 | Explicit in issue |
| REQ-005 | Constraints (no taxonomy change) + toolchain gates; `TYPE_CHECKING` import verified at `scripts/agent/tool_runner.py:73` | all `scripts/` target rows | Phase 1, Phase 2 | AC-5 | Validation plan row 5 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-171707 -->
