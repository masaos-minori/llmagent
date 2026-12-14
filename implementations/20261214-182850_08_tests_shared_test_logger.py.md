## Goal
`REQ-001`, `REQ-003`: pin the value of `AGENT_LOG_PATH` and its place under the production prefix with one test.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- No existing test mentions `agent.log`; the new test is the only evidence for the constant's value.
- The Plan lists this test as T-001.

## Design decisions
- One small test function in the existing module, no fixture.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives (per-package constants, a logger factory).

## Implementation
### Target file
`tests/shared/test_logger.py`

### Procedure
Add one test and the constant to the import list of `tests/shared/test_logger.py`.

### Method
Add `AGENT_LOG_PATH` to the `from shared.logger import (...)` list (keep it sorted for ruff). Add a test `test_agent_log_path_is_production_agent_log` (new) in a new class `TestAgentLogPath` (new), or as a function next to `TestLoggerInit`, asserting `AGENT_LOG_PATH == "/opt/llm/logs/agent.log"` and `AGENT_LOG_PATH.startswith(_PRODUCTION_LOG_PREFIX)` (import `_PRODUCTION_LOG_PREFIX` from `shared.logger` as well).

### Details
Run the test before seq 01 is implemented only to confirm it fails with ImportError; it passes once the constant exists.

## Compatibility considerations
Test-only addition; no existing test changes.

## Security considerations
N/A: the path value is unchanged; no input or credential handling.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/shared/test_logger.py`; `uv run ruff check tests/shared/test_logger.py`.

## Completion criteria
- The new test passes and the existing nodes are unchanged.

## Out of Scope
Tests for the six agent modules (covered by their existing tests and the `rg` scan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the test and imports (Method above) | Pending | — | — | REQ-001, REQ-003 |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | pytest and ruff of the file |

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
- **Requirement ID**: `REQ-001`, `REQ-003` (value and prefix pinned)
- **Source issue**: issues/20261214-092811_startuprev005_centralize-agent-log-path.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-174702_startuprev005_centralize-agent-log-path.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-182850
- **Related target files**: `tests/shared/test_logger.py`
