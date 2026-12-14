## Goal
`REQ-002`: pass `AGENT_LOG_PATH` instead of the literal at the `Logger(__name__, ...)` construction of `scripts/agent/startup_validation.py`.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Overlap judgment (Plan Assumptions): sequencing dependency with the startuprev001 and startuprev004 Plans on this file; this document cites statements, not line numbers, because those Plans shift lines. Both archived Plans are reported Ready; their code changes may land before or after, and the edit below is the same either way.
- `AGENT_LOG_PATH` is defined by the seq 01 procedure (`scripts/shared/logger.py`).

## Design decisions
- Change only the path argument; keep the construction scope as is (module level once the startuprev004 procedure has run; if `check_services()` still builds the logger inside the method, substitute there and keep its scope; do not move it).

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives (per-package constants, a logger factory).

## Implementation
### Target file
`scripts/agent/startup_validation.py`

### Procedure
Edit the import line and the `Logger(__name__, "/opt/llm/logs/agent.log")` call in `scripts/agent/startup_validation.py`.

### Method
1. Extend the existing top-level `from shared.logger import Logger` line to `from shared.logger import AGENT_LOG_PATH, Logger`.
2. Replace the literal argument of the `Logger(__name__, "/opt/llm/logs/agent.log")` call with `AGENT_LOG_PATH`.
3. Run `rg -F '"/opt/llm/logs/agent.log"' scripts/agent/startup_validation.py`; expect no match.

### Details
Do not move the construction between module and function level, rename the logger, or touch handlers, levels or redaction. If the startuprev004 change has not landed, the construction is method-local with a function-local import; extend that local import instead.

## Compatibility considerations
No behavior change: the constant equals the literal, so `Logger`'s `LLMAGENT_LOG_DIR` relativization sees the same string.

## Security considerations
N/A: the path value is unchanged; no input or credential handling.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run ruff check scripts/agent/startup_validation.py && uv run mypy --no-namespace-packages && lint-imports`; `uv run pytest tests/shared/test_logger.py` and the module's own tests; `rg -F '"/opt/llm/logs/agent.log"' scripts/agent/startup_validation.py` matches nothing.

## Completion criteria
- `scripts/agent/startup_validation.py` contains no copy of the literal and imports `AGENT_LOG_PATH` from `shared.logger`.
- Its existing tests pass unchanged.

## Out of Scope
The six runtime-path modules, the log location, and the logging port.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extend the import and substitute the path argument (Method 1-3) | Completed | 20261215-080627 | 20261215-080627 | REQ-002 the startuprev004 change had already landed, so the construction is module level at line 38 with a module-level import at line 24; Method 1 and 2 applied as written and the assumed alternative of a function-local import did not apply; rg -F finds no literal copy |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-080627 | 20261215-080627 | ruff, mypy, lint-imports, tests ruff format/check, mypy, lint-imports (10 kept), bandit, module size, check_mock_patch_targets, run_validation_gates pass; tests/shared/test_logger.py plus the module tests 142 passed unchanged; plan step 2 stays open until the remaining three sites are substituted |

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
- **Related target files**: `scripts/agent/startup_validation.py`
