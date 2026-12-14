## Goal
`REQ-001`: define `AGENT_LOG_PATH` (new) next to `_PRODUCTION_LOG_PREFIX` in `scripts/shared/logger.py`.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- `shared` is a leaf layer (`.importlinter` `shared-is-leaf`); the constant imports nothing.
- The two docstring example lines of this module keep the literal: a docstring cannot reference a constant.

## Design decisions
- Public name without underscore, because agent modules import it.
- The value equals the current literal exactly.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives (per-package constants, a logger factory).

## Implementation
### Target file
`scripts/shared/logger.py`

### Procedure
Add one module-level constant to `scripts/shared/logger.py`.

### Method
Add `AGENT_LOG_PATH = "/opt/llm/logs/agent.log"` (new) directly after `_PRODUCTION_LOG_PREFIX = "/opt/llm/logs/"`, with a one-line comment saying it is the production agent log used by the startup modules. Do not change `_PRODUCTION_LOG_PREFIX`, `LOG_DIR_ENV` or the relativization function.

### Details
The diff of this file is the constant and its comment only (Plan AC-3).

## Compatibility considerations
Adding a public constant is backward compatible; the Plan's consumer scan found no symbol removed.

## Security considerations
N/A: the path value is unchanged; no input or credential handling.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run ruff check scripts/shared/logger.py && uv run mypy --no-namespace-packages && lint-imports`; `uv run pytest tests/shared/test_logger.py`.

## Completion criteria
- `AGENT_LOG_PATH` (new) exists, equals the literal and starts with `_PRODUCTION_LOG_PREFIX`.
- No handler, level or redaction code changed.

## Out of Scope
Docstring example lines, the entry-point-only contract wording (Plan UNK-01), a constants module (UNK-02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the constant (Method above) | Completed | 20261215-080030 | 20261215-080030 | REQ-001 constant added directly after _PRODUCTION_LOG_PREFIX with a one-line comment; the value equals the literal and starts with the prefix; the file diff is the comment and the constant only |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-080030 | 20261215-080030 | ruff, mypy, lint-imports, test_logger ruff format/check, mypy, lint-imports (10 contracts kept), tests/shared/test_logger.py 35 passed, run_validation_gates passes; plan step 1 stays open because its second sub-step is the value-and-prefix test owned by procedure 20261214-182850_08 |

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
- **Requirement ID**: `REQ-001` (the constant), `REQ-003` (routing unchanged)
- **Source issue**: issues/20261214-092811_startuprev005_centralize-agent-log-path.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-174702_startuprev005_centralize-agent-log-path.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-182850
- **Related target files**: `scripts/shared/logger.py`
