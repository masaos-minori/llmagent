## Goal
The policy is built from a given config and the file is not loaded a second time (REQ-001).

## Scope
**Release unit**: policy-builder
- In scope: `scripts/mcp_servers/shell/shell_models.py`.
- Out of scope: Sandbox and allowlist behavior, config keys and defaults.

## Assumptions
- No caller of `load_shell_policy` exists outside `shell_server.py` and `test_shell_mcp_service.py` (Plan consumer scan).
- A missing or invalid config must still fail at import: `shell_server` keeps `ShellConfig.load()` without a handler around it.

## Design decisions
- Build the enforced policy from the already loaded config object.

## Alternatives considered
N/A: keeping `load_shell_policy` as a wrapper was rejected because it would have no production caller.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_models.py`

### Procedure
Replace `load_shell_policy()` with `build_shell_policy(cfg: ShellConfig) -> ShellPolicy` (new).

### Method
Edit the file.

### Details
The body is today's `ShellPolicy(...)` construction from the config fields; drop the `cfg = ShellConfig.load()` line and take `cfg` as the parameter; docstring: `Build the enforced ShellPolicy from an already loaded ShellConfig.` `rg -nw load_shell_policy scripts tests docs` returns nothing after the other rows.

### Companion test files
- `tests/mcp_servers/shell/test_shell_mcp_service.py`
  - Procedure: Rename `TestLoadShellPolicy` to `TestBuildShellPolicy` (new), import `build_shell_policy` (new) instead of `load_shell_policy`, build the policy with `build_shell_policy(fake_cfg)` (drop the `ShellConfig.load` patch) keeping the same assertions, and add a test that runs a fresh interpreter which wraps `ShellConfig.load` with a counter and replaces `mcp_servers.shell.shell_service.build_service` with a stub before importing `mcp_servers.shell.shell_server`, then asserts exactly one load (use `isolated_subprocess_env`, `PYTHONPATH`, `LLMAGENT_LOG_DIR`, and the shell auth token variable as the neighboring subprocess tests do) so hosts without `firejail` can run it.
  - Validation: `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q -p no:randomly`: pass.

## Compatibility considerations
Field values are identical for the same config.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/shell -q -p no:randomly -n logical`: pass.
- `uv run mypy scripts/mcp_servers/shell/shell_models.py`: no issue.
- `uv run python tools/check_module_size.py`: ok.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-2`, `AC-3`: same field values for the same config and no `load_shell_policy` remains.

## Out of Scope
- Sandbox and allowlist behavior, config keys and defaults.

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261223-004351_srvref006_shell-double-config-load.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-024612_srvref006_shell-double-config-load.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-160405
- **Related target files**: `scripts/mcp_servers/shell/shell_models.py`, `tests/mcp_servers/shell/test_shell_mcp_service.py`
