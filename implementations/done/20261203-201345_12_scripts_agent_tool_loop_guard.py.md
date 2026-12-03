## Goal

In `check_retry`, treat a result whose outcome is in `NO_AUTO_RETRY_OUTCOMES` as never eligible for automatic retry, regardless of the declared policy, per `REQ-008` (connect `NO_AUTO_RETRY_OUTCOMES`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The set itself is unchanged (pinned by `tests/shared/test_write_outcome.py`, reference file); this document only connects it to the decision point.

## Design decisions

- Decision point: `check_retry` (`scripts/agent/tool_loop_guard.py:438`) is the Agent retry decision point; the outcome set overrides the declared `RetryPolicy` there (Plan Design).
- Verified correction (Step 3a): `check_retry` (lines 438-465) currently consults only the `failed_calls` set membership; it does not call `retry_policy_is_retryable` today. The override is added at this lookup.

## Alternatives considered

- Enforcing no-auto-retry server-side in `scripts/mcp_servers/dispatch.py:123`: rejected per Plan Design — the enforcement is an Agent decision; the server keeps its declared-policy behavior.

## Compatibility considerations

- Policy-retryable tools without a classified outcome keep current retry behavior (Plan Risk mitigation, AC-4).

## Security considerations

- N/A: decision logic only.

## Rollback considerations

- N/A: revert the commit.

## Implementation
### Target file
`scripts/agent/tool_loop_guard.py`

### Procedure
In `check_retry` (line 438), add an outcome lookup: when the result's `write_outcome` is a member of `NO_AUTO_RETRY_OUTCOMES`, return not-eligible for automatic retry before the failed-call-set decision.

### Method
Import `NO_AUTO_RETRY_OUTCOMES` from `scripts/shared/write_outcome.py` (agent -> shared is the contract-legal direction); keep the existing failed-call-set logic for results without a classified outcome.

### Details

- The outcome value reaches this point through `ToolCallResult` (document 02).
- Verification correction (2026-12-03 recheck): line 438 and the failed-call-set-only lookup match the current source, but `check_retry(failed_calls, message)` receives no result, so the outcome cannot be read there directly. The table-conformant shape is a guard-side record in this file (for example a per-turn set of call keys) populated from the runner through `record_tool_result`/`observe_availability` or a new guard method, keyed by the same canonical key as `failed_calls` (`_canonical_key`, lines 307-317, which matches `tool_hash_key`). Changing `check_retry`/`check_all` signatures would require `scripts/agent/llm_turn_runner.py:138-143`, which is not a target file.

### Companion test files
- `tests/agent/test_tool_loop_guard.py` (row 21)
  - Procedure: assert a `NO_AUTO_RETRY_OUTCOMES` member never permits automatic retry, independent of the declared policy.
  - Validation: `uv run pytest tests/agent/test_tool_loop_guard.py`

## Validation plan

- Outcome override of declared policy via the companion test above; complements `tests/shared/test_write_outcome.py` which pins the set itself; full sequence per `rules/toolchain.md`.

## Completion criteria

- A result carrying a set member is never retried automatically even for policy-retryable tools (AC-3); other results keep current guard behavior.

## Out of Scope

- Adding members to the set (auditsql004 scope); stale reconciliation changes (reference-only confirmation).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-221022 | 20261203-221022 | Executed: record_no_auto_retry and the keyed set added; check_retry reads them before the failed-call set with NO_AUTO_RETRY_HINT (route user-confirmed 2026-12-03) |
| 2 | Add or update tests per Validation plan | Completed | 20261203-221022 | 20261203-221022 | Executed: 5 pins added in tests/agent/test_tool_loop_guard.py (companion row 21) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-221022 | 20261203-221022 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: `REQ-008` (connect `NO_AUTO_RETRY_OUTCOMES`)
- **Source issue**: `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-160520_filemcp003_applied-audit-failed-outcome.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-201345
- **Related target files**: `scripts/agent/tool_loop_guard.py`, `tests/agent/test_tool_loop_guard.py`
