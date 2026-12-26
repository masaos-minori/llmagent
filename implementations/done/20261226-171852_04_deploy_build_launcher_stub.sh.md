## Goal
Create the build step of the stub (`REQ-006`: build from source into the staging directory).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new script.

## Assumptions
- A C compiler is on the build host.

## Design decisions
- Output is `<stage>/llmagent-stub`, stage as in `deploy/build_modules.sh` (`MODULES_STAGE_DIR`); an output under `/opt/llm` exits 1.
- Compile to a temporary file in the stage and rename it over the output.

## Alternatives considered
- A step inside `deploy/build_modules.sh`: rejected, the stub does not change with the packages.

## Implementation
### Target file
`deploy/build_launcher_stub.sh` (new)

### Procedure
1. Header comment, `set -euo pipefail`, resolve the stage, refuse `/opt/llm`, compile with `"${CC:-cc}" -O2 -Wall -Wextra -Werror`, rename, print the path.

### Method
- Follow the comment style of the other deploy scripts.

### Details
N/A: a few lines.

## Compatibility considerations
N/A: a new file.

## Security considerations
- The output is mode 0755.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `bash -n`; `uv run pytest tests/deploy/test_launcher_stub.py -q`.

## Completion criteria
- The script writes the binary and refuses `/opt/llm`.

## Out of Scope
- Placing the stub or its hard links (binmod003).

- `deploy/deploy.sh`, the service scripts, `/opt/llm`, `CommandValidator`, `config/agent.toml`, and the onefile builds (Plan Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the build script | Completed | 20261226-173338 | 20261226-173338 |  |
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
- **Requirement ID**: `REQ-006` (build step)
- **Source issue**: issues/20261226-134901_binmod002_launcher-stub-runtime-venv.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-171713_binmod002_launcher-stub-runtime-venv.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-171852
- **Related target files**: `deploy/build_launcher_stub.sh`
