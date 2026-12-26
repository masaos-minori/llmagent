## Goal
Test the stub end to end (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-006`: dispatch, missing paths, isolation, build step).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new test module.

## Assumptions
- `cc` is available in CI and on this host; `venv/bin/python` may be a link to the test interpreter.

## Design decisions
- Build once per module with the build script; assemble a temporary root per test with a hard link per program name and a recording `entrypoints` package.

## Alternatives considered
N/A: integration tests of one binary.

## Implementation
### Target file
`tests/deploy/test_launcher_stub.py` (new)

### Procedure
1. Test invocation path, arguments, exit status, and that the running executable is the interpreter.
2. Test a missing interpreter and a missing module directory (127, path in stderr).
3. Test that a module planted through `PYTHONPATH` or the working directory is not imported.
4. Test that `current` as a symlink is resolved to its target in `sys.path`.
5. Test `CommandValidator` in strict mode accepts the hard-linked name with `LLMAGENT_BINARY_DIR` set to the temporary bin directory.
6. Test the build script refuses a stage under `/opt/llm`.

### Method
- The recording dispatcher prints JSON of its arguments, `sys.path`, and `/proc/self/exe`.

### Details
- The binary directory must not be group- or world-writable for the validator.

## Compatibility considerations
N/A: test code.

## Security considerations
N/A: test code.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/deploy/test_launcher_stub.py -q`.

## Completion criteria
- Every case passes.

## Out of Scope
- A real provisioned venv (Plan Phase 3).

- `deploy/deploy.sh`, the service scripts, `/opt/llm`, `CommandValidator`, `config/agent.toml`, and the onefile builds (Plan Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the tests | Completed | 20261226-173338 | 20261226-173338 |  |
| 2 | Run the tests | Completed | 20261226-173338 | 20261226-173338 |  |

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
- **Requirement ID**: `REQ-001` (dispatch), `REQ-002` (missing path), `REQ-003` (isolation), `REQ-006` (build step)
- **Source issue**: issues/20261226-134901_binmod002_launcher-stub-runtime-venv.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-171713_binmod002_launcher-stub-runtime-venv.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-171852
- **Related target files**: `tests/deploy/test_launcher_stub.py`
