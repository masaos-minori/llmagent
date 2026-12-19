## Goal

Make `scripts/agent/services/routing_drift.py` build its module-level logger from the named constant `AGENT_LOG_PATH` instead of duplicating the production path as a literal (REQ-001: single canonical form for this module).

## Scope
**Release unit**: N/A: not part of a release unit

- Two lines in `scripts/agent/services/routing_drift.py`: the `shared.logger` import and the module-level `Logger` construction.

## Assumptions

- `AGENT_LOG_PATH` equals the literal `"/opt/llm/logs/agent.log"` and the equality is pinned by `tests/shared/test_logger.py` `TestAgentLogPath::test_agent_log_path_is_production_agent_log`, so the change has no observable behavior change.
- Non-blocking caveat from the Plan's UNK-01 (owner decision on normalizing the other 6 literal-path modules): this document covers only `scripts/agent/services/routing_drift.py`; the other modules stay as they are.

## Design decisions

- Extend the existing `from shared.logger import Logger` line rather than adding a second import, keeping the module's import block unchanged in structure.
- No behavior change is intended: runtime log-dir override applies identically to both forms, so only the source form changes.

## Alternatives considered

N/A: single-line change prescribed by the issue; no design choice beyond using the constant.

## Implementation
### Target file
`scripts/agent/services/routing_drift.py`

### Procedure
Change the module to the canonical form.

### Method
- Extend the `shared.logger` import to include `AGENT_LOG_PATH`.
- Replace the literal path in the module-level `logger = Logger(...)` line with `AGENT_LOG_PATH`.

### Details
- Keep the line within the 88-character limit (`rules/coding.md`).
- No other line of the module is touched, including the drift detection logic.

## Compatibility considerations

N/A: no public contract, no persisted state, no config change; consumers of the module are unaffected.

## Security considerations

N/A: path constant, no secret or input handling.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Target File/Module | Testing Strategy | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/services/routing_drift.py` | Unit (existing tests) | `uv run pytest tests/agent/services/test_routing_drift.py tests/shared/test_logger.py` | Pass; no behavior change |
| Changed file | Lint gates | `uv run ruff format --check scripts/agent/services/routing_drift.py` and `uv run ruff check scripts/agent/services/routing_drift.py` | Clean |
| Changed lines coverage | Diff-scoped coverage (`rules/toolchain.md` section 7) | `uv run python tools/run_validation_gates.py --full` | Pass; the changed import and logger-construction lines execute at module import under the existing tests, so diff coverage reaches the section 7 threshold of 90 percent |

## Completion criteria

- The module passes `AGENT_LOG_PATH`, not the literal, to the module-level `Logger` construction.
- The existing module and logger tests pass unchanged; lint gates are clean.

## Out of Scope

- The other 6 `scripts/agent/` modules that still pass the literal path (Plan UNK-01, owner decision).
- Any change to the drift detection logic.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the two-line change per Procedure/Method/Details | Completed | 20261220-002436 | 20261220-002436 | Changed files: `scripts/agent/services/routing_drift.py` |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-003123 | 20261220-003123 | Targeted run: `tests/agent/services/test_routing_drift.py` + `tests/shared/test_logger.py` 43 passed; ruff clean; end-of-batch coverage run + diff-cover pending |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (use the named log-path constant in this module)
- **Source issue**: issues/done/20261219-215114_startuprev002_routing-drift-log-path.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-221729_startuprev002_routing-drift-log-path.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-230220
- **Related target files**: `scripts/agent/services/routing_drift.py`
