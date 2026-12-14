## Goal
`REQ-002`: pass `AGENT_LOG_PATH` instead of the literal at the `Logger(__name__, ...)` construction of `scripts/agent/shared/retry_helper.py`.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Overlap judgment (Plan Assumptions): sequencing dependency with the startuprev001 and startuprev004 Plans on this file; this document cites statements, not line numbers, because those Plans shift lines. Both archived Plans are reported Ready; their code changes may land before or after, and the edit below is the same either way.
- `AGENT_LOG_PATH` is defined by the seq 01 procedure (`scripts/shared/logger.py`).

## Design decisions
- Change only the path argument; keep the construction scope as is (function-local).

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives (per-package constants, a logger factory).

## Implementation
### Target file
`scripts/agent/shared/retry_helper.py`

### Procedure
Edit the import line and the `Logger(__name__, "/opt/llm/logs/agent.log")` call in `scripts/agent/shared/retry_helper.py`.

### Method
1. Extend the existing function-local `from shared.logger import Logger` line inside `retry_once_with_delay` to `from shared.logger import AGENT_LOG_PATH, Logger`.
2. Replace the literal argument of the `Logger(__name__, "/opt/llm/logs/agent.log")` call with `AGENT_LOG_PATH`.
3. Run `rg -F '"/opt/llm/logs/agent.log"' scripts/agent/shared/retry_helper.py`; expect no match.

### Details
Do not move the construction between module and function level, rename the logger, or touch handlers, levels or redaction. 

## Compatibility considerations
No behavior change: the constant equals the literal, so `Logger`'s `LLMAGENT_LOG_DIR` relativization sees the same string.

## Security considerations
N/A: the path value is unchanged; no input or credential handling.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run ruff check scripts/agent/shared/retry_helper.py && uv run mypy --no-namespace-packages && lint-imports`; `uv run pytest tests/shared/test_logger.py` and the module's own tests; `rg -F '"/opt/llm/logs/agent.log"' scripts/agent/shared/retry_helper.py` matches nothing.

## Completion criteria
- `scripts/agent/shared/retry_helper.py` contains no copy of the literal and imports `AGENT_LOG_PATH` from `shared.logger`.
- Its existing tests pass unchanged.

## Out of Scope
The six runtime-path modules, the log location, and the logging port.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extend the import and substitute the path argument (Method 1-3) | Completed | 20261215-081105 | 20261215-081105 | REQ-002 the function-local import inside retry_once_with_delay is extended to from shared.logger import AGENT_LOG_PATH, Logger at line 43 and the function-local construction path argument replaced at line 45; construction stays function-local; rg -F finds no literal copy |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-081105 | 20261215-081105 | ruff, mypy, lint-imports, tests ruff format/check, mypy, lint-imports (10 kept), bandit, run_validation_gates pass; tests/shared/test_logger.py, tests/agent/test_retry_helper.py and tests/agent/test_startup_mcp_lifecycle.py 66 passed unchanged, no test change needed; this was the last of the six construction sites, so plan step 2 is completed and the AC-2 scan over the six startup-path files now matches nothing |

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
- **Requirement ID**: `REQ-002` (use the constant), `REQ-003` (routing unchanged)
- **Source issue**: issues/20261214-092811_startuprev005_centralize-agent-log-path.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-174702_startuprev005_centralize-agent-log-path.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-182850
- **Related target files**: `scripts/agent/shared/retry_helper.py`
