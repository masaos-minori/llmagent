## Goal
- Dead LLM streaming and cache helpers are removed.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Apply before shared005. Apply after the frozen plans that share files: agentcmd001 (agent_08_01_configuration-loading-agent-config.md); mcpcall005 (test_llm_client.py).

## Background
- `check_heartbeat`, `accumulate_parse_errors`, `_estimate_chars`, and `_cap_result` have no production caller; the live heartbeat timeout is in the SSE stream reader.

## Problem
Dead code that suggests a second heartbeat mechanism.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the four helpers and the parser state only the heartbeat check reads; keep the configuration key and the reader timeout.

## Requirements
- `REQ-001`: `check_heartbeat`, its parser state and constructor argument, `accumulate_parse_errors`, `_estimate_chars`, and `_cap_result` are removed.
- `REQ-002`: The documents attribute the heartbeat timeout to the stream reader.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/sse_parser.py` | Modify: delete `check_heartbeat`, `_mark_activity`, the timeout and timestamp state, the `heartbeat_timeout` argument, and the docstring mentions. | Only the dead check reads them. | REQ-001; AC-1 | `_last_event_at` (checked in Step 2) | `tests/agent/test_llm_client.py` | Verified |
| `scripts/shared/llm_sse_stream.py` | Modify: construct the parser without `heartbeat_timeout`. | The argument is removed. | REQ-001; AC-1 | `RobustSSEParser(` in `stream_once` (checked in Step 2) | `tests/agent/test_llm_client.py` | Verified |
| `scripts/shared/llm_sse_helpers.py` | Modify: delete `accumulate_parse_errors` and the parser import. | No production caller. | REQ-001; AC-1 | `rg accumulate_parse_errors` (checked in Step 2) | `tests/shared/test_llm_sse_helpers.py` | Verified |
| `scripts/shared/token_counter.py` | Modify: delete `_estimate_chars` and the then unused `tool_call_serialized_length` import. | No production caller. | REQ-001; AC-1 | `rg _estimate_chars` (checked in Step 2) | `tests/shared/test_token_counter.py` | Verified |
| `scripts/shared/mcp_dedup_rows.py` | Modify: delete `_cap_result`. | No caller. | REQ-001; AC-1 | `rg _cap_result` (checked in Step 2) | `tests/shared/test_mcp_dedup.py` | Verified |
| `tests/agent/test_llm_client.py` | Modify: delete the parser heartbeat cases and drop the argument from parser construction. | The behavior is removed from the parser. | REQ-001; AC-1 | `TestRobustSSEParserHeartbeat` (checked in Step 2) | `tests/agent/test_llm_client.py` | Verified |
| `tests/shared/test_llm_sse_helpers.py` | Modify: delete `TestAccumulateParseErrors`. | The helper is removed. | REQ-001; AC-1 | `TestAccumulateParseErrors` (checked in Step 2) | `tests/shared/test_llm_sse_helpers.py` | Verified |
| `tests/shared/test_token_counter.py` | Modify: delete the `_estimate_chars` cases and unused imports. | The helper is removed. | REQ-001; AC-1 | `test_estimate_chars_empty` (checked in Step 2) | `tests/shared/test_token_counter.py` | Verified |
| `docs/23_agent/agent_05_llm-and-streaming.md` | Modify: remove the last-event timestamp statement from the parser behavior. | The parser no longer tracks time. | REQ-002; AC-2 | Parser behavior list (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify: name `LlmSseStreamHandler` as the consumer of `sse_heartbeat_timeout`. | The parser no longer reads it. | REQ-002; AC-2 | reload table (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/llm_client.py` | Passes the timeout to the reader | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg 'check_heartbeat|accumulate_parse_errors|_estimate_chars|_cap_result' scripts tests` returns nothing and the reader still raises `HEARTBEAT_TIMEOUT`.
- `AC-2` (`REQ-002`): `agent_05` and `agent_08_01` name no parser heartbeat tracking.

## Tests
- Existing stream reader and client tests.

## Documentation Impact
`agent_05` and `agent_08_01`.

## Assumptions
- No caller outside `llm_sse_stream` constructs the parser.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/sse_parser.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/shared/llm_sse_stream.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/shared/llm_sse_helpers.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/shared/token_counter.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/shared/mcp_dedup_rows.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_llm_client.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/shared/test_llm_sse_helpers.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/shared/test_token_counter.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/23_agent/agent_05_llm-and-streaming.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Low | N/A | N/A | not applicable |

## Design
The live timeout is `asyncio.wait_for` in `LlmSseStreamHandler.read_next_chunk` and is untouched. Negative values remain rejected by `validate_llm_sse_heartbeat_timeout`.

## Implementation steps
1. **Phase 1: Code and tests**
   - [ ] Apply the code, test, and baseline changes together (REQ-001; `scripts/shared/sse_parser.py`, `scripts/shared/llm_sse_stream.py`, `scripts/shared/llm_sse_helpers.py`, `scripts/shared/token_counter.py`, `scripts/shared/mcp_dedup_rows.py`, `tests/agent/test_llm_client.py`, `tests/shared/test_llm_sse_helpers.py`, `tests/shared/test_token_counter.py`)
2. **Phase 2: Documentation**
   - [ ] Bring the documents in step (REQ-002; `docs/23_agent/agent_05_llm-and-streaming.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`)

### Release units
**Unit**: change | **Phases**: 1,2 | **Reason**: the documents would name removed or moved code if the phases landed separately

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit | uv run pytest tests/agent/test_llm_client.py tests/shared/test_llm_sse_helpers.py tests/shared/test_token_counter.py | all pass | Not run at plan time |
| full suite | Unit/Integration | uv run pytest | no new failure | Not run at plan time |
| lint and types | Static | uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports | clean | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: The reader timeout loses coverage → **Mitigation**: Keep the reader timeout tests unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code and tests | Completed | — | 20261224-024942 |  |
| 2 | Documentation | Completed | — | 20261224-024942 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004553_01_scripts_shared_sse_parser.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004553_02_scripts_shared_llm_sse_stream.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004553_03_scripts_shared_llm_sse_helpers.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004553_04_scripts_shared_token_counter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004553_05_scripts_shared_mcp_dedup_rows.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004553_06_tests_agent_test_llm_client.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004553_09_docs_23_agent_agent_05_llm-and-streaming.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004553_10_docs_23_agent_agent_08_01_configuration-loading-agent-config.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-000307_shared003_remove-dead-llm-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-003146
- **Evidence revision**: bfafc658e7e7233e8830d1926bdd7d4493eabd5a
- **Related target files**: `scripts/shared/sse_parser.py`, `scripts/shared/llm_sse_stream.py`, `scripts/shared/llm_sse_helpers.py`, `scripts/shared/token_counter.py`, `scripts/shared/mcp_dedup_rows.py`, `tests/agent/test_llm_client.py`, `tests/shared/test_llm_sse_helpers.py`, `tests/shared/test_token_counter.py`, `docs/23_agent/agent_05_llm-and-streaming.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/sse_parser.py` | 1 | AC-1 | `tests/agent/test_llm_client.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/llm_sse_stream.py` | 1 | AC-1 | `tests/agent/test_llm_client.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/llm_sse_helpers.py` | 1 | AC-1 | `tests/shared/test_llm_sse_helpers.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/token_counter.py` | 1 | AC-1 | `tests/shared/test_token_counter.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/mcp_dedup_rows.py` | 1 | AC-1 | `tests/shared/test_mcp_dedup.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_llm_client.py` | 1 | AC-1 | `tests/agent/test_llm_client.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_llm_sse_helpers.py` | 1 | AC-1 | `tests/shared/test_llm_sse_helpers.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_token_counter.py` | 1 | AC-1 | `tests/shared/test_token_counter.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/23_agent/agent_05_llm-and-streaming.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004553 -->
