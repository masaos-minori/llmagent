## Goal
- Shared code chains causes, uses idiom, and splits long functions.

## Priority
Low

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: `TRY003`, `TRY004`, `PLR0913`; sites kept unchanged: none.
- **Dependencies**: N/A: none

## Background
Sites were measured with ruff and an AST line count; see the source Issue.

## Problem
Long functions, idiom gaps, and dropped exception causes listed in the source Issue.

## Reason for Change
The owner asked to split long functions, apply Python idiom and type hints, make error handling explicit, and merge small files.

## Implementation Intent
Extract private helpers, chain causes, apply idiom, name constants; keep behavior.

## Requirements
- `REQ-001`: Each listed site is resolved or recorded as intentionally unchanged, with no behavior change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/config_field_types.py` | Refactor config_field_types.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/shared/config_utils.py` | Refactor config_utils.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/shared/config_validator.py` | Refactor config_validator.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/shared/execution_snapshot.py` | Refactor execution_snapshot.py | Name the constant. Use a comprehension or extend. Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/shared/http_transport.py` | Refactor http_transport.py | Chain the exception cause. Split `call` into request and error mapping. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/shared/json_utils.py` | Refactor json_utils.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/shared/llm_hot_config.py` | Refactor llm_hot_config.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/shared/llm_reconnect.py` | Refactor llm_reconnect.py | Split `stream`. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/shared/llm_sse_stream.py` | Refactor llm_sse_stream.py | Chain the exception cause. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/shared/logger.py` | Refactor logger.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/shared/mcp_dedup.py` | Refactor mcp_dedup.py | Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/shared/mcp_dedup_claim.py` | Refactor mcp_dedup_claim.py | Split `_acquire_locked`. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/shared/mcp_dedup_ledger.py` | Refactor mcp_dedup_ledger.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/shared/mcp_dedup_rows.py` | Refactor mcp_dedup_rows.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/shared/otel_tracer.py` | Refactor otel_tracer.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/shared/runtime_tool_registry.py` | Refactor runtime_tool_registry.py | Apply the flatter idiom. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/shared/sse_parser.py` | Refactor sse_parser.py | Apply the flatter idiom. Chain the exception cause. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/shared/store_offload.py` | Refactor store_offload.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/shared/token_counter.py` | Refactor token_counter.py | Use a comprehension or extend. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/config_field_types.py` | Current behavior | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Tests under `tests` pass and the static gates are clean.

## Tests
- `REQ-001`: Existing tests: `tests`.

## Documentation Impact
N/A: no documented name moves.

## Assumptions
- Implementation result: get_typed and Logger.__getattr__ keep Any.
- Existing tests pin the behavior of the refactored code.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/config_field_types.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/shared/config_utils.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/shared/config_validator.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/shared/execution_snapshot.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/shared/http_transport.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/shared/json_utils.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/shared/llm_hot_config.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/shared/llm_reconnect.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/shared/llm_sse_stream.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/shared/logger.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/shared/mcp_dedup.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/shared/mcp_dedup_claim.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/shared/mcp_dedup_ledger.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/shared/mcp_dedup_rows.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/shared/otel_tracer.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/shared/runtime_tool_registry.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/shared/sse_parser.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/shared/store_offload.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/shared/token_counter.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |

## Design
Sites read at HEAD. Kept unchanged: none.

## Implementation steps
1. **Phase 1: Refactor**
   - [x] Refactor config_field_types.py (`scripts/shared/config_field_types.py`; REQ-001)
   - [x] Refactor config_utils.py (`scripts/shared/config_utils.py`; REQ-001)
   - [x] Refactor config_validator.py (`scripts/shared/config_validator.py`; REQ-001)
   - [x] Refactor execution_snapshot.py (`scripts/shared/execution_snapshot.py`; REQ-001)
   - [x] Refactor http_transport.py (`scripts/shared/http_transport.py`; REQ-001)
   - [x] Refactor json_utils.py (`scripts/shared/json_utils.py`; REQ-001)
   - [x] Refactor llm_hot_config.py (`scripts/shared/llm_hot_config.py`; REQ-001)
   - [x] Refactor llm_reconnect.py (`scripts/shared/llm_reconnect.py`; REQ-001)
   - [x] Refactor llm_sse_stream.py (`scripts/shared/llm_sse_stream.py`; REQ-001)
   - [x] Refactor logger.py (`scripts/shared/logger.py`; REQ-001)
   - [x] Refactor mcp_dedup.py (`scripts/shared/mcp_dedup.py`; REQ-001)
   - [x] Refactor mcp_dedup_claim.py (`scripts/shared/mcp_dedup_claim.py`; REQ-001)
   - [x] Refactor mcp_dedup_ledger.py (`scripts/shared/mcp_dedup_ledger.py`; REQ-001)
   - [x] Refactor mcp_dedup_rows.py (`scripts/shared/mcp_dedup_rows.py`; REQ-001)
   - [x] Refactor otel_tracer.py (`scripts/shared/otel_tracer.py`; REQ-001)
   - [x] Refactor runtime_tool_registry.py (`scripts/shared/runtime_tool_registry.py`; REQ-001)
   - [x] Refactor sse_parser.py (`scripts/shared/sse_parser.py`; REQ-001)
   - [x] Refactor store_offload.py (`scripts/shared/store_offload.py`; REQ-001)
   - [x] Refactor token_counter.py (`scripts/shared/token_counter.py`; REQ-001)
2. **Phase 2: Deployment and verification**
   - [x] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests -q` | No new failure | Passing at HEAD before the change |
| Static gates | Static | `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No finding | Clean at HEAD fb87250b3 |
| Coverage of changed lines | Unit | `rules/toolchain.md` section 7 (`diff-cover`) | Meets that section's threshold | Recorded at the full-suite run |

## Risks
- **Risk**: A refactor changes behavior → **Mitigation**: keep messages, exception types, and ordering; run the existing tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Refactor | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Deployment and verification | Completed | 2026-12-24 | 2026-12-24 | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| 20261224-212547_01_scripts_shared_config_field_types.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212547_02_scripts_shared_config_utils.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212547_03_scripts_shared_config_validator.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212547_04_scripts_shared_execution_snapshot.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212547_05_scripts_shared_http_transport.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212547_06_scripts_shared_json_utils.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212547_07_scripts_shared_llm_hot_config.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212547_08_scripts_shared_llm_reconnect.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212547_09_scripts_shared_llm_sse_stream.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212547_10_scripts_shared_logger.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212547_11_scripts_shared_mcp_dedup.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212547_12_scripts_shared_mcp_dedup_claim.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212547_13_scripts_shared_mcp_dedup_ledger.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212547_14_scripts_shared_mcp_dedup_rows.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212547_15_scripts_shared_otel_tracer.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212547_16_scripts_shared_runtime_tool_registry.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212547_17_scripts_shared_sse_parser.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212547_18_scripts_shared_store_offload.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212547_19_scripts_shared_token_counter.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-205530_r2lib001_sharedlib-code-quality.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-212546
- **Evidence revision**: 2c736be90b5f022f54f5176e8a211eb8f2cb78db
- **Related target files**: `scripts/shared/config_field_types.py`, `scripts/shared/config_utils.py`, `scripts/shared/config_validator.py`, `scripts/shared/execution_snapshot.py`, `scripts/shared/http_transport.py`, `scripts/shared/json_utils.py`, `scripts/shared/llm_hot_config.py`, `scripts/shared/llm_reconnect.py`, `scripts/shared/llm_sse_stream.py`, `scripts/shared/logger.py`, `scripts/shared/mcp_dedup.py`, `scripts/shared/mcp_dedup_claim.py`, `scripts/shared/mcp_dedup_ledger.py`, `scripts/shared/mcp_dedup_rows.py`, `scripts/shared/otel_tracer.py`, `scripts/shared/runtime_tool_registry.py`, `scripts/shared/sse_parser.py`, `scripts/shared/store_offload.py`, `scripts/shared/token_counter.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/config_field_types.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/config_utils.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/config_validator.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/execution_snapshot.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/http_transport.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/json_utils.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/llm_hot_config.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/llm_reconnect.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/llm_sse_stream.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/logger.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/mcp_dedup.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/mcp_dedup_claim.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/mcp_dedup_ledger.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/mcp_dedup_rows.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/otel_tracer.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/runtime_tool_registry.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/sse_parser.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/store_offload.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/token_counter.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-212547 -->
