## Goal
- Bring the tool-execution contract statements in `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` into agreement with the shipped cancellation behavior (the toolrun001 decision) and the dispatch-stage state vocabulary, and record the decision on `ToolCallStopReason.ROUND_INFLIGHT` wording.

## Priority
Medium

## Scope
- **In-Scope**: the two invariant-sentence rewrites and the dispatched-case paragraph in `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`; the recorded keep-or-remove decision on `ROUND_INFLIGHT` wording, stated as reachable vocabulary with its reach condition.
- **Out-of-Scope**: the cancellation semantics themselves (settled by toolrun001); `classify_stale_pending` / `build_turn_control_message` (workflow-owned); adding or removing `ToolCallStopReason` members; the misleading code comment at `scripts/agent/tool_round_completion.py:112-114` ("A cancelled round answers in-flight ids") — after toolrun001 that branch runs only for non-`CancelledError` `BaseException`, so the comment itself is drifted, but the Issue constrains this change to docs; a direct test for `_synthesize_cancelled_rows`'s dispatched partition.
- **Dependencies**: toolrun001 (landed, commit `24dac993a`) — the behavior the docs must catch up to; inflightcancel001 (landed) — the dispatched-case wording origin. No open Plan or Issue dependency.

## Background
Verified at current source (Step 2):
- The two drifted claims are at `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md:75` ("when `execute_all_tool_calls()` ends, normally or by raising, history and the saved batch hold exactly one `role='tool'` row per declared call") and `:79` ("A call aborted by a `BaseException` (e.g. cancellation) never reaches the finalize step, so its row stays `pending`") (checked in Step 2).
- `scripts/agent/tool_runner.py:674-681` (shifted from `:662-666` by 9ab9323f4): `except asyncio.CancelledError: raise` precedes `except BaseException:`, whose handler calls `finish(ToolCallStopReason.ROUND_NOT_COMPLETED)`; cancellation therefore never runs completion, so no rows are synthesized. Pinned by `tests/agent/test_tool_runner.py:1224` `test_cancellation_skips_completion_no_synthesized_rows`, asserting `save_phase_grouped.assert_not_called()` at `:1251` (checked in Step 2).
- State vocabulary (adversarial correction, Step 3a): `_recorded_call` records `pending`, adds the id to `dispatched`, commits the audit intent, then writes `dispatch_starting` and `dispatched` before the transport await (`scripts/agent/tool_runner.py:157-163`, shifted by 9ab9323f4 and the audit-intent gate), and a propagating `BaseException` "leaves the row wherever dispatch stopped" (`:150-152`). An aborted row therefore stays in any of the four stale-scan states, not only `dispatched`: `scripts/agent/workflow/tool_call_state_ops.py:133-134` splits them into `_STALE_REPLAYABLE_STATES = ("pending", "dispatch_starting")` (never reached the wire, classified `interrupted`) and `_STALE_OUTCOME_UNKNOWN_STATES = ("dispatched", "response_received")` (classified `outcome_unknown`). The Issue's claim that the row is `dispatched` is too narrow (checked in Step 3a).
- `ROUND_INFLIGHT` reach: produced only by the non-`CancelledError` `BaseException` route (`tool_runner.py:676-681` → `tool_round_completion.py:111-121` → the dispatched partition at `:81`); e.g. `KeyboardInterrupt` mid-gather. Adversarial correction to the Issue's wording: the handler is a production-reachable route (not "no executed production path reaches it"), it is simply not the cancellation route. The Issue's test citation `tests/agent/test_tool_round_completion.py` does not reference `ROUND_INFLIGHT` (file exists, zero references); the actual unit-level pins are `tests/agent/test_tool_result_pairing.py:62` `:81` `:89` (`TestInFlightText`) (checked in Step 2).
- `uv run python tools/check_docs_consistency.py --domain agent` reports "No issues found" with the drift present, as the Issue claims (run in Step 2).

## Problem
Operators modeling tool-round failure from the docs expect a synthesized answer row for every declared call and a `pending` stale row; the shipped behavior is "no rows synthesized on cancellation" and "row stays in a dispatch-stage state". The docs also tie the workflow-side surfacing route to the wrong state name. One vocabulary member's reach condition as stated in the docs (any raising round) no longer matches the code.

## Reason for Change
toolrun001 deliberately changed the behavior and pinned it in tests; the docs page describing the same contract was not updated, and `check_docs_consistency` cannot see this class of claim drift.

## Implementation Intent
Rewrite the two sentences of `agent_06_01`: a cancelled round synthesizes no rows (toolrun001's decision) and the exception propagates unchanged; an aborted call's row stays at the last state it recorded (`pending`/`dispatch_starting`, classified replayable `interrupted`, or `dispatched`/`response_received`, classified `outcome_unknown`) and is surfaced only workflow-side. Recorded decision on `ROUND_INFLIGHT` (recommendation; owner may override): keep the wording as reachable vocabulary and state its reach condition exactly as the code produces it — a non-`CancelledError` `BaseException` ending the gather with in-flight ids; stop-reason members are not added or removed. The reach condition names the in-flight set as the code builds it: an id enters `dispatched_ids` when its pending row is recorded, before the audit-intent commit, so the outcome-unknown text covers every call that entered the dispatch path without a result.

## Requirements
- `REQ-001`: The two invariant sentences state the shipped behavior: no synthesized rows on cancellation, exception propagates unchanged.
- `REQ-002`: The dispatched-case paragraph names the actual stale-scan states instead of a bare `pending` (`pending`/`dispatch_starting` replayable, `dispatched`/`response_received` outcome-unknown), and keeps the workflow-side attribution of `classify_stale_pending` / `build_turn_control_message`.
- `REQ-003`: The `ROUND_INFLIGHT` wording decision is recorded; if kept, its reach condition is cited exactly as the code produces it.
- `REQ-004`: `uv run python tools/check_docs_consistency.py --domain agent` stays clean; docs content policy holds (contract statements, no code plumbing narration).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` | Modify: rewrite the two drifted invariant sentences (`:75` `:79`) and the dispatched-case paragraph; add the recorded `ROUND_INFLIGHT` decision sentence with its reach condition | REQ-001; REQ-002; REQ-003; the claims are contradicted by the shipped behavior | REQ-001; REQ-002; REQ-003 | `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md:75` `:79`; behavior truth `scripts/agent/tool_runner.py:674-681` `:157-163`, `scripts/agent/workflow/tool_call_state_ops.py:133-134` (checked in Step 2) | `tests/agent/test_tool_runner.py:1224-1251`; `tests/agent/test_tool_result_pairing.py:62-91` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/tool_runner.py` | Behavior source of truth: the cancellation-before-completion order (`:662-666`) and the pre-transport state writes (`:159-160`); not modified | REQ-001; REQ-002 |
| `scripts/agent/tool_round_completion.py` | Behavior source of truth: the dispatched partition (`:81`) and the `ROUND_NOT_COMPLETED` completion branch (`:111-121`); its `:112-114` comment is drifted but out of scope; not modified | REQ-003 |
| `scripts/agent/workflow/tool_call_state_ops.py` | The stale-state vocabulary to cite (`:134`); not modified | REQ-002 |
| `tests/agent/test_tool_runner.py` | The pinned cancellation behavior (`:1224-1251`) the rewritten docs must agree with; not modified | REQ-001 |
| `tests/agent/test_tool_result_pairing.py` | The actual unit-level `ROUND_INFLIGHT` pins (`:62` `:81` `:89`); not modified | REQ-003 |

## Acceptance Criteria
- AC-1 (REQ-001): `agent_06_01` no longer claims synthesized rows on cancellation or `pending` as the aborted-row state.
- AC-2 (REQ-002): The dispatched-case paragraph names the four stale-scan states and their two classifications.
- AC-3 (REQ-003): The recorded `ROUND_INFLIGHT` decision and reach condition appear in the page; no stop-reason member is added or removed.
- AC-4 (REQ-004): `uv run python tools/check_docs_consistency.py --domain agent` reports "No issues found" after the change.

## Tests
- No pytest: no behavior change (the Issue's Testing Expectations). Agreement is verified against the pinned tests named in the target row by docs review.
- REQ-004: `uv run python tools/check_docs_consistency.py --domain agent` plus the fast validation gates for the changed file.
- Diff-cover baseline (Path A, Step 5): no target row changes a `scripts/` Python file, so diff-cover does not apply to this change; the `--fail-under=90` convention stays recorded for any future code row.

## Documentation Impact
This is the documentation change itself: `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` per `docs/00_index.md`'s task-scope mapping (tool-execution contract page). No other doc states the same two invariants; the ADR-004 citation inside the page is a link, not a claim, and stays.

## Assumptions
- Docs content policy applies to the rewrite: contract statements only, no code-plumbing narration (the Issue's Constraint).
- The rewrite states the cancellation case as the rule and the `BaseException` non-cancellation case as the exception that produces `ROUND_INFLIGHT`; the existing sentence structure is preserved where it remains accurate.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `ROUND_INFLIGHT` stays in the docs vocabulary (the Issue's `Needs confirmation`, owner decision) | None remaining — reach route and pins verified in Step 2 | Owner decision. Recommended: keep with the reach condition stated (the code still produces it through the non-`CancelledError` `BaseException` route); removal is the owner override, limited to the wording because members are out of scope | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` | Modify | Low: docs prose only; no code consumer | 6 | High (100% single author) | not applicable (rsynced) |

## Design
- Path A: one docs file, no code change, no interface or schema change. No consumer scan: no symbol is removed or renamed in code; the code files cited in the plan are evidence-only reference rows.
- Predictable fallout: the docs-quality gates (`check_docs_consistency.py --domain agent`, pre-commit document-quality check) can see path and reference drift but not claim drift — which is why this Issue exists — so the rewrite's correctness rests on AC-1/AC-2/AC-3 sentence-level agreement with the pinned behavior, not on the tool.
- Cross-references: `docs/00_index.md` and two other docs pages link to this page (`rg` in Step 3); the rewrite does not change the page title, headings, or the ADR-004 link, so inbound links stay valid.

## Implementation steps
1. **Phase 1: Docs rewrite**
   - [ ] Rewrite the two invariant sentences (`:75` `:79`) to the shipped behavior and name the dispatch-stage states in the dispatched-case paragraph (REQ-001; REQ-002; `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`).
   - [ ] Add the recorded `ROUND_INFLIGHT` decision sentence with its reach condition (REQ-003; same file).
2. **Phase 2: Verification**
   - [ ] Run `uv run python tools/check_docs_consistency.py --domain agent` and the fast validation gates for the changed file; no deploy step (no `scripts/` or `config/` change) (REQ-004).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` | Docs review against pinned behavior | sentence check against `tests/agent/test_tool_runner.py:1224-1251` and `tests/agent/test_tool_result_pairing.py:62-91` | The page states no-rows-on-cancellation, dispatch-stage states, and the recorded `ROUND_INFLIGHT` decision |
| Changed file | Static checks | `uv run python tools/check_docs_consistency.py --domain agent` and `uv run python tools/run_validation_gates.py` | Clean, no new finding |

## Risks
- **Risk**: the rewrite's claim-level correctness is invisible to the automated docs checker, so a future behavior change can re-introduce drift the same way → **Mitigation**: the rewritten sentences cite the condition as the code produces it (propagation-before-completion, dispatch-stage states), which a code change would have to contradict explicitly; the pinned tests named in the target row are the agreement anchor.
- **Risk**: the drifted code comment at `tool_round_completion.py:112-114` ("A cancelled round") remains after the docs fix, so a reader comparing docs and code sees the docs correct and the comment wrong → **Mitigation**: recorded here as an adjacent finding; fixing it requires a separate code change outside this Issue's constraint.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Docs rewrite (sentences, states, decision record) | Completed | — | 20261222-194040 |  |
| 2 | Docs consistency and validation gates | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-171022_1_docs_23_agent_agent_06_01_tool-execution-and-approval-execution.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-025649_mcpcallrev001_docs-cancellation-drift.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-105333
- **Evidence revision**: c41e54eacbf2affc772215d858f745ac8da3ed32
- **Related target files**: `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; drifted sentence verified at `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md:75`, behavior at `scripts/agent/tool_runner.py:674-681`, pin at `tests/agent/test_tool_runner.py:1224-1251` | `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` | Phase 1 | AC-1 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-002 | Required Changes; `pending` claim at `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md:79`, actual states at `scripts/agent/tool_runner.py:157-163` and `scripts/agent/workflow/tool_call_state_ops.py:133-134` | `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` | Phase 1 | AC-2 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-003 | Required Changes + Unresolved Questions; reach route `scripts/agent/tool_round_completion.py:81` `:111-121`; pins corrected to `tests/agent/test_tool_result_pairing.py:62-91` (the Issue cited `tests/agent/test_tool_round_completion.py`, which has no reference) | `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` | Phase 1 | AC-3 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-004 | Constraints + Testing Expectations; checker verified clean at HEAD in Step 2 | `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` | Phase 2 | AC-4 | Validation plan row 2 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-171022 -->
