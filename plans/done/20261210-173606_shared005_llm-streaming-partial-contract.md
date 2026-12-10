## Goal
- State the caller-visible contract of `LLMClient.stream()` for every exit as a short, testable guarantee, remove the reconnect-derived value and the parameter that no caller uses, and add the tests that pin each exit.

## Priority
Medium

## Scope
- **In-Scope**:
  - The recorded guarantee of each exit: normal completion, completion after a reconnect, retry exhaustion with and without partial text, a non-retryable kind with partial text, and cancellation.
  - Removal of the fifth tuple element of `LlmReconnectHandler.stream()` and of its unused `stat_parse_errors_ref` parameter, with the pins that assert them updated in the same change.
  - The exit-by-exit tests, including cancellation, placed in a contract module that carries the requirement citation.
  - The written findings for the LLM client design document's owner.
- **Out-of-Scope**: the SSE parser, the heartbeat and malformed-frame retry policy, the `LLMErrorKind` vocabulary, the agent-side counter, diagnostics persistence, the REPL warning, editing the design Markdown owned by SHARED-C03, any generated reference block, and changing the retry rule for a stream that already produced partial output.
- **Dependencies**: depends on SHARED-C03, which owns the LLM client design document this Plan's findings feed and whose error taxonomy must be settled first; that Issue is already processed. SHARED-C06 runs after this Plan.
  - **Depends on**: `plans/20261210-154151_shared003_concurrency-health-error-contract.md` | phase all | already complete; it owns the design page that receives this Plan's caller-visible guarantees, so the handoff target is fixed before this Plan's findings are written.

## Background
The streaming client has one return channel for a completed answer and one exception channel for failure, plus a reconnect-derived integer that no caller reads. Its name, `partial_completions`, suggests partial output while its computation counts reconnects of a call that finished with content. The guarantees for the other exits are implicit and partly untested, so a maintainer cannot tell what partial output survives, who owns it, and whether it may be shown or retried. The agent already relies on this contract operationally: it warns, stores diagnostics, and reports `ctx.stats.stat_partial_completions`.

Prior art: SHARED-C01's completed plan moved the counter to `ctx.stats` and removed the client's unused counter attribute, and explicitly kept the streaming logic and `LLMTransportError` out of scope, so the fifth value and the exit contract remain open.

## Problem
The contract is stated nowhere in a form a caller can read, one return value is dead and misnamed, one parameter is declared and never read, and no test covers cancellation. The mismatch between a name and its computation, and the absence of a cancellation test, can mislead a future change into reporting diagnostic text as an answer or into silently dropping partial output.

## Reason for Change
The contract is relied on by the agent's warning, diagnostics, and audit paths, so the ambiguity is an operational risk, not only a style one. Cancellation is the one exit with no evidence at all, and the dead value and dead parameter are the two places a future change is most likely to read incorrectly. Timing is not critical, hence Medium.

## Implementation Intent
Record each exit's guarantee from the code and the existing tests, add the tests that pin the guarantees no test asserts today, then remove the dead value and the dead parameter in the same change as their pins. Do not change the retry rule, the SSE parsing, the error kinds, or the fields of `LLMTransportError`; do not decide the cancellation design question, pin only what the code does today.

## Requirements
- `REQ-001`: State the guarantee of each exit — normal completion, completion after a reconnect, retry exhaustion, cancellation, malformed stream — and verify each with a test.
- `REQ-002`: Make ownership explicit: a completed answer is the `LLMResponse` only; partial output exists only on `LLMTransportError.partial_text` and is diagnostic, never a completed answer and never appended to history.
- `REQ-003`: Remove the fifth reconnect-derived return value, because the qualified usage search found no consumer, and update the pins that assert it in the same change.
- `REQ-004`: Remove the unused `stat_parse_errors_ref` parameter of `LlmReconnectHandler.stream()` after the full search; keep the separate parameter of `LlmSseStreamHandler.stream_once()`.
- `REQ-005`: Preserve the rule that a stream which already produced partial output is not reconnected, and settle the `has_partial` reduction with a test that fails an attempt after content arrived.
- `REQ-006`: Keep `ctx.stats.stat_partial_completions` as the single agent-side counter; add no counter on the client.
- `REQ-007`: Pin cancellation as the code behaves today, without changing it; the decision to preserve partial text on cancellation is not taken here.
- `REQ-008`: Place the normative exit-contract tests in a contract test module that carries the requirement citation, per `docs/00_governance/governance_01_documentation-policy.md` Test Taxonomy; leave the existing modules in their current classification.
- `REQ-009`: Supply the caller-visible guarantees to the owner of the LLM client design document as a written finding, and report the sentence that the removal makes obsolete; do not edit that document.
- `REQ-010`: Run the validation set the issue names, report exact results, and report any check that could not run.

## Implementation Target Files
**Freeze status**: Frozen (set to `Frozen` only once `issue-to-plan` Step 8's Implementation Target Files Validation passes — see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/llm_reconnect.py` | modify | Remove the fifth tuple element and the unused `stat_parse_errors_ref` parameter, update the return-shape docstring, and state the caller-visible guarantee of each exit in the module docstring | `REQ-001`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-008`; AC-01, AC-03, AC-04 | `scripts/shared/llm_reconnect.py:82`, `scripts/shared/llm_reconnect.py:84`, `scripts/shared/llm_reconnect.py:148`, `scripts/shared/llm_reconnect.py:154`, `scripts/shared/llm_reconnect.py:52-63`, `scripts/shared/llm_reconnect.py:138-139`; qualified consumer scan at HEAD `7e51d963b` (candidates only) | `tests/shared/test_llm_reconnect.py`, `tests/shared/test_llm_stream_exit_contract.py` | Verified |
| `scripts/shared/llm_client.py` | modify | Unpack four values instead of five, and state in the docstring that the client returns only the completed answer, that partial output reaches the caller only through the exception, and that its counters are statistics | `REQ-002`, `REQ-003`, `REQ-006`; AC-01, AC-02, AC-04 | `scripts/shared/llm_client.py:78-81`, `scripts/shared/llm_client.py:118-123`, `scripts/shared/llm_client.py:140-143`, `scripts/shared/llm_client.py:144-146` | `tests/shared/test_llm_stream_exit_contract.py`, `tests/agent/test_llm_client.py` | Verified |
| `tests/shared/test_llm_reconnect.py` | modify | Update the three pins that unpack the fifth element, and add the pin that fails an attempt after content arrived so the `has_partial` reduction is asserted rather than inferred | `REQ-003`, `REQ-005`; AC-03, AC-05 | `tests/shared/test_llm_reconnect.py:191`, `tests/shared/test_llm_reconnect.py:198`, `tests/shared/test_llm_reconnect.py:424`, `tests/shared/test_llm_reconnect.py:431`, `tests/shared/test_llm_reconnect.py:643`, `tests/shared/test_llm_reconnect.py:647`, `tests/shared/test_llm_reconnect.py:123-131`; `tools/test_taxonomy_baseline.txt:199` | `tests/shared/test_llm_reconnect.py` | Verified |
| `tests/shared/test_llm_stream_exit_contract.py` | create | The contract module that states each exit's guarantee as an assertion, one case per exit, including cancellation at the handler level and at the client level, with the requirement citation the taxonomy rule requires | `REQ-001`, `REQ-002`, `REQ-007`, `REQ-008`; AC-01, AC-02, AC-05 | `docs/00_governance/governance_01_documentation-policy.md:142-151`, `tests/shared/test_error_codes.py:1-8` (the existing contract-module pattern), `tests/shared/test_llm_sse_stream.py:336`, `tests/shared/test_llm_sse_stream.py:358`, `tests/agent/test_llm_client.py:400` (the exits already pinned today; cancellation is pinned by nothing) | `tests/shared/test_llm_stream_exit_contract.py` | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/llm_exceptions.py` | The carrier of `partial_text` and the `LLMErrorKind` vocabulary; the issue names it as a target area, but nothing in it requires modification, so it is read-only here | `REQ-002`, `REQ-009` |
| `scripts/shared/llm_types.py` | `LLMResponse` is the only carrier of a completed answer; no field changes are required | `REQ-002` |
| `scripts/shared/llm_sse_stream.py` | Read-only per the issue: it sets `partial_text` when content arrived before the failure, and its own `stat_parse_errors_ref` parameter stays because tests pass it | `REQ-001`, `REQ-004` |
| `scripts/agent/llm_turn_runner.py` | The agent-side error path: diagnostics, the single counter, and the rule that partial text is never appended to history | `REQ-002`, `REQ-006` |
| `scripts/agent/orchestrator.py` | The turn-end audit field is derived from `partial_text` through `getattr` on any exception, so a cancelled turn reports none | `REQ-001`, `REQ-007` |
| `scripts/agent/context.py` | Defines `RuntimeStats.stat_partial_completions`, the single agent-side counter | `REQ-006` |
| `tests/agent/test_llm_partial_completion.py` | Pins the history invariant, the diagnostic channels, and the counter increment; behavior-confirming, so it is not modified | `REQ-002` |
| `tests/agent/test_llm_client.py` | Holds the existing client-level `LLMClient.stream()` pins, including the no-reconnect-on-partial rule and the instance counters; the new contract module carries the normative assertions instead, so this file is not modified | `REQ-001`, `REQ-008` |
| `tests/shared/test_llm_client_characterization.py` | The issue names it as an exit-test target; it contains only URL-builder tests, so no change is required, and its characterization classification must not be mixed with contract assertions | `REQ-008` |
| `tests/shared/test_llm_sse_stream.py` | Pins the malformed-stream exit and the parse-error accumulation through the reference; no change is required | `REQ-001`, `REQ-004` |
| `docs/00_governance/governance_01_documentation-policy.md` | The Test Taxonomy rule the new contract module must satisfy, including the requirement citation form | `REQ-008` |
| `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md` | Read-only, owned by SHARED-C03: it states the statistics behavior that the removal makes obsolete, which is the finding its owner receives | `REQ-009` |

## Acceptance Criteria
- `AC-01`: Each exit (normal, reconnect then success, exhaustion, cancellation, malformed stream) has a stated guarantee verified by a test, and the stated guarantee matches the code (REQ-001, REQ-002, REQ-007).
- `AC-02`: Ownership of partial output is explicit: it exists only on `LLMTransportError.partial_text`, is diagnostic, and is never returned or appended as a completed answer (REQ-002, REQ-006).
- `AC-03`: The fifth return value is removed with its pins updated, and the removal is supported by the recorded no-consumer evidence; the retained alternative is reported as a decision, not left implicit (REQ-003).
- `AC-04`: The unused parameter is removed only for `LlmReconnectHandler.stream()`, and the `stream_once()` parameter is untouched (REQ-004).
- `AC-05`: The documented behavior is checked against the approved ADRs and the tests; the ADR check found no conflict, and the two claims that do not hold as the issue states them are reported rather than silently resolved (REQ-008, REQ-009).
- `AC-06`: No unrelated file, test module, or generated block is hand-edited; the reference table shows no drift at HEAD (REQ-008, REQ-009).
- `AC-07`: Every original requirement claim is reported, including the two corrections in `Design`, and the implementation is compared with the approved architecture with discrepancies reported (REQ-001, REQ-009, REQ-010).

## Tests
- One case per exit in `tests/shared/test_llm_stream_exit_contract.py` (REQ-001, REQ-007, REQ-008): normal completion, completion after a reconnect, exhaustion without partial text, exhaustion with partial text, a non-retryable kind with partial text, and cancellation during a stream at both the handler and the client level.
- The existing pins in `tests/shared/test_llm_reconnect.py` are updated to the four-element tuple, and the new pin there fails an attempt after content arrived, which settles the `has_partial` reduction (REQ-003, REQ-005).
- The client-level pins that already exist in `tests/agent/test_llm_client.py` must keep passing unchanged; the new module adds the cancellation case for the client path only (REQ-001, REQ-006).
- Run `uv run pytest tests/shared tests/agent/test_llm_client.py tests/agent/test_llm_partial_completion.py tests/agent/test_orchestrator.py -q`, then `uv run ruff check`, `uv run ruff format --check`, `uv run mypy` for the touched files, and `uv run python tools/run_validation_gates.py` (REQ-010). The issue's command omits `tests/agent/test_llm_client.py`, which is the file that pins the client channel, so it is added to the run.

## Documentation Impact
N/A: no documentation file is modified by this Plan. The design page named by `docs/00_index.md`'s Domain specs mapping for the shared layer (`docs/40_shared/shared_00_document-guide.md` and the LLM client page it indexes) is owned by SHARED-C03, so this Plan supplies the findings only; the finding is recorded in `Design` and is not written into a documentation row here.

## Assumptions
- The value's removal is allowed by the issue's own condition: the usage search covers `scripts/`, `tests/` and `tools/`, and no consumer outside the three pins exists at HEAD.
- A test module in `tools/test_taxonomy_baseline.txt` stays in the baseline while it is unclassified; classifying it would force the baseline to shrink, so the plan does not classify the existing modules.
- Cancellation is treated as an exit whose guarantee is "no survival guarantee" today; the plan assumes the owner accepts that statement rather than changing the behavior.
- No ADR covers the streaming exit contract, so the ADR check reports no conflict rather than an amendment.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether partial text should survive cancellation. `asyncio.CancelledError` is not an `LLMTransportError`, no module under `scripts/shared/llm_*.py` handles it, and no test covers it, so a cancelled turn reports no partial text through the audit path | A design decision by the owner of the streaming contract | Recommended option: state the guarantee as "no survival guarantee on cancellation" and pin that, without implementing preservation; the plan is document-only and the code change stays a pin. Owner decision requested, non-blocking for this Plan | False |
| UNK-02 | Whether the fifth value has a consumer outside `scripts/` and `tests/` | None remains. The full search at HEAD `7e51d963b` (`scripts/`, `tests/`, `tools/`, `deploy/`) found the three pins and no other reader; `tools/` reports nothing | Resolved by the recorded scan in `Design`; the scan tool states candidates only, so the removal stays a decision supported by that evidence | False |
| UNK-03 | Whether the `has_partial` reduction to `bool(e.partial_text)` is intended or a latent defect | A test that fails an attempt after content arrived through the loop, rather than through the helper | Resolved by the new pin in `tests/shared/test_llm_reconnect.py`. Reading: the guard behaves as intended because the loop assigns the outer lists only on success; the arguments and the two `clear()` calls are dead, and no change is made to them because the retry rule is out of scope | False |
| UNK-04 | The issue names `tests/shared/test_llm_client_characterization.py` as the exit-test target, but that module carries only URL-builder tests and is classified `characterization`, while the client-level `LLMClient.stream()` pins live in `tests/agent/test_llm_client.py` | None; both files read at HEAD | Recommended option: add the normative exit assertions in the new contract module and leave both existing modules unchanged, per the taxonomy rule | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/llm_reconnect.py` | Modify | Medium (grimp fan-in 1, fan-out 6: `scripts/shared/llm_client.py` is its only production owner; `tools/scan_blast_radius.py` counts 1 test module, and the change is inside one method) | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/shared/llm_client.py` | Modify | High (grimp fan-in 7 owner modules across `agent` and `rag`, fan-out 5; `tools/scan_blast_radius.py` counts 3 test modules. The change is the unpacking shape inside one method, so the risk is the pins, not the callers) | 0 | High (88% single author) | not applicable (rsynced) |
| `tests/shared/test_llm_reconnect.py` | Modify | Low (test row; fan-in 0) | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_llm_stream_exit_contract.py` | Create | Low (test row; fan-in 0, nothing imports a test module) | N/A (new) | N/A (new) | not applicable (rsynced) |

- **Step 3a citation verification (20261211).** `uv run python tools/check_plan_citations.py` resolves every cited `path:LINE` in this Plan (exit 0). Freshness: `git diff --name-only 80ebedbe3..21ba64110` over the four target files and over `scripts/shared/llm_sse_stream.py`, `scripts/shared/llm_exceptions.py`, `scripts/agent/orchestrator.py`, `scripts/agent/llm_turn_runner.py`, `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md` and `tools/test_taxonomy_baseline.txt` is empty, so every cited line position still resolves at the current HEAD. Re-verified at HEAD: `stat_parse_errors_ref` is declared at `scripts/shared/llm_reconnect.py:82` and appears nowhere else in the file, and `vulture --min-confidence 80` reports it as unused with 100% confidence; the fifth value is computed at `:148` and returned at `:154`; the lists are cleared at `:138-139`; the retry rule is `should_retry = not has_partial and effective_retryable` at `:62`; `scripts/shared/llm_client.py` unpacks five values at `:118-123` and accumulates only the three statistics at `:140-143`; the sizes are 5348 B and 5771 B as recorded. The three tuple pins are at `tests/shared/test_llm_reconnect.py:191`/`:198`, `:424`/`:431` and `:643`/`:647`, and the `has_partial`-blocks-retry pin is at `:123-131`. Six further four-element unpackings with `_` placeholders at `:226`, `:325`, `:352`, `:382`, `:599` and `:714` must change shape in the same commit: the Plan's "three pins" names the assertions, but every unpacking of the handler's return must match the new four-element tuple or the test fails with a `ValueError` before any assertion runs. The independent consumer search over `scripts/`, `tests/`, `tools/` and `deploy/` finds no reader of the return value beyond those pins, the client unpacking at `:123` and the definition sites in this Plan's rows; the remaining near-matches — `scripts/agent/commands/cmd_config_stats.py:100`, `scripts/agent/commands/models.py:36` and the `RuntimeStats`/`SessionState` fields the Plan already classifies — name the agent-side diagnostics counter, not the reconnect return value. `CancelledError` appears in no module under `scripts/shared/` and in none of the three test modules, confirming the no-cancellation-evidence claim; the `stream_once()` exception clause at `scripts/shared/llm_sse_stream.py:107-113` excludes it, `partial_text` is set at `:115-117`, and the kept `stream_once()` parameter is read at `:176-177`. `scripts/agent/orchestrator.py:217` reads `partial_text` through `getattr`; `scripts/agent/llm_turn_runner.py:413` increments `ctx.stats.stat_partial_completions`; the taxonomy baseline entries are at `tools/test_taxonomy_baseline.txt:199`, `:201` and `:97`; the design-page sentences are at `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md:47` and `:51`. `tests/shared/test_llm_stream_exit_contract.py` does not exist, matching its `create` row, and the requirement-citation shape the new module follows is the `Requirement source:` paragraph at `tests/shared/test_error_codes.py:1-8`; the new module cites this Plan at its archived path `plans/done/20261210-173606_shared005_llm-streaming-partial-contract.md`. No cited claim required correction.

## Design

### The guarantee recorded for each exit

The contract this Plan states, in the form the design document's owner will receive:

- **Normal completion**: the completed answer is the `LLMResponse` only. The response carries the message, the finish reason and usage (`scripts/shared/llm_types.py:25-30`); the deltas streamed through `on_token` are the same content. The reconnect, heartbeat and parse counts are statistics on the client instance (`scripts/shared/llm_client.py:140-143`), not part of the answer.
- **Completion after a reconnect**: the answer contains only the content of the final successful attempt. Content from a failed attempt does not survive the reconnect, because the reconnect path is reachable only when that attempt produced no output, and the accumulated lists are cleared (`scripts/shared/llm_reconnect.py:138-139`). A reconnect is therefore never a partial output; the value that claims to count partial outputs is the reconnect count of a call that finished with content (`scripts/shared/llm_reconnect.py:148`).
- **Retry exhaustion**: the exit is an exception, not a return. `LLMTransportError` carries `partial_text` set from the content that arrived before the failure (`scripts/shared/llm_sse_stream.py:115-117`), and `retryable` signals reconnect eligibility (`scripts/shared/llm_exceptions.py:27-49`). Nothing is returned as an answer.
- **Non-retryable kind with partial text**: the stream is not reconnected, because the retry decision requires no partial output (`scripts/shared/llm_reconnect.py:52-63`). This is the rule the plan preserves and the existing test pins at `tests/shared/test_llm_reconnect.py:123-131`.
- **Malformed stream**: covered by the parser's own exit, already pinned at `tests/shared/test_llm_sse_stream.py:336` and `tests/shared/test_llm_sse_stream.py:358`; no change here.
- **Cancellation**: `asyncio.CancelledError` is not in the exception clause of `stream_once()` (`scripts/shared/llm_sse_stream.py:106-118`) and derives from `BaseException`, so it is not translated into `LLMTransportError` and no `partial_text` is produced. The attempt's accumulated content is discarded. The orchestrator reads `partial_text` through `getattr` on any exception (`scripts/agent/orchestrator.py:217`), so a cancelled turn reports no partial output. The guarantee is stated as no survival guarantee; the decision to change it is the owner's (UNK-01).

Ownership, stated once: a completed answer is the `LLMResponse`; partial output exists only on `LLMTransportError.partial_text` and is diagnostic. The agent path that relies on it never appends it to history (`tests/agent/test_llm_partial_completion.py:57`, `tests/agent/test_llm_partial_completion.py:70`) and counts it through `ctx.stats.stat_partial_completions` (`scripts/agent/llm_turn_runner.py:413`).

### Decision on the fifth return value: removal

The qualified search confirms the issue's claim: the value is computed at `scripts/shared/llm_reconnect.py:148`, returned at `:154`, unpacked and discarded at `scripts/shared/llm_client.py:118-123`, and asserted only by three test pins (`tests/shared/test_llm_reconnect.py:198`, `:431`, `:647`). It is also fully derivable from the fourth element plus whether the final attempt produced content, so it carries no information the caller cannot obtain. Recommended option: remove the fifth element and update the three pins in the same change. The alternative the issue allows — retain it with a name that matches its computation, for example `completed_after_reconnects` — is rejected because no consumer needs the value, and a correctly named dead value is still dead. If the owner prefers the retained alternative, the rename alone changes the docstring at `scripts/shared/llm_reconnect.py:84` and the three pins, and no other row of this table.

The qualified scan (`tools/scan_change_consumers.py --seed partial_completions`, candidates only, testmon state used at HEAD `7e51d963b`) records 11 candidates under `scripts/` and 8 under `tests/`, and reports nothing under `tools/`. Every candidate outside this Plan's rows names the agent-side counter, not the reconnect return value, so each is `not affected: it reads `RuntimeStats`/`SessionState.partial_completions`, a different owner already settled by the archived plan in the issue's Background` — `scripts/agent/commands/cmd_context.py:81`, `:86`, `scripts/agent/services/context_view.py:260`, `scripts/agent/services/models.py:196`, `scripts/agent/session_persister.py:72`, `:176`, `:325`, `tests/agent/commands/test_agent_cmd_config.py:121`, `tests/agent/test_session_persister.py:309`. The remaining candidates are this Plan's rows: `scripts/shared/llm_reconnect.py:84`, `:148`, `:154` (target row 1), `scripts/shared/llm_client.py:123` (target row 2), and the pins in `tests/shared/test_llm_reconnect.py` (target row 3). No candidate is a dynamic name, and the scan skips patch/import and testmon categories for a seed with no defining module, so a string-based reader remains a risk recorded in `Risks`.

### Decision on the unused parameter

`stat_parse_errors_ref` is declared at `scripts/shared/llm_reconnect.py:82` and never read in its body; the parse count reaches the caller through the fourth return value instead. The full search of `scripts/`, `tests/` and `tools/` at HEAD found no caller passing it to `LlmReconnectHandler.stream()`, and `vulture --min-confidence 80` reports the same unused variable, which corroborates the search. `LlmSseStreamHandler.stream_once()` keeps its parameter because it is read there (`scripts/shared/llm_sse_stream.py:176-177`) and is exercised by `tests/shared/test_llm_sse_stream.py:353` and `tests/shared/test_llm_sse_stream.py:581`.

### Test placement, with the issue's file list corrected

The issue names three test files for the exit-by-exit tests. Only `tests/shared/test_llm_reconnect.py` requires modification: the three tuple pins. The normative assertions are placed in a new contract module, `tests/shared/test_llm_stream_exit_contract.py`, because the classification unit is the test module and `tests/shared/test_llm_client_characterization.py` is already a `characterization` module (`tests/shared/test_llm_client_characterization.py:16`) that asserts no stream behavior, while `tests/shared/test_llm_reconnect.py`, `tests/shared/test_llm_sse_stream.py` and `tests/agent/test_llm_client.py` are unclassified entries in `tools/test_taxonomy_baseline.txt` (`:199`, `:201`, `:97`). Classifying an existing module would force that baseline to shrink, which is unrelated cleanup, so the plan leaves them as they are and puts the requirement-cited assertions in the new module, following `tests/shared/test_error_codes.py:1-8`. The new module's requirement source line cites this Plan after it is archived.

### Claims that do not hold as the issue states them

- The design page is accurate today. Its Statistics section states that partial completions are returned but discarded (`docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md:51`), and its Error Behavior section already states the exhaustion behavior with `partial_text` (`docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md:47`). What is missing is the cancellation exit and the ownership statement, so the issue's claim that "the contract for the other exits is not stated" is partly, not wholly, confirmed.
- The sentence at `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md:51` becomes obsolete if the fifth value is removed. That page is read-only here, so the finding is a handoff to its owner rather than an edit.
- No approved ADR covers the streaming exit contract; the ADR index's invariant matrix has no row for it, so AC-05 reports no conflict.
- The test-plan cross-check could not run: there is no `docs/52_test/` directory and no test plan document, only `docs/test_audit_report.md`, which contains no streaming or partial-completion content. Reported as the check REQ-010 requires, not resolved here.

### Predictable fallout

- Module size: `scripts/shared/llm_client.py` 5348 B and `scripts/shared/llm_reconnect.py` 5771 B, both under `tools/check_module_size.py`'s `DEFAULT_LIMIT = 32768`, and neither has a baseline entry; the change only shrinks them, so no baseline entry is added.
- Pinned counts: no test asserts the length of the tuple, the number of instance counters, or the shape of `LLMResponse`; the only shape pins are the three unpackings listed above.
- Tool inventory: `tools/TOOL_DESCRIPTIONS.md` needs no row. `tools/scan_change_consumers.py` and `tools/scan_blast_radius.py` are already registered and are used read-only here.
- Generated blocks: `uv run python tools/generate_reference_table.py --check` reports no drift at HEAD, and no generated block lists the reconnect tuple, so nothing is regenerated by hand.
- Static baseline at HEAD: `uv run ruff check` passes on all four target files and the three named test modules; `vulture --min-confidence 80` reports exactly the unused parameter this Plan removes; `radon cc` is B on `LlmReconnectHandler.stream` (8) and A elsewhere; `bandit -lll` reports no finding; `uv run lint-imports` reports 10 contracts kept, `shared-is-leaf` KEPT, and this change adds no import.
- Coverage at HEAD for the touched modules, measured with the issue's test command plus `tests/agent/test_llm_client.py`: `scripts/shared/llm_reconnect.py` 1.0, `scripts/shared/llm_exceptions.py` 1.0, `scripts/shared/llm_types.py` 1.0, `scripts/shared/llm_sse_stream.py` 1.0, `scripts/shared/llm_client.py` 0.5192. The low figure is the client's constructor and non-stream methods, not the stream path; the new lines this Plan adds are test code, and the only executable change is the tuple shape and the parameter removal, both executed by the pins named above, so the `diff-cover` gate is satisfied by those tests.
- Test taxonomy: `uv run python tools/check_test_taxonomy.py` passes at HEAD; after the change the new module must carry its requirement citation, otherwise it is a `contract-without-citation` finding, and the three baseline entries stay valid because no existing module changes classification.
- Mock targets: the cancellation tests patch the stream call at the level they assert, so `tools/check_mock_patch_targets.py` reaches the code under test; no quoted patch target is added.

### Handoffs

- The caller-visible guarantees in `Design`, and the sentence at `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md:51` that the removal makes obsolete: handoff to the owner of the LLM client design document (REQ-009).
- The cancellation design question (UNK-01): handoff to the same owner with the recommended option stated, since this Plan pins only current behavior.
- The dead arguments and the two `clear()` calls in the reconnect path (UNK-03): handoff to the streaming owner as a maintainability note; no change is made here.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Return-shape change**
   - [ ] Remove the fifth tuple element and the unused `stat_parse_errors_ref` parameter from `scripts/shared/llm_reconnect.py`, update the return-shape docstring, and state each exit's guarantee in the module docstring (REQ-001, REQ-003, REQ-004, REQ-008; `scripts/shared/llm_reconnect.py` row)
   - [ ] Unpack four values in `scripts/shared/llm_client.py` and state the client's contract in its docstring; the counters stay statistics only (REQ-002, REQ-003, REQ-006; `scripts/shared/llm_client.py` row) — this step cannot be validated alone until Phase 3 updates the pins, so it is part of the declared release unit

2. **Phase 2: Pins that settle the reduction**
   - [ ] Update the three tuple unpacking pins in `tests/shared/test_llm_reconnect.py` and add the case that fails an attempt after content arrived (REQ-003, REQ-005; `tests/shared/test_llm_reconnect.py` row)

3. **Phase 3: Exit-by-exit contract tests**
   - [ ] Create `tests/shared/test_llm_stream_exit_contract.py` with one case per exit, including cancellation at the handler level and at the client level, and the requirement citation the taxonomy rule requires (REQ-001, REQ-002, REQ-007, REQ-008; `tests/shared/test_llm_stream_exit_contract.py` row)

4. **Phase 4: Verification**
   - [ ] Run the test command named in `Tests`, then `uv run ruff check`, `uv run ruff format --check`, `uv run mypy` for the touched files, and `uv run python tools/run_validation_gates.py`; report exact results and any check that could not run (REQ-010; `tests/shared/test_llm_stream_exit_contract.py` row)
   - [ ] Deployment and scripts check: `scripts/` and `tests/` are rsynced by `deploy.sh`, no configuration file changes, and the change reaches the agent service on the next service restart; confirm the deployed `scripts/shared/llm_reconnect.py` is current after the restart (REQ-010; `scripts/shared/llm_reconnect.py` row)

### Release units
**Unit**: return-shape change | **Phases**: 1, 3 | **Reason**: removing the fifth element breaks the three pins in `tests/shared/test_llm_reconnect.py` and the client unpacking until the contract module and the updated pins land, so Phase 1 cannot pass validation alone

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/llm_reconnect.py` | Unit, handler level | `uv run pytest tests/shared/test_llm_reconnect.py tests/shared/test_llm_stream_exit_contract.py -q` | The four-element tuple is asserted by the updated pins; the cancellation case asserts that `asyncio.CancelledError` propagates untranslated and that no `partial_text` is produced |
| `scripts/shared/llm_client.py` | Unit, client level | `uv run pytest tests/agent/test_llm_client.py tests/shared/test_llm_stream_exit_contract.py -q` | The existing client pins pass unchanged; the new case pins that a successful call returns only an `LLMResponse` and that the instance counters accumulate without a partial-completion counter |
| `tests/shared/test_llm_reconnect.py` | Characterization pins | `uv run pytest tests/shared -q` | The three pins pass on the four-element tuple; the new case settles the `has_partial` reduction by failing an attempt after content arrived |
| `tests/shared/test_llm_stream_exit_contract.py` | Contract module | `uv run python tools/check_test_taxonomy.py` | The module is classified `contract` and names its requirement source; the three existing modules keep their baseline entries |
| All touched files | Gates | `uv run ruff check`, `uv run ruff format --check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run python tools/run_validation_gates.py` | Clean, including the module docstring format gate, the module size gate, and the mock-patch-target gate |
| Read-only evidence | No drift | `uv run python tools/generate_reference_table.py --check` and `uv run lint-imports` | No drift at HEAD; `shared-is-leaf` KEPT |

## Risks
- **Risk**: the consumer scan reports candidates only, so a dynamic or string-based reader of the fifth value could exist outside the searched roots → **Mitigation**: the full search plus the whole-suite run in the validation plan; if the run reports a failure from an unsearched path, stop and report rather than widen the change.
- **Risk**: pinning cancellation as "no survival guarantee" could codify behavior the owner intends to change → **Mitigation**: the plan pins current behavior only and records the decision as UNK-01 with the recommended option; no behavior change is implemented.
- **Risk**: the low coverage figure for `scripts/shared/llm_client.py` (0.5192) means the diff-cover gate judges only the changed lines → **Mitigation**: the only executable change is the tuple shape, which is executed by the named pins; the gate is reported with its exact number.
- **Risk**: adding assertions to an existing unclassified test module would force a taxonomy-baseline change → **Mitigation**: the normative assertions go to the new contract module; existing modules are not reclassified.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Return-shape change | Completed | — | 20261211-040422 | Part of the declared release unit; cannot be validated alone |
| 2 | Phase 2: Pins that settle the reduction | Completed | — | 20261211-040422 |  |
| 3 | Phase 3: Exit-by-exit contract tests | Completed | — | 20261211-040422 |  |
| 4 | Phase 4: Verification | Completed | — | 20261211-040422 | Includes the deployment and scripts check |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-013616_01_scripts_shared_llm_reconnect.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261211-013616_02_scripts_shared_llm_client.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-013616_03_tests_shared_test_llm_reconnect.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261211-013616_04_tests_shared_test_llm_stream_exit_contract.py.md | 3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261204-102137_shared005_llm-streaming-partial-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261210-173606
- **Evidence revision**: 80ebedbe32910bc399ceadec2c2c2efbec5d274b
- **Related target files**: `scripts/shared/llm_reconnect.py`, `scripts/shared/llm_client.py`, `tests/shared/test_llm_reconnect.py`, `tests/shared/test_llm_stream_exit_contract.py`

### Requirement Traceability
Canonical column format: see `templates/requirement-traceability.md`.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes, bullet 1; Background, `Explicit in code` | `scripts/shared/llm_reconnect.py` | 1, 4 | AC-01, AC-07 | `tests/shared/test_llm_stream_exit_contract.py` | Confirmed by repository evidence |
| REQ-001 | Testing Expectations, bullet 1; Acceptance Criteria, bullet 1 | `tests/shared/test_llm_stream_exit_contract.py` | 3, 4 | AC-01 | `tests/shared/test_llm_stream_exit_contract.py` | Explicit in issue |
| REQ-002 | Constraints, bullet 3; Acceptance Criteria, bullet 2 | `scripts/shared/llm_client.py` | 1 | AC-02 | `tests/shared/test_llm_stream_exit_contract.py` | Explicit in issue |
| REQ-002 | Background, `Verified by test` (`tests/agent/test_llm_partial_completion.py:57`, `:70`) | `tests/shared/test_llm_stream_exit_contract.py` | 3, 4 | AC-02 | `tests/agent/test_llm_partial_completion.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes, bullet 3; `Unresolved Questions`, UNK-02 | `scripts/shared/llm_reconnect.py` | 1, 4 | AC-03 | `tests/shared/test_llm_reconnect.py` | Confirmed by repository evidence |
| REQ-003 | Testing Expectations, bullet 2 | `tests/shared/test_llm_reconnect.py` | 2 | AC-03 | `tests/shared/test_llm_reconnect.py` | Explicit in issue |
| REQ-004 | Required Changes, bullet 4; Background, `Explicit in code` (`scripts/shared/llm_reconnect.py:82`) | `scripts/shared/llm_reconnect.py` | 1 | AC-04 | `uv run ruff check` | Confirmed by repository evidence |
| REQ-005 | Constraints, bullet 1; `Unresolved Questions`, UNK-03 | `scripts/shared/llm_reconnect.py` | 1, 4 | AC-05 | `tests/shared/test_llm_reconnect.py:123-131` | Needs confirmation |
| REQ-005 | `Unresolved Questions`, UNK-03 (a test that fails an attempt after content arrived) | `tests/shared/test_llm_reconnect.py` | 2 | AC-05 | `tests/shared/test_llm_reconnect.py` | Needs confirmation |
| REQ-006 | Constraints, bullet 2 | `scripts/shared/llm_client.py` | 1 | AC-02 | `tests/agent/test_llm_client.py` | Explicit in issue |
| REQ-007 | `Unresolved Questions`, UNK-01 (cancellation) | `tests/shared/test_llm_stream_exit_contract.py` | 3, 4 | AC-01 | `tests/shared/test_llm_stream_exit_contract.py` | Needs confirmation |
| REQ-008 | Testing Expectations, bullet 1; `docs/00_governance/governance_01_documentation-policy.md` Test Taxonomy | `tests/shared/test_llm_stream_exit_contract.py` | 3 | AC-06 | `uv run python tools/check_test_taxonomy.py` | Confirmed by repository evidence |
| REQ-008 | Testing Expectations, bullet 1 (no existing module changes classification, `tools/test_taxonomy_baseline.txt:199`) | `tests/shared/test_llm_reconnect.py` | 2 | AC-06 | `uv run python tools/check_test_taxonomy.py` | Confirmed by repository evidence |
| REQ-009 | Required Changes, bullet 5; Documentation Impact, bullet 1 | N/A: no target file; the finding is handed to the design page's owner | 4 | AC-05, AC-07 | Documentation Impact | Explicit in issue |
| REQ-010 | Testing Expectations, bullets 3 and 4 | N/A: validation step, no file modification | 4 | AC-07 | `uv run pytest tests/shared tests/agent/test_llm_client.py tests/agent/test_llm_partial_completion.py tests/agent/test_orchestrator.py -q` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-013616 -->
