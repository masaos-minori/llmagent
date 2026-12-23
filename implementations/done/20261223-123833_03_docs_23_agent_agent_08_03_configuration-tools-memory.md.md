## Goal
- Extend the loop-limits sentence with `progress_stagnation_window`.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/23_agent/agent_08_03_configuration-tools-memory.md`.

## Assumptions
- `/reload` applies to the live configuration only the tool fields listed in the field registry; neither key is listed, as is true of other unlisted tool limits. The Issue requires the values in the reload candidate only.

## Design decisions
- Path A: one source file, one test file, one documentation sentence; no interface or schema change.
- No validator is added for `tool_empty_result_max_repeats`: its contract is `<= 0` disables.
- The agreement test reads the source with `ast` instead of patching builders, so it covers constructors in both modules, including `AgentConfig(...)`.
- Predictable fallout check: module sizes are far below the 32768 B gate; no inventory, tool, or generated block changes (no signature changes).

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/23_agent/agent_08_03_configuration-tools-memory.md`
### Procedure
- Extend the loop-limits sentence (`REQ-004`; `docs/23_agent/agent_08_03_configuration-tools-memory.md`).
### Method
- The key is configurable after the fix and is named nowhere in the configuration page.
### Details
- The key is configurable after the fix and is named nowhere in the configuration page.
- `REQ-004`: The tool configuration page names the stagnation window among the loop limits.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-4` (`REQ-004`): The page names `progress_stagnation_window`, and documentation gates pass.

## Out of Scope
- Guard logic in `tool_loop_guard.py`; defaults; `config/agent.toml`; registering these fields in the reload field registry.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261223-002421_startref001_tool-config-dropped-keys.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-013213_startref001_tool-config-dropped-keys.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-123833
- **Related target files**: `docs/23_agent/agent_08_03_configuration-tools-memory.md`
