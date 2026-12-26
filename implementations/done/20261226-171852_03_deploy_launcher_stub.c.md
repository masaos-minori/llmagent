## Goal
Create the launcher stub (`REQ-001`: exec the runtime interpreter on the dispatcher; `REQ-002`: name a missing path; `REQ-003`: isolate imports).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new C file.

## Assumptions
- Linux only: `/proc/self/exe` gives the hard-link path that was executed.

## Design decisions
- Root is the parent of the stub's directory; interpreter `<root>/venv/bin/python`; module directory `realpath(<root>/modules/current)` (Plan Design D1, D3).
- `execv` with `-I`, `-c`, a fixed bootstrap, the module directory, the stub path, and the caller's arguments (Plan Design D2).
- Every failure prints `llmagent-stub: <what>: <path>: <reason>` to stderr and exits 127.

## Alternatives considered
- A shell script: rejected, strict confinement and hard links need one native file and a script adds an interpreter.

## Implementation
### Target file
`deploy/launcher_stub.c` (new)

### Procedure
1. Read `/proc/self/exe`; fail on error or truncation.
2. Strip two path components to get the root.
3. Build the interpreter and module paths with length checks; require an executable interpreter and a module directory.
4. Build the argument vector and `execv`.

### Method
- No `system`, no `PATH` lookup, no environment reads.

### Details
- The bootstrap is `import sys;sys.path.insert(0,sys.argv.pop(1));from entrypoints.dispatch import launch;sys.exit(launch(sys.argv[1:]))`.

## Compatibility considerations
N/A: a new file.

## Security considerations
- `-I` ignores `PYTHON*` variables, the user site, and the working directory. The root comes only from the executed file's path.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/deploy/test_launcher_stub.py -q`.

## Completion criteria
- The stub compiles with `-Wall -Wextra -Werror` and the stub tests pass.

## Out of Scope
- Configuration parsing of any kind.

- `deploy/deploy.sh`, the service scripts, `/opt/llm`, `CommandValidator`, `config/agent.toml`, and the onefile builds (Plan Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the stub | Completed | 20261226-173338 | 20261226-173338 |  |
| 2 | Run the stub tests | Completed | 20261226-173338 | 20261226-173338 |  |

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
- **Requirement ID**: `REQ-001` (dispatch), `REQ-002` (missing path), `REQ-003` (isolation)
- **Source issue**: issues/20261226-134901_binmod002_launcher-stub-runtime-venv.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-171713_binmod002_launcher-stub-runtime-venv.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-171852
- **Related target files**: `deploy/launcher_stub.c`
