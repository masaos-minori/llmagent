## Goal
- Modify `stream_once` and `translate_stream_error`.

## Scope
**Release unit**: N/A: not part of a release unit
- Only `scripts/shared/llm_sse_stream.py`.

## Assumptions
- The documented reconnect boundary (tool-call partial output blocks a reconnect) is the intended contract.

## Design decisions
- Tool-call-only partial output blocks a reconnect: the agent_05 Boundary Condition states it, and the outer check meant to enforce it never saw the parts, so it is made effective instead of removed.

## Alternatives considered
N/A: small change

## Implementation
### Target file
`scripts/shared/llm_sse_stream.py`
### Procedure
Catch `LLMTransportError` and `(TimeoutError, httpx.RequestError)`, set `partial_text` and `has_partial_tool_calls` from the parts in both; translate `ConnectTimeout`/`PoolTimeout` (new) to a retryable `CONNECT_ERROR`.
### Method
Edit in place.
### Details
Errors raised inside lose the parts.

## Compatibility considerations
N/A: only the refusals the Plan states

## Security considerations
N/A: covered by the Plan's requirements

## Rollback considerations
N/A: revert the commit

## Validation plan
| Check | Command | Expected |
|---|---|---|
| Tests or gates | `uv run pytest tests/shared tests/agent -q` | Pass |

## Completion criteria
- A token or tool-call delta followed by a heartbeat timeout or an exhausted malformed budget gives one attempt; `partial_text` equals the delivered content.

## Out of Scope
- Parameter passing; retry settings; the non-streaming call.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-213124 | 20261225-213124 | Implemented; tests/shared and tests/agent: 8001 passed |
| 2 | Add or update tests per Validation plan | Completed | 20261225-213124 | 20261225-213124 | Implemented; tests/shared and tests/agent: 8001 passed |
| 3 | Run the validation sequence | Completed | 20261225-213124 | 20261225-213124 | Implemented; tests/shared and tests/agent: 8001 passed |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261225-211413_llmpartial001_keep-llm-partial-output.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-212815_llmpartial001_keep-llm-partial-output.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-212825
- **Related target files**: `scripts/shared/llm_sse_stream.py`
