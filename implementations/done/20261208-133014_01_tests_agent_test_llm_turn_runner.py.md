## Goal

Prove at the runner boundary that content which only claims a block marker is not attributed to a protected or reducible category, and that an irreducible overflow with both injected blocks fails closed before the client is called (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

New methods appended to `TestPayloadBudgetEnforcement`. `scripts/agent/llm_turn_runner.py` is read-only.

## Assumptions

- Prove before fixing (Issue AI Implementation Instruction): this procedure adds tests only and changes nothing under `scripts/`.
- A test that exposes a real gap is reported with its exact input and is not fixed here: a fix is a Plan amendment of class scope or behavior change that needs approval. The red test is not committed; adding an xfail marker needs the user's approval.
- The Memory services are not constructed in production code (`rg`, `Needs confirmation` for dynamic wiring); wiring is out of scope by user decision, so the tests target the runner, framing and snippet modules directly.
- `_message_category` attributes a message to a category by the `_memory_injected` flag plus a content prefix (`BLOCK_START`, `MEMORY_BLOCK_HEADER`); a message without the flag is attributed by role (verified by reading `scripts/agent/llm_turn_runner.py`).

## Design decisions

- Reuse `_set_budget`, the `runner` fixture and the history-append pattern of the existing cases; assert through `ContextBudgetExceededError.counts` as the existing attribution test does.
- Each case sets a window small enough to raise so the counts are observable.

## Alternatives considered

N/A: test-only addition; production fixes are out of scope (see Assumptions).

## Implementation
### Target file
`tests/agent/test_llm_turn_runner.py`

### Procedure
- Add `test_a_user_message_that_only_claims_the_memory_marker_stays_a_user_category` (new): a non-final user message whose content starts with `MEMORY_BLOCK_HEADER` and has no `_memory_injected` flag is counted under `CONVERSATION_HISTORY`, the final user message under `CURRENT_USER_INPUT`, and `EPISODIC_MEMORY` is absent from the counts.
- Add `test_a_system_message_that_only_claims_the_repository_marker_stays_system` (new): a system message starting with `BLOCK_START` without the flag is counted under `SYSTEM`, `REPOSITORY_CONTEXT` is absent.
- Add `test_irreducible_overflow_with_both_injected_blocks_fails_closed_before_the_client` (new): both injected blocks plus a protected system message larger than the effective limit raise `ContextBudgetExceededError` with `REASON_IRREDUCIBLE_OVERFLOW`, and `runner._ctx.services_required.llm.stream.assert_not_awaited()` holds.

### Method
- Follow the style of `test_injected_blocks_are_attributed_by_their_block_markers` (build the history, call `_stream_llm`, inspect `exc_info.value.counts`).

### Details
- Do not edit `scripts/agent/llm_turn_runner.py`. If a case shows a claimed marker is attributed to a protected category, record the exact input as a demonstrated gap.

## Compatibility considerations

Test-only.

## Security considerations

N/A: temporary data only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check` and `uv run mypy` on the changed test file, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/agent/test_llm_turn_runner.py -k PayloadBudget` and `uv run pytest tests/agent/test_context_budget.py`.

## Completion criteria

- The three cases pass, or each failing one is recorded as a demonstrated gap with its input and removed from the commit.
- No file under `scripts/` changed.

## Out of Scope

- Fixing a gap.
- Redesigning the budget model.
- Documentation edits.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-135206 | 20261208-135206 | Files: tests/agent/test_llm_turn_runner.py; full suite -n 2: 18088 passed, 4 skipped, 0 failed; no scripts/ change so coverage N/A |
| 2 | Run the targeted tests and record any demonstrated gap | Completed | 20261208-135206 | 20261208-135206 | Files: tests/agent/test_llm_turn_runner.py; full suite -n 2: 18088 passed, 4 skipped, 0 failed; no scripts/ change so coverage N/A |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-135206 | 20261208-135206 | Files: tests/agent/test_llm_turn_runner.py; full suite -n 2: 18088 passed, 4 skipped, 0 failed; no scripts/ change so coverage N/A |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-005` (claimed markers, irreducible overflow with injected blocks, report)
- **Source issue**: issues/20261207-160242_memc004_injection-final-payload-safety.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-110242_memc004_injection-final-payload-safety.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-133014
- **Related target files**: `tests/agent/test_llm_turn_runner.py`
