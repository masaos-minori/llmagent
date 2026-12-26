## Goal
Cover the two new names and the script behavior.

## Scope
**Release unit**: N/A: not part of a release unit
- `tests/tools/test_manage_binaries.py` only, for `REQ-001`, `REQ-002`, `REQ-003` of the Plan.

## Assumptions
- Overlapping frozen Plans edit other parts of the shared files (recorded in the Plan's Assumptions); re-read the file before editing.

## Design decisions
- Follow the Plan's Design section.

## Alternatives considered
N/A: decided in the Plan's Design section

## Implementation
### Target file
`tests/tools/test_manage_binaries.py`
### Procedure
Update the name tests and add tests.
### Method
Separate the MCP names from the others by prefix.
### Details
- `_MCP_NAMES` by prefix. Build the unit fixture from the agent and MCP names only.
- The build entries equal the agent and MCP sources; the deploy arrays together equal every source.
- Add: an eventbus change marks `eventbus` and `llmctl` stale and no MCP name.
- Add: `--rollback` of both tool scripts restores the build info.
- Add: in the deploy script the check precedes the first `mkdir -p` and `--strict` is the default.

## Compatibility considerations
N/A: no public contract; deployment tooling; see the Plan Risks

## Security considerations
N/A: no input or secret is handled

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/tools/test_manage_binaries.py tests/tools/test_build_binaries_script.py tests/deploy`

## Completion criteria
- The tests pass.

## Out of Scope
- Every other file; running a build or a deployment on the host.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-155946 | 20261226-155946 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-155946 | 20261226-155946 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: issues/20261226-113129_flowfix003_deploy-completion-check.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-154811_flowfix003_deploy-completion-check.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-154828
- **Related target files**: `tests/tools/test_manage_binaries.py`
