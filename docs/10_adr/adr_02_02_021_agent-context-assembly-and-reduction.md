---
title: "ADR-021: Context Assembly and Reduction"
area: governance
tags:
  - system
  - agent
  - context-budget
related:
  - agent_04_02_state-and-persistence-history-compression.md
  - agent_11_01_memory-overview-and-modes.md
  - adr_02_05_008_db-sqlite-store-separation.md
  - adr_02_02_014_agent-control-plane-responsibility-boundaries.md
  - adr_02_05_020_db-sqlite-store-recovery.md
  - governance_01_documentation-policy.md
---

# ADR-021: Context Assembly and Reduction

## Keywords

- context assembly
- context budget
- reduction order
- history compression
- tool results

## Status

Accepted

## Summary

The LLM payload is assembled for every call from an append-only conversation record, by one function that
may reduce optional content in a fixed order. Reduction changes only what is sent and never what is
stored. The pre-send budget check stays the only fail-closed point and refuses a payload that still does
not fit.

## Context

### Problem

- One in-memory list is both the stored conversation and the payload. Compression replaces the stored
  rows of the session with a summary, so the original messages are lost.
- The budget model names a reduction order, but the send point removes nothing. A payload that is over
  budget is refused even when it holds content that could be dropped or fetched again.
- History compression runs only at turn entry and only when enough messages exist, so growth inside the
  tool loop and short histories with large messages cannot be reduced.
- Tool results are limited by characters while the budget is counted in tokens.

### Constraints

- The context window is fixed per deployment, and tool definitions are a large fixed part of it.
- The LLM server reuses a cached prompt prefix. A change near the start of the payload forces the rest
  to be processed again, which can exceed the stream idle timeout.
- A tool call and its result must stay together.
- Injected memory and repository content is data, never an instruction.
- A refused or failed turn must leave the stored conversation consistent.

## Assumptions

- Target environment: a single host, a single Agent process, one LLM server with a prompt prefix cache.
- The server publishes its chat template and offers an exact tokenizer.
- Items to re-evaluate if the assumptions no longer hold: a server without prefix caching, a window large
  enough that reduction never runs, or a server that trims context itself.

## Decision

### Decision Details

1. DD-01: The conversation record is append-only with respect to reduction. Compression and reduction
   do not delete or rewrite stored messages. Explicit user operations that delete messages, and session
   retention, are not changed by this ADR.
2. DD-02: One assembly function builds the messages and tool definitions for every LLM call from the
   record, the current turn's inputs, and the budget. Apart from calling the tokenizer it has no side
   effect. Creating a summary is a separate step that runs before assembly and stores its result.
3. DD-03: The payload order is: tool definitions; system and fixed rules; mandatory Repository Context;
   one conversation summary; earlier turns; reference material for the current turn (memory, optional
   Repository Context, hints); the current user input; the current turn's tool rounds; control messages.
4. DD-04: Budget quantities are tokens. The input limit is the window minus the response reserve and the
   safety margin, and the response reserve is at least the maximum response length. The variable budget
   is the input limit minus the protected content. Character limits on history and tool results are
   retired.
5. DD-05: Reduction starts when the variable content exceeds a high watermark and continues until it is
   at or below a low watermark. Both are fractions of the variable budget, held in configuration.
6. DD-06: The reduction stages run in this order, and assembly stops at the first point at or below the
   low watermark:
   1. replace the bodies of earlier turns' tool results, oldest first, with a one-line placeholder that
      names the tool, its arguments, the original size, and how to fetch the content again;
   2. drop low-ranked memory entries;
   3. drop optional Repository Context sections;
   4. move the oldest turns into the summary;
   5. drop the oldest turns when a summary cannot be produced;
   6. replace the bodies of the current turn's older tool results with placeholders.
7. DD-07: No stage changes system rules, tool definitions, mandatory Repository Context, the current user
   input, control messages, or the latest tool round. A tool call and its result are never separated.
   The most recent earlier turns are protected by a token amount, not by a message count.
8. DD-08: The same stages apply before every LLM call, including calls inside the tool loop.
9. DD-09: A reduction is monotonic within a session: an item that was removed or replaced stays so in
   later payloads. This reduction state is stored with the session as data derived from the record.
10. DD-10: The set of tool definitions is fixed for a session and is not changed by reduction.
11. DD-11: When the variable content is above the low watermark but within the variable budget after all
    stages, the payload is sent. When it exceeds the variable budget, the budget check refuses it. The
    check itself removes nothing.
12. DD-12: There is exactly one summary. It is regenerated from the previous summary and the newly
    covered turns, uses fixed headings (goal, decisions, constraints, changed files, open items,
    failures), and its input includes tool names and arguments. Memory extraction reads the covered
    messages before they leave the payload.
13. DD-13: Each assembly reports token counts per section and the number of items removed per stage. The
    report holds no content.

### Scope

- **Target components**: the Agent turn loop, history management, memory and Repository Context
  injection, tool result handling, the context budget model and gate, and the session store
- **Target processes**: the Agent process
- **Target data**: conversation messages, the summary, and the reduction state in the session store
- **Target APIs or processing paths**: every LLM call made for a turn, `/compact`, `/context`, and
  `/session load`

### Out of Scope

- Values of the watermarks, section limits, and window size
- How tool groups are selected for a session
- The database schema of the reduction state (follows `rules/persisted-schema-change.md`)
- Long-term memory ranking and retrieval
- Retention periods of stored messages

## Rationale

### 1. Data Integrity

Keeping the record and building the payload from it lets the payload shrink without losing what was
said. Load, export, and memory extraction keep access to the originals.

### 2. Correctness and Availability

A turn should not fail while the payload still holds content that can be fetched again. Tool results are
usually the largest such content, so they are reduced before memory and Repository Context. This changes
the current order of the budget model, which names memory first and tool results last.

### 3. Performance

Watermarks and monotonic reduction change the early part of the payload rarely, so the server's prefix
cache stays useful between calls.

### 4. Auditability

One assembly function and a content-free report make it possible to say why any item was or was not sent.

## Alternatives Considered

### Alternative A: Keep Refusing Without Reduction (Status Quo)

- **Advantages:** Nothing is removed silently; no new state
- **Disadvantages:** Turns fail while reducible content exists; compression still destroys originals
- **Reason for Rejection:** Availability and data integrity
- **Reconsideration Conditions:** The window is large enough that refusal does not occur in practice

### Alternative B: Let the LLM Server Trim the Context

- **Advantages:** No agent code
- **Disadvantages:** The Agent cannot keep tool calls paired, protect mandatory content, or report what
  was removed
- **Reason for Rejection:** Violates ADR-021 DD-07 and ADR-021 DD-13
- **Reconsideration Conditions:** The server offers a structured, reportable trimming contract

### Alternative C: Reduce the In-Memory History in Place

- **Advantages:** Smaller change; no reduction state
- **Disadvantages:** Originals are lost, and several writers keep editing one list
- **Reason for Rejection:** Violates ADR-021 DD-01 and ADR-021 DD-02
- **Reconsideration Conditions:** Stored originals are no longer wanted

## Consequences

### Positive Consequences

- Original messages survive compression.
- Long tool loops and large tool results no longer fail while content can still be reduced.
- The payload order and the reason for every omission are defined in one place.

### Negative Consequences

- The model may act on a summary or a placeholder instead of the original text, and may call a tool again.
- The session store grows, because compressed messages are kept.
- The session store needs new data for the summary coverage and the reduction state.
- Documents and tests that describe in-place compression and the current reduction order must change.

## Invariants

- INV-01: No reduction or compression deletes or changes a stored message.
- INV-02: Every assembled payload keeps each tool call together with its result and follows the order in
  ADR-021 DD-03.
- INV-03: No stage removes content protected by ADR-021 DD-07.
- INV-04: A payload whose protected content fits the input limit is not refused because of content that a
  stage could remove.
- INV-05: The same record, inputs, budget, and tokenizer give the same payload.
- INV-06: The budget check removes nothing and refuses a payload that does not fit.

## Verification

### Automated Tests

| Test | Verifies | Type | Blocking | Implementation |
| --- | --- | --- | --- | --- |
| Stored messages are unchanged after compression and reduction | INV-01 | Unit | No | `tests/agent/test_regression_history_compress_reload.py::test_compression_keeps_every_row_and_reload_gives_the_same_payload`, `tests/agent/test_history_compression_consistency.py::test_compact_appends_the_summary_and_keeps_every_row` |
| Order and call/result pairing hold after each stage | INV-02 | Unit | No | `tests/agent/test_context_assembly.py`: `test_payload_follows_the_decision_order`, `test_every_reduction_keeps_calls_with_their_results` |
| Protected content survives every stage | INV-03 | Unit | No | `tests/agent/test_context_assembly.py`: `test_every_reduction_keeps_calls_with_their_results`, `test_recent_turns_within_the_protected_tokens_are_kept`, `test_tool_definitions_are_never_reduced` |
| A tool loop with large results completes within the budget | INV-04 | Unit | No | `tests/agent/test_context_assembly.py`: `test_current_older_results_are_replaced_and_latest_round_is_kept` |
| Repeated assembly gives the same payload | INV-05 | Unit | No | `tests/agent/test_context_assembly.py`: `test_reduction_is_monotonic_and_deterministic` |
| An oversized protected payload is refused and nothing is removed by the check | INV-06 | Unit | No | `tests/agent/test_context_assembly.py`: `test_over_budget_payload_is_returned_for_the_gate_to_refuse`; `tests/agent/test_llm_turn_runner.py`: `test_irreducible_overflow_with_both_injected_blocks_fails_closed_before_the_client` |

### Startup Validation

The existing checks apply: an unusable tokenizer or chat template, and a window above the server's
context size, abort startup. A low watermark that is not below the high watermark aborts startup.

### Deployment Validation

The reduction state is stored as `system` rows of the existing message table, so no schema version change
accompanies it. A host configuration that still sets a retired key aborts startup.

### Runtime Monitoring

- Metrics: token counts per section and items removed per stage (ADR-021 DD-13)
- Logs: a warning when the server's reported prompt token count differs from the assembled count by more
  than the safety margin

### Manual Review

Review any new code path that edits the conversation list or builds an LLM payload outside the assembly
function.

## Implementation Notes

`assemble_context()` is the assembly function and `agent/context_payload.py` its caller, which runs the
summary step and stores the state. The state is appended as `system` rows (summary row and state row);
the latest of each wins. No Repository Context section is marked mandatory, so every selected section is
optional in stage 3. `/clear` records how many stored rows it hid so that the covered row count stays
valid on load; content hidden that way before a summary covered it is not summarized.

## Known Deviations

Not applicable

## Review Triggers

- The window grows enough that reduction no longer runs in normal use.
- The model or server changes in a way that removes prompt prefix caching.
- Repeated tool calls caused by placeholders are observed.
- The deployment moves to more than one Agent process per session.

## Approval

### Required Reviewers

- Architecture Owner
- Affected Component Owner

### Approval Record

- **Approved By**: Task-level approval decision (repository owner; individual reviewer names are not recorded)
- **Approval Date**: 2026-12-24
- **Approval Reference**: Maintainer statement, session of 2026-12-24 (instruction to set ADR-021 to
  Accepted and register it; `docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance
  Evidence Standard)
- **Current Decision Approval (2026-12-24)**: Decision Details ADR-021 DD-01 to ADR-021 DD-13 and INV-01 to INV-06 as
  recorded above. Approval of the decision does not approve a database schema change or a release.
- **Current Decision Approval (pending)**: ADR-021 INV-07 states that injected memory and the other ephemeral system rows of a turn are never persisted to the stored messages and are not restored by a session load, as the code already behaves; the change awaits maintainer approval, the approver, date, and scope are not recorded, and it is tracked by AAL-059.
- **Current Decision Approval (pending)**: ADR-021 INV-08 states that a session restore changes no stored row and writes nothing to the database, that a row synthesized to pair an interrupted tool call exists only in memory, and that the same stored rows always rebuild the same history, as the code already behaves; the change awaits maintainer approval, the approver, date, and scope are not recorded, and it is tracked by AAL-060.
- **Current Decision Approval (pending)**: ADR-021 INV-09 states that injected memory, repository content, and the conversation summary are treated as data and never as instruction, and are sent framed so that they can be told apart from system instructions; it extends the existing Constraint on memory and repository content to the conversation summary; the change awaits maintainer approval, the approver, date, and scope are not recorded, and it is tracked by AAL-061.
- **Current Decision Approval (pending)**: ADR-021 INV-10 states that the compensation of a refused or failed turn removes only the rows that the turn appended, including the reduction rows appended during that turn, and restores the stored history and the reduction state to the turn start; that a turn that ran a side-effecting tool is kept as the record of that effect; that this compensation is neither a reduction nor a compression and is outside ADR-021 DD-01 and INV-01; and that the monotonicity of DD-09 does not extend to a reduction made inside a turn that was rolled back, as the code already behaves; the change awaits maintainer approval, the approver, date, and scope are not recorded, and it is tracked by AAL-063.
- **Current Decision Approval (pending)**: ADR-021 Decision Detail 6 item 5 states that the oldest turns are dropped without a summary when a summary cannot be produced, until the payload is at or below the low watermark, and, after a summary was produced for the call, only as far as the payload needs to fit the input limit; the second case is the one point where assembly stops above the low watermark, as the code already behaves; the change awaits maintainer approval, the approver, date, and scope are not recorded, and it is tracked by AAL-064.

## Related ADRs

- ADR-008: Separation and Lifecycle Policy for the SQLite Stores
- ADR-014: Responsibility Boundaries of the Agent Control Plane
- ADR-020: Recovery and Schema-Mismatch Policy for the SQLite Stores

## Implementation References

- `scripts/agent/context_assembly.py` — assembly function and reduction stages
- `scripts/agent/context_payload.py` — summary step, state storage, `/compact`
- `scripts/agent/reduction_state.py` — reduction state and its stored rows
- `scripts/agent/history.py` — conversation summary
- `scripts/agent/history_selection_policy.py` — turn units and the protected tail
- `scripts/agent/context_budget.py` — reduction order and protected set
- `scripts/agent/context_budget_gate.py` — the pre-send check
- `scripts/agent/tool_runner.py` — tool result limits
- `scripts/shared/chat_template.py` — request rendering for the token count

## Completion Checklist

- [x] Approval recorded (task-level approval decision)
- [x] Invariant tests implemented and cited in Verification
- [x] Documents that describe compression and the reduction order updated
