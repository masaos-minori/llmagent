## Goal
- Modify: return tuples from `_build_llm_client` and `_build_tool_executor`, delete the two result dataclasses, drop the `_build_audit_client` parameter, and correct the docstrings.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/factory.py`, with its companion tests.

## Assumptions
- `LlmClientResult`, `ToolExecutorResult`, `_build_audit_client` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/factory.py`
### Procedure
- Modify: return tuples from `_build_llm_client` and `_build_tool_executor`, delete the two result dataclasses, drop the `_build_audit_client` parameter, and correct the docstrings.
### Method
- Direct edit of the file.
### Details
- `REQ-002`: `factory.py` has no single-use result types or unused parameter and its docstrings match the wiring.

### Companion test files
- `tests/agent/test_agent_factory.py`
  - Procedure: Modify: unpack the tuple returned by `_build_tool_executor`.
  - Validation: the file's tests pass, or the file is gone when deleted.
- `tests/integration/test_audit_writer_roundtrip.py`
  - Procedure: Modify: call `_build_audit_client()` without arguments.
  - Validation: the file's tests pass, or the file is gone when deleted.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `rg -n 'LlmClientResult|ToolExecutorResult' scripts tests` finds nothing and the factory and audit round-trip tests pass.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-011055 | 20261224-011055 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-011055 | 20261224-011055 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-011055 | 20261224-011055 |  |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/done/20261223-234331_agentboot003_remove-dead-startup-code.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-000729_agentboot003_remove-dead-startup-code.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003311
- **Related target files**: `scripts/agent/factory.py`, `tests/agent/test_agent_factory.py`, `tests/integration/test_audit_writer_roundtrip.py`
