## Goal
Track `llmctl` and `eventbus`.

## Scope
**Release unit**: N/A: not part of a release unit
- `tools/manage_binaries.py` only, for `REQ-001` of the Plan.

## Assumptions
- Overlapping frozen Plans edit other parts of the shared files (recorded in the Plan's Assumptions); re-read the file before editing.

## Design decisions
- Follow the Plan's Design section.

## Alternatives considered
N/A: decided in the Plan's Design section

## Implementation
### Target file
`tools/manage_binaries.py`
### Procedure
Extend `BINARY_SOURCES`; redefine `_MCP_NAMES`.
### Method
Add two entries after the MCP entries.
### Details
- `llmctl`: `scripts/agent/`, `scripts/audit_store/`, `scripts/db/`, `scripts/eventbus/`, `scripts/rag/`, `scripts/shared/`, `scripts/mcp_servers/*.py`, `deploy/build_llmctl_binary.sh`, `pyproject.toml`, `uv.lock`.
- `eventbus`: `scripts/eventbus/`, `scripts/shared/`, `deploy/build_eventbus_binary.sh`, `pyproject.toml`, `uv.lock`.
- `_MCP_NAMES`: names starting with `mcp_`; `_unit_sources` returns a non-MCP name's own entry.
- Update the module docstring where it says the binaries are the agent and the MCP servers.

## Compatibility considerations
N/A: no public contract; deployment tooling; see the Plan Risks

## Security considerations
N/A: no input or secret is handled

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/tools/test_manage_binaries.py tests/tools/test_build_binaries_script.py tests/deploy`

## Completion criteria
- The check and the record cover thirteen names.

## Out of Scope
- Every other file; running a build or a deployment on the host.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-155946 | 20261226-155946 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261226-155946 | 20261226-155946 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-155946 | 20261226-155946 |  |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261226-113129_flowfix003_deploy-completion-check.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-154811_flowfix003_deploy-completion-check.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-154828
- **Related target files**: `tools/manage_binaries.py`
