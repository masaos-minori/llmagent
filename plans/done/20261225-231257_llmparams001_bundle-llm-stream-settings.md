## Goal
- Pass LLM stream settings as one frozen object and drop the unused parse-error ref.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Collapsing the handler classes.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
Settings travel positionally through three layers; `stat_parse_errors_ref` has no production caller (two tests pass it).

## Reason for Change
See the source Issue.

## Implementation Intent
A frozen `LlmStreamSettings` built by `LLMClient.stream` per call.

## Requirements
- `REQ-001`: `LlmStreamSettings` carries the request and retry settings; no stream function takes them positionally; LLMClient builds it on each call so hot reload keeps working.
- `REQ-002`: `stat_parse_errors_ref` is removed; parse errors are counted only from the parser after the loop; payloads, retry and partial-output behaviour are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/llm_sse_stream.py` | Define LlmStreamSettings; use it; remove the ref parameter. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `scripts/shared/llm_sse_stream.py` `stream_once` (checked in Step 2) | `tests/shared/test_llm_sse_stream.py` | Verified |
| `scripts/shared/llm_reconnect.py` | Take LlmStreamSettings. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/shared/llm_reconnect.py` `_receive_with_reconnect` (checked in Step 2) | `tests/shared/test_llm_reconnect.py`, `tests/shared/test_llm_stream_exit_contract.py` | Verified |
| `scripts/shared/llm_client.py` | Build LlmStreamSettings per call. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/shared/llm_client.py` `stream` (checked in Step 2) | `tests/shared/test_llm_reconnect.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `LlmStreamSettings` carries the request and retry settings; no stream function takes them positionally; LLMClient builds it on each call so hot reload keeps working. `uv run pytest tests/shared tests/agent -q` passes.
- `AC-2` (`REQ-002`): `stat_parse_errors_ref` is removed; parse errors are counted only from the parser after the loop; payloads, retry and partial-output behaviour are unchanged. `uv run pytest tests/shared tests/agent -q` passes.

## Tests
- `REQ-001`: `uv run pytest tests/shared tests/agent -q`.
- `REQ-002`: `uv run pytest tests/shared tests/agent -q`.

## Documentation Impact
N/A: internal signatures.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/llm_sse_stream.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/shared/llm_reconnect.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/shared/llm_client.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: A.
- The class lives in llm_sse_stream, the lowest layer that reads it.
- Callbacks stay keyword arguments; read_next_chunk takes its two settings keyword-only.
- Retry predicate helpers keep their parameters; the call sites pass them from the object.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/shared/llm_sse_stream.py`, `scripts/shared/llm_reconnect.py`, `scripts/shared/llm_client.py` (REQ-001, REQ-002).
2. **Phase 2**
   - [ ] Run the validation plan (REQ-001, REQ-002).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/shared tests/agent -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: The partial-output rules of llmpartial001 regress. → **Mitigation**: Their tests stay and run unchanged in meaning.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | 20261225-231710 | 20261225-231710 |  |
| 2 | Phase 2 | Completed | 20261225-231710 | 20261225-231710 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-231303_01_scripts_shared_llm_sse_stream.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-231303_02_scripts_shared_llm_reconnect.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-231303_03_scripts_shared_llm_client.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-211414_llmparams001_bundle-llm-stream-settings.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-231257
- **Evidence revision**: d9270a5c533a087e5552254181ae8a716c63f5f2
- **Related target files**: `scripts/shared/llm_sse_stream.py`, `scripts/shared/llm_reconnect.py`, `scripts/shared/llm_client.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/llm_sse_stream.py` | 1 | AC-1 | `tests/shared/test_llm_sse_stream.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/shared/llm_sse_stream.py` | 1 | AC-2 | `tests/shared/test_llm_sse_stream.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/llm_reconnect.py` | 1 | AC-1 | `tests/shared/test_llm_reconnect.py`, `tests/shared/test_llm_stream_exit_contract.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/llm_client.py` | 1 | AC-1 | `tests/shared/test_llm_reconnect.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-231303 -->
