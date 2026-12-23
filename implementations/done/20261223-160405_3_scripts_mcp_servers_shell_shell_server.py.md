## Goal
Importing the server loads the config file once (REQ-002, REQ-003).

## Scope
**Release unit**: policy-builder
- In scope: `scripts/mcp_servers/shell/shell_server.py`.
- Out of scope: Other module-level wiring.

## Assumptions
- No caller of `load_shell_policy` exists outside `shell_server.py` and `test_shell_mcp_service.py` (Plan consumer scan).
- A missing or invalid config must still fail at import: `shell_server` keeps `ShellConfig.load()` without a handler around it.

## Design decisions
- Build the enforced policy from the already loaded config object.

## Alternatives considered
N/A: keeping `load_shell_policy` as a wrapper was rejected because it would have no production caller.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_server.py`

### Procedure
Import `build_shell_policy` instead of `load_shell_policy` and build the service from it.

### Method
Edit the file.

### Details
- In the `shell_models` import replace `load_shell_policy` by `build_shell_policy`.
- `_service: ShellService = build_service(build_shell_policy(_cfg))`; `_cfg: ShellConfig = ShellConfig.load()` stays unwrapped.

## Compatibility considerations
A missing or invalid config fails at import as before.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/shell -q -p no:randomly -n logical`: pass.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-4`: one `ShellConfig.load` per import and a missing config still fails at import.

## Out of Scope
- Other module-level wiring.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-160528 | 20261223-160528 | Implemented; tests pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-160528 | 20261223-160528 | Implemented; tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-160528 | 20261223-160528 | Implemented; tests pass |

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
- **Requirement ID**: REQ-002, REQ-003
- **Source issue**: issues/20261223-004351_srvref006_shell-double-config-load.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-024612_srvref006_shell-double-config-load.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-160405
- **Related target files**: `scripts/mcp_servers/shell/shell_server.py`
