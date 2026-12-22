## Goal
Bring the two invariant sentences and the dispatched-case paragraph of `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` into agreement with the shipped cancellation behavior (toolrun001) and the stale-scan state vocabulary, and record the `ROUND_INFLIGHT` wording decision with its reach condition (REQ-001 to REQ-003; REQ-004, checker stays clean).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- UNK-01 proceeds with the Plan's recommendation: `ROUND_INFLIGHT` stays in the docs vocabulary with its reach condition stated; no `ToolCallStopReason` member is added or removed.
- Adversarial correction recorded in the Plan (Step 3a): an aborted row stays at the last state it recorded, one of `pending`, `dispatch_starting`, `dispatched`, `response_received`, because the in-flight id is registered before the audit-intent commit (`scripts/agent/tool_runner.py:157-163`). The Issue's "the row stays `dispatched`" is too narrow, so the rewrite names both stale-scan groups (`scripts/agent/workflow/tool_call_state_ops.py:133-134`).
- Docs content policy: contract statements only, no code-plumbing narration. The code comment at `scripts/agent/tool_round_completion.py:112-114` is drifted but out of scope (docs-only Plan).

## Design decisions
- The cancellation case is stated as the rule (no rows synthesized, the exception propagates unchanged); the non-`CancelledError` `BaseException` case is the stated source of `ROUND_INFLIGHT`.
- Sentence structure of the page is kept where it stays accurate; the page title, headings, and the ADR-004 link do not change.

## Alternatives considered
N/A: the owner-override route (drop the `ROUND_INFLIGHT` wording) is recorded in UNK-01 and not chosen.

## Implementation
### Target file
`docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`

### Procedure
- Rewrite the round-answers paragraph (`docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md:75`): the "one `role='tool'` row per declared call" invariant holds when the round ends normally or by a non-cancellation exception; a cancelled round (`asyncio.CancelledError`) synthesizes no rows and the exception propagates unchanged (REQ-001).
- Rewrite the `Tool Call State Recording` sentence at `:79`: an aborted call's row stays at the last state it recorded; name `pending`/`dispatch_starting` (never reached the wire, replayable `interrupted`) and `dispatched`/`response_received` (outcome unknown); keep the workflow-side attribution of `classify_stale_pending` and `build_turn_control_message` (REQ-002).
- Add one sentence recording the `ROUND_INFLIGHT` decision: the in-flight wording is reachable vocabulary, produced only when a non-`CancelledError` `BaseException` ends the round while ids that entered the dispatch path have no result (REQ-003).

### Method
- Edit in place; keep the page language and evidence style. Behavior truth to cite: `scripts/agent/tool_runner.py:674-681` (cancellation re-raised before completion), `:157-163` (state writes), `scripts/agent/tool_round_completion.py:81` `:111-121` (in-flight partition).

### Details
- The dispatched-case sentence of the same paragraph (outcome-unknown text, fail-closed precedent, ADR-004 link) stays unchanged.
- The "independent accounts of the same in-flight fact" sentence at `:79` is reworded to say the stale row and the outcome-unknown synthesized row describe the same call without implying a `pending` state.

## Compatibility considerations
N/A: docs prose only; no heading, title, or inbound link changes (`docs/00_index.md` and two pages link to this page).

## Security considerations
N/A: no code, path, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Sentence check against `tests/agent/test_tool_runner.py:1224-1251` (`test_cancellation_skips_completion_no_synthesized_rows`) and `tests/agent/test_tool_result_pairing.py:62-91` (`TestInFlightText`).
- `uv run python tools/check_docs_consistency.py --domain agent` and `uv run python tools/run_validation_gates.py` (fast mode); no pytest, no deploy.

## Completion criteria
- The page no longer claims synthesized rows on cancellation or `pending` as the aborted-row state (AC-1); both stale-scan groups are named (AC-2); the `ROUND_INFLIGHT` decision and reach condition appear and no member changes (AC-3); the agent docs checker reports "No issues found" (AC-4).

## Out of Scope
- Code, the `tool_round_completion.py:112-114` comment, `ToolCallStopReason` members, and any other docs page.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the two invariant sentences and the state vocabulary, and add the `ROUND_INFLIGHT` decision sentence | Completed | 20261222-194007 | 20261222-194035 | docs edited; checkers pass (check_docs_consistency agent: No issues; gates: no Fail) |
| 2 | Run the documentation checkers (`rules/tool-gates.md`, `tools/run_validation_gates.py`, `check_docs_consistency.py --domain agent`) | Completed | 20261222-194035 | 20261222-194035 | N/A: documentation-only change; replaced by run_validation_gates.py |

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
- **Requirement ID**: `REQ-001` (cancellation synthesizes no rows), `REQ-002` (stale-scan state names), `REQ-003` (ROUND_INFLIGHT reach decision), `REQ-004` (docs checker clean)
- **Source issue**: issues/20261221-025649_mcpcallrev001_docs-cancellation-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-105333_mcpcallrev001_docs-cancellation-drift.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-171022
- **Related target files**: `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`
