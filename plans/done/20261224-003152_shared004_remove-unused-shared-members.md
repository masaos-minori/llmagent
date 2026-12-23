## Goal
- Unused public members of shared modules are removed.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- `set_context`, `clear_context`, `request_reconcile`, `POSTURE_STATUS_OK`, and `CAPABILITY_STATES` have no production caller.

## Problem
Documentation describes log correlation fields that never appear.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Remove the members, the context filter and its never-set formatter keys, and keep the server reconcile route.

## Requirements
- `REQ-001`: `Logger.set_context` and `clear_context`, `_ContextFilter`, `_CONTEXT_KEYS`, `ControlClient.request_reconcile`, `POSTURE_STATUS_OK`, and `CAPABILITY_STATES` are removed.
- `REQ-002`: The logging documents describe no correlation fields.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/logger.py` | Modify: delete the context filter, the two methods, the formatter context keys, and their docstring lines. | No production code sets the fields. | REQ-001; AC-1 | `rg 'set_context'`; no `extra=` uses the keys (checked in Step 2) | `tests/shared/test_logger.py` | Verified |
| `scripts/shared/http_transport.py` | Modify: delete `request_reconcile` and the reconcile mention in the class docstring. | Test callers only. | REQ-001; AC-1 | `ControlClient` (checked in Step 2) | `tests/shared/test_http_transport.py` | Verified |
| `scripts/shared/security/posture_contract.py` | Modify: delete `POSTURE_STATUS_OK` and its comment. | No reader. | REQ-001; AC-1 | `rg POSTURE_STATUS_OK` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/shared/mcp_health_contract.py` | Modify: delete `CAPABILITY_STATES`. | No reader. | REQ-001; AC-1 | `rg 'CAPABILITY_STATES\b'` (checked in Step 2) | N/A: no test covers it | Verified |
| `tests/shared/test_logger.py` | Modify: delete the context filter, context method, and context field cases. | The behavior is removed. | REQ-001; AC-1 | `TestContextFilter`, `TestLoggerContext` (checked in Step 2) | `tests/shared/test_logger.py` | Verified |
| `tests/shared/test_http_transport.py` | Modify: delete the client reconcile case. | The method is removed. | REQ-001; AC-1 | `test_reconcile_is_one_post_with_no_body` (checked in Step 2) | `tests/shared/test_http_transport.py` | Verified |
| `tests/integration/test_call_state_crash_injection_across_processes.py` | Modify: send the reconcile POST directly with the control token. | The server route stays covered. | REQ-001; AC-1 | `request_reconcile(key)` (checked in Step 2) | `tests/integration/test_call_state_crash_injection_across_processes.py` | Verified |
| `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | Modify: remove the context fields and context injection bullets. | They describe removed code. | REQ-002; AC-2 | `set_context(...)` bullet (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/21_rag/rag_05_03-logging.md` | Modify: remove the claim that JSON lines include context fields. | The fields are never set. | REQ-002; AC-2 | Implementation Notes (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/http_transport.py` | Control client | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg 'set_context|clear_context|_CONTEXT_KEYS|request_reconcile|POSTURE_STATUS_OK|CAPABILITY_STATES' scripts tests` returns nothing and the `/reconcile` route tests pass.
- `AC-2` (`REQ-002`): `shared_03_01` and `rag_05_03` name no context fields.

## Tests
- Existing logger, transport, and crash-injection tests.

## Documentation Impact
`shared_03_01` and `rag_05_03`.

## Assumptions
- No operator tooling depends on `request_reconcile`.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/logger.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/shared/http_transport.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/shared/security/posture_contract.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/shared/mcp_health_contract.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/shared/test_logger.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/shared/test_http_transport.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/integration/test_call_state_crash_injection_across_processes.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/21_rag/rag_05_03-logging.md` | Modify | Low | N/A | N/A | not applicable |

## Design
No production log line carries the context keys, so output is unchanged. The `/reconcile` route is untouched.

## Implementation steps
1. **Phase 1: Code and tests**
   - [ ] Apply the code, test, and baseline changes together (REQ-001; `scripts/shared/logger.py`, `scripts/shared/http_transport.py`, `scripts/shared/security/posture_contract.py`, `scripts/shared/mcp_health_contract.py`, `tests/shared/test_logger.py`, `tests/shared/test_http_transport.py`, `tests/integration/test_call_state_crash_injection_across_processes.py`)
2. **Phase 2: Documentation**
   - [ ] Bring the documents in step (REQ-002; `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`, `docs/21_rag/rag_05_03-logging.md`)

### Release units
**Unit**: change | **Phases**: 1,2 | **Reason**: the documents would name removed or moved code if the phases landed separately

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit | uv run pytest tests/integration/test_call_state_crash_injection_across_processes.py tests/shared/test_http_transport.py tests/shared/test_logger.py | all pass | Not run at plan time |
| full suite | Unit/Integration | uv run pytest | no new failure | Not run at plan time |
| lint and types | Static | uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports | clean | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A log consumer expects the keys → **Mitigation**: They were never emitted by production code.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code and tests | Completed | — | 20261224-025024 |  |
| 2 | Documentation | Completed | — | 20261224-025024 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004642_01_scripts_shared_logger.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004642_02_scripts_shared_http_transport.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004642_03_scripts_shared_security_posture_contract.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004642_04_scripts_shared_mcp_health_contract.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004642_07_tests_integration_test_call_state_crash_injection_across_processes.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004642_08_docs_40_shared_shared_03_01_runtime_and_execution-config-and-logging.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004642_09_docs_21_rag_rag_05_03-logging.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-000308_shared004_remove-unused-shared-members.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-003152
- **Evidence revision**: bfafc658e7e7233e8830d1926bdd7d4493eabd5a
- **Related target files**: `scripts/shared/logger.py`, `scripts/shared/http_transport.py`, `scripts/shared/security/posture_contract.py`, `scripts/shared/mcp_health_contract.py`, `tests/shared/test_logger.py`, `tests/shared/test_http_transport.py`, `tests/integration/test_call_state_crash_injection_across_processes.py`, `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`, `docs/21_rag/rag_05_03-logging.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/logger.py` | 1 | AC-1 | `tests/shared/test_logger.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/http_transport.py` | 1 | AC-1 | `tests/shared/test_http_transport.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/security/posture_contract.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/mcp_health_contract.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_logger.py` | 1 | AC-1 | `tests/shared/test_logger.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_http_transport.py` | 1 | AC-1 | `tests/shared/test_http_transport.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/integration/test_call_state_crash_injection_across_processes.py` | 1 | AC-1 | `tests/integration/test_call_state_crash_injection_across_processes.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/21_rag/rag_05_03-logging.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004642 -->
