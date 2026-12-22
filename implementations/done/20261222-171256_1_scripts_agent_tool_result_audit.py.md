## Goal
Define the single shared tool-result length constant `TOOL_RESULT_MAX_CHARS` (new) (new, value 500) in `scripts/agent/tool_result_audit.py` and read it at the `record_transport_failure` slice (REQ-002; REQ-005, recorded value unchanged).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- UNK-02 proceeds with the Plan's recommendation: a module constant, not a config field.
- The constant lives here because `scripts/agent/tool_runner.py` already imports this module (`from agent.tool_result_audit import (...)`); the reverse import would create a cycle, and `shared/tool_constants.py` is MCP tool-name reference data.
- Document 2 imports the constant; this document lands first (earlier `seq`).

## Design decisions
- Public name without a leading underscore, because another module imports it; value stays 500, so the audit `error_msg` is byte-identical.
- Comment states the WHY once: the display threshold, the log cap, and the audit slice share one length so they cannot drift.

## Alternatives considered
N/A: the config-driven length (UNK-02 override) needs a field, validator, and registry entry beyond the Plan's scope.

## Implementation
### Target file
`scripts/agent/tool_result_audit.py`

### Procedure
- Add the module-level constant `TOOL_RESULT_MAX_CHARS` (new) `= 500` with a one-line WHY comment, after the imports and before the first function.
- Replace the `result.output[:500]` literal in `record_transport_failure` (`scripts/agent/tool_result_audit.py:154`) with `result.output[:TOOL_RESULT_MAX_CHARS]`.

### Method
- Two edits in one file; no signature, import, or behavior change.

### Details
- `rg "\[:500\]" scripts/agent` must then report only `http_lifecycle_health_checker.py` (a masked stderr cap, not a tool-result length; out of REQ-002).

## Compatibility considerations
N/A: the constant keeps its value; the audit `error_msg` length and content do not change.

## Security considerations
N/A: no input, path, or trust boundary changes; the audit record value stays 500 characters.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_tool_result_audit.py -q` (unchanged, must pass).
- `uv run ruff check scripts/agent/tool_result_audit.py`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/run_validation_gates.py`; diff-scoped coverage per `rules/toolchain.md` section 7 together with document 2.

## Completion criteria
- `TOOL_RESULT_MAX_CHARS` (new) exists with value 500; `record_transport_failure` reads it; `rg` shows no `[:500]` tool-result literal in `scripts/agent/tool_result_audit.py` (AC-2, AC-5).

## Out of Scope
- The emitter and its test (documents 2), the docs sentences (document 4), and the stderr cap in `http_lifecycle_health_checker.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Define `TOOL_RESULT_MAX_CHARS` (new) and use it in `record_transport_failure` | Completed | 20261222-195718 | 20261222-195718 | Files: scripts/agent/tool_result_audit.py |
| 2 | Run the validation sequence (`rules/toolchain.md`): `tests/agent/test_tool_result_audit.py`, ruff, mypy, fast gates | Completed | 20261222-195718 | 20261222-195718 | full suite + diff-cover pass; targeted test_tool_runner 128 passed; mypy/lint-imports/bandit/check_docstrings clean; docs checker No issues; gates: only expected detect_stale_references on the procedure itself (deleted symbol it describes) |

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
- **Requirement ID**: `REQ-002` (one shared length constant), `REQ-005` (audit record shape unchanged)
- **Source issue**: issues/20261221-025650_mcpcallrev002_tool-result-full-log.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-110131_mcpcallrev002_tool-result-full-log.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-171256
- **Related target files**: `scripts/agent/tool_result_audit.py`
