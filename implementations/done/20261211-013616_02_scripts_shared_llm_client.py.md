## Goal
- Make `scripts/shared/llm_client.py` unpack the four values the reconnect handler now returns and state in its docstring that the client returns only the completed answer, that partial output reaches the caller only through the exception, and that its counters are statistics — while keeping the single agent-side counter where it is.

## Scope
**Release unit**: return-shape change

- The four-value unpacking (`REQ-003`), the client contract statements (`REQ-002`), and the counters kept as statistics only (`REQ-006`).

## Assumptions
- The paired facade row (row 1) changes the returned tuple in the same commit; this row's unpacking must land with it, which is why the Plan groups the two rows into the declared release unit.
- The Step 3a note confirms at HEAD that the fifth unpacked name `partial_completions` at `:123` is discarded — it is never read after the unpacking — and that `:140-143` accumulates only the reconnect, heartbeat and parse statistics.
- The client's callers — seven owner modules across `agent` and `rag` — read only the returned `LLMResponse`, so the shape change inside `stream()` is invisible to them.

## Design decisions
- The docstring contract is one sentence per fact at `LLMClient.stream()`: the completed answer is the returned `LLMResponse` only; partial output reaches the caller only as `LLMTransportError.partial_text` and is diagnostic; `stat_reconnects`, `stat_heartbeat_timeouts` and `stat_parse_errors` are instance statistics, not part of the answer (`REQ-002`). The statements are prose without a symbol list, matching the module docstring shape the reconnect row writes.
- No counter is added on the client (`REQ-006`): the single partial-completion counter is `ctx.stats.stat_partial_completions` on the agent side, incremented in `scripts/agent/llm_turn_runner.py`; a second counter here would fork the fact the issue's Background already settled.
- The exception path in `stream()` stays exactly as it is: the existing accumulation of `exc.stat_heartbeat_timeouts` on a raised `LLMTransportError` is the reason a caller can still see the statistics after a failed stream, and the row changes nothing about it.

## Alternatives considered
- Reuse the discarded name for a client-side partial counter: rejected because the client already had its counter removed by the earlier plan recorded in the issue's Background, and `REQ-006` names the agent-side counter as the single one.
- Delete the three `stat_*` attributes because "the counters are statistics": rejected because the agent reads them for the context view and diagnostics, and this row's change is the unpacking shape and the docstring, not the attribute set (`REQ-006`).
- Keep unpacking the fifth value into `_`: rejected because the tuple shrinks in the paired row; a five-target unpacking would raise a `ValueError`, and an explicit four-target unpacking states what the client reads.

## Implementation
### Target file
`scripts/shared/llm_client.py`

### Procedure
- Delete the `partial_completions,` line from the unpacking block at `:118-123` so the block names the four values `llm_response`, `reconnect_count`, `heartbeat_timeouts` and `parse_errors` (`AC-03`).
- Extend the `LLMClient.stream()` docstring with the three contract sentences decided above, keeping its existing first sentence about raising `LLMTransportError` with `partial_text` on failure (`REQ-002`).
- Leave the three counter accumulations at `:140-142`, the constructor's `stat_*` initialization, the `except LLMTransportError` block and every other method byte-for-byte unchanged (`REQ-006`).

### Method
- One deleted unpacking line plus docstring sentences. No signature, no control-flow, no attribute change.

### Details
- The unpacking shape is the only executable change; it is executed by the existing client-level pins in `tests/agent/test_llm_client.py` and by the new contract module, which is how the `diff-cover` gate sees it (`Plan Risks`, coverage 0.5192 for this file).
- The seven production consumers call `stream()` for its return value only; the fan-in recorded in the Plan's affected-areas table is a reason the pins matter, not a reason to widen the change.
- The docstring statements are the client-side half of the ownership statement the reconnect row writes in its module docstring; the two wordings state one contract.

## Compatibility considerations
- The existing client-level pins in `tests/agent/test_llm_client.py` must keep passing unchanged, including the no-reconnect-on-partial pin at `:400` and the counter-accumulation pins (`AC-03`, `REQ-001`).
- The agent-side partial-completion pins in `tests/agent/test_llm_partial_completion.py` must keep passing unchanged: the history invariant and the counter increment are unaffected by a client-side unpacking change.
- No generated block lists the client's unpacking, so `tools/generate_reference_table.py --check` stays clean with no regeneration.

## Security considerations
- Stating that partial output is diagnostic and never a completed answer keeps a future change from presenting `partial_text` as an answer or appending it to history, which is the invariant the agent pins already enforce.
- No behavior change to the exception path means the transport error taxonomy is untouched.

## Rollback considerations
- Restoring the unpacking line and the docstring sentences restores the file; the change pairs with the reconnect row, so a rollback reverts both. No data or configuration migration is involved.

## Validation plan
- `uv run pytest tests/agent/test_llm_client.py tests/shared/test_llm_stream_exit_contract.py -q` — passes; the existing client pins pass unchanged and the new cases pin the four-value call and the counter behavior (`AC-03`).
- `uv run pytest tests/agent/test_llm_partial_completion.py tests/agent/test_orchestrator.py -q` — passes unchanged; the agent-side counter and history invariant are unaffected.
- `uv run ruff check && uv run ruff format --check && uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` — clean; the removed unpacking target produces no unused-variable or type finding.
- `uv run python tools/check_module_size.py` — no finding: the file is 5348 B before the change and shrinks.
- `uv run lint-imports` — 10 contracts kept, `shared-is-leaf` KEPT; no import changes.

## Completion criteria
- AC-01: the client-level exit cases in the contract module pass, and the docstring states the same guarantees they assert.
- AC-02: partial output is reachable only through `LLMTransportError.partial_text`, stated in the docstring and pinned by the unchanged agent tests.
- AC-03: the unpacking matches the four-element tuple, validated together with the reconnect row as the declared release unit.
- AC-06: no unrelated method, attribute or test module is touched.

## Out of Scope
- The reconnect handler's tuple, parameter and docstring (`scripts/shared/llm_reconnect.py`, its own row).
- The contract module (`tests/shared/test_llm_stream_exit_contract.py`, its own row).
- The agent-side counter in `scripts/agent/llm_turn_runner.py` and `scripts/agent/context.py`, which this row must not duplicate (`REQ-006`).
- The design-page sentence handed to its owner (`REQ-009`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-040416 | 20261211-040416 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261211-040416 | 20261211-040416 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-040416 | 20261211-040416 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-040416 | 20261211-040416 |  |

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
- **Requirement ID**: `REQ-002`, `REQ-003`, `REQ-006`
- **Source issue**: `issues/done/20261204-102137_shared005_llm-streaming-partial-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-173606_shared005_llm-streaming-partial-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-013616
- **Related target files**: `scripts/shared/llm_client.py`
