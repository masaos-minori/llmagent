## Goal
Add the function the launcher stub calls (`REQ-004`: keep the install directories of compiled modules correct).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `launch` (new) in `scripts/entrypoints/dispatch.py`; `run` and `main` keep their contracts.

## Assumptions
- `shared.runtime_paths` computes the compiled config, registry, and repository roots from `sys.argv[0]` at import (Plan Reference Files).

## Design decisions
- `launch` (new) takes `[invocation path, *args]`, sets `sys.argv` to that list, imports `shared.runtime_paths` with `importlib.import_module`, then returns `run(Path(path).name, args)` (Plan Design D4).

## Alternatives considered
- Changing `shared.runtime_paths` to read an environment variable: rejected, the stub must take no configuration from the environment.

## Implementation
### Target file
`scripts/entrypoints/dispatch.py`

### Procedure
1. Add `from pathlib import Path` and `launch` (new) after `run`, with a docstring naming the stub as the caller.

### Method
- Keep the import of `shared.runtime_paths` inside the function, so importing the dispatcher loads no other first-party package.

### Details
- An empty argument list is a programming error of the caller and needs no handling: the stub always passes its path.

## Compatibility considerations
N/A: a new function.

## Security considerations
- The path comes from the stub (`/proc/self/exe`), not from the caller's arguments.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/entrypoints -q`.

## Completion criteria
- `launch` (new) runs the program named by the base name with `sys.argv[0]` equal to the path.

## Out of Scope
- The stub itself.

- `deploy/deploy.sh`, the service scripts, `/opt/llm`, `CommandValidator`, `config/agent.toml`, and the onefile builds (Plan Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the launch function | Completed | 20261226-173338 | 20261226-173338 |  |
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
- **Related target files**: `scripts/entrypoints/dispatch.py`
