# Refactor scripts/shared: long functions, idiom, and error handling

## Priority
Medium

## Summary
Refactor scripts/shared without changing behavior.

## Background
`python-code-review` pass requested on 2026-12-24 with three criteria added to the earlier policy: split long functions and complex conditionals, use type hints and Python idiom, and make error handling explicit. Sites were measured at HEAD `fb87250b3` with `ruff check --preview --select C901,PLR0912,PLR0915,B904,S110,PTH,PERF,SIM,PLR2004,ANN401` and an AST line count (docstring excluded).

## Problem
Functions over 80 lines or over the complexity limits (split by responsibility):
- `scripts/shared/config_field_types.py`: 240 C901
- `scripts/shared/config_validator.py`: 226 C901
- `scripts/shared/http_transport.py`: 268 C901, 268 PLR0912, 268 (call, 140 lines)
- `scripts/shared/llm_reconnect.py`: 110 (stream, 84 lines)
- `scripts/shared/mcp_dedup.py`: 433 C901, 433 PLR0912
- `scripts/shared/mcp_dedup_claim.py`: 117 C901, 117 (_acquire_locked, 118 lines)
- `scripts/shared/mcp_health_contract.py`: 540 C901, 540 PLR0912, 727 C901

Error handling that drops the cause or swallows an exception:
- `scripts/shared/http_transport.py`: 373 B904, 379 B904, 388 B904
- `scripts/shared/llm_sse_stream.py`: 88 B904
- `scripts/shared/sse_parser.py`: 85 B904

Python idiom: pathlib, comprehensions, context managers, simpler conditions:
- `scripts/shared/execution_snapshot.py`: 134 PTH123, 235 PERF401
- `scripts/shared/mcp_dedup.py`: 317 PTH105, 491 PTH105, 495 PTH105
- `scripts/shared/runtime_tool_registry.py`: 296 SIM108
- `scripts/shared/sse_parser.py`: 72 SIM103
- `scripts/shared/token_counter.py`: 73 PERF401

Magic numbers to name:
- `scripts/shared/execution_snapshot.py`: 138 PLR2004

`Any` annotations to narrow where a concrete type exists:
- `scripts/shared/config_field_types.py`: 246 ANN401
- `scripts/shared/config_utils.py`: 61 ANN401, 62 ANN401
- `scripts/shared/config_validator.py`: 222 ANN401
- `scripts/shared/json_utils.py`: 170 ANN401
- `scripts/shared/llm_hot_config.py`: 55 ANN401
- `scripts/shared/logger.py`: 153 ANN401
- `scripts/shared/mcp_dedup_ledger.py`: 59 ANN401
- `scripts/shared/mcp_dedup_rows.py`: 149 ANN401
- `scripts/shared/otel_tracer.py`: 32 ANN401, 53 ANN401, 73 ANN401, 85 ANN401, 111 ANN401, 135 ANN401, 144 ANN401, 144 ANN401, 152 ANN401, 162 ANN401, 182 ANN401, 212 ANN401, 212 ANN401, 216 ANN401, 216 ANN401, 220 ANN401, 220 ANN401, 224 ANN401, 224 ANN401
- `scripts/shared/store_offload.py`: 32 ANN401, 32 ANN401

## Reason for Change
The owner asked for this pass; the sites above are harder to read, test, and diagnose than they need to be.

## Implementation Intent
Extract cohesive private helpers, chain causes, apply the idiom, and name constants. A site stays unchanged when the change would alter behavior, a public contract, or a test seam; the Plan records that reason.

## Target Files or Areas
- `scripts/shared/config_field_types.py`
- `scripts/shared/config_utils.py`
- `scripts/shared/config_validator.py`
- `scripts/shared/execution_snapshot.py`
- `scripts/shared/http_transport.py`
- `scripts/shared/json_utils.py`
- `scripts/shared/llm_hot_config.py`
- `scripts/shared/llm_reconnect.py`
- `scripts/shared/llm_sse_stream.py`
- `scripts/shared/logger.py`
- `scripts/shared/mcp_dedup.py`
- `scripts/shared/mcp_dedup_claim.py`
- `scripts/shared/mcp_dedup_ledger.py`
- `scripts/shared/mcp_dedup_rows.py`
- `scripts/shared/mcp_health_contract.py`
- `scripts/shared/otel_tracer.py`
- `scripts/shared/runtime_tool_registry.py`
- `scripts/shared/sse_parser.py`
- `scripts/shared/store_offload.py`
- `scripts/shared/token_counter.py`

## Required Changes
- Resolve each listed site, or record why it stays.
- Keep documentation that names a moved or removed symbol in step.

## Constraints
- No behavior change: exception types, messages, log text, return values, and ordering stay as they are.
- `TRY003`, `TRY004`, and `PLR0913` are not in scope: they would change exception types or signatures.

## Acceptance Criteria
- The listed checks report only the sites recorded as intentionally unchanged.
- Existing tests, ruff, mypy, and lint-imports pass.

## Testing Expectations
Existing tests of the listed modules, then the full suite and diff-cover.

## Documentation Impact
Update documents only where they name a moved or removed symbol.

## Out of Scope
- New features and behavior changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Read each site before changing it. Make the smallest change that resolves it.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-205530
- **Related target files**: `scripts/shared/config_field_types.py`, `scripts/shared/config_utils.py`, `scripts/shared/config_validator.py`, `scripts/shared/execution_snapshot.py`, `scripts/shared/http_transport.py`, `scripts/shared/json_utils.py`, `scripts/shared/llm_hot_config.py`, `scripts/shared/llm_reconnect.py`, `scripts/shared/llm_sse_stream.py`, `scripts/shared/logger.py`, `scripts/shared/mcp_dedup.py`, `scripts/shared/mcp_dedup_claim.py`, `scripts/shared/mcp_dedup_ledger.py`, `scripts/shared/mcp_dedup_rows.py`, `scripts/shared/mcp_health_contract.py`, `scripts/shared/otel_tracer.py`, `scripts/shared/runtime_tool_registry.py`, `scripts/shared/sse_parser.py`, `scripts/shared/store_offload.py`, `scripts/shared/token_counter.py`
