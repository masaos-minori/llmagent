## Goal
Test the launch function (`REQ-004`: invocation path).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: new tests only.

## Assumptions
- Existing tests stay unchanged.

## Design decisions
- Record the order of the `shared.runtime_paths` import and the `run` call with `monkeypatch`.

## Alternatives considered
N/A: unit tests.

## Implementation
### Target file
`tests/entrypoints/test_entrypoints_dispatch.py`

### Procedure
1. Add a test that `launch` (new) with `["/x/bin/mcp_git", "--a"]` imports `shared.runtime_paths` first, then calls `run("mcp_git", ["--a"])`, returns its code, and leaves `sys.argv[0]` equal to the path.

### Method
- Restore `sys.argv` through `monkeypatch`.

### Details
N/A: one test.

## Compatibility considerations
N/A: test code.

## Security considerations
N/A: test code.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/entrypoints -q`.

## Completion criteria
- The test passes.

## Out of Scope
- Other tests.

- `deploy/deploy.sh`, the service scripts, `/opt/llm`, `CommandValidator`, `config/agent.toml`, and the onefile builds (Plan Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the test | Completed | 20261226-173338 | 20261226-173338 |  |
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
- **Requirement ID**: `REQ-004` (invocation path)
- **Source issue**: issues/20261226-134901_binmod002_launcher-stub-runtime-venv.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-171713_binmod002_launcher-stub-runtime-venv.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-171852
- **Related target files**: `tests/entrypoints/test_entrypoints_dispatch.py`
