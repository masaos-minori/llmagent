## Goal
Create the provisioning script of the runtime venv (`REQ-005`: interpreter and locked packages under the root).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new script.

## Assumptions
- The host reaches the package index at deploy time (user decision 2026-12-26).

## Design decisions
- `LLMAGENT_ROOT` (new) (default `/opt/llm`) is the root; `SOURCE_ROOT` (default the repository) holds `pyproject.toml`, `uv.lock`, and `.python-version`.
- Steps and flags as in Plan Design D5; the interpreter found must lie under `<root>/python`.
- The check code is a quoted heredoc `VERIFY_PY` (new) run by the venv interpreter with `-I`: it compares the minor version with `.python-version` and requires every installed distribution name (normalized) to be in the exported requirement names.
- The venv is built in `<root>/venv.new` from empty and swapped in only after the check, so no file of an earlier venv survives and a failure keeps the current one. `umask 022`, an ownership check, and `chmod go-w` cover `<root>` itself; `chmod -R go-w` covers the new venv and `<root>/python` before the check. (Correction from the independent verification.)

## Alternatives considered
- A step inside `deploy/deploy.sh`: left to binmod004 (Plan Assumptions).

## Implementation
### Target file
`deploy/provision_runtime_venv.sh` (new)

### Procedure
1. Header, `set -euo pipefail`, resolve roots, require `uv`.
2. `uv python install --no-bin` and `uv python find --managed-python` with `UV_PYTHON_INSTALL_DIR` (new).
3. `uv sync --frozen --no-dev --no-install-project --python <found>` with `UV_PROJECT_ENVIRONMENT` and `UV_LINK_MODE=copy`, from `SOURCE_ROOT`.
4. `uv export --frozen --no-dev --no-emit-project --no-hashes --no-header --no-annotate` to a temporary file, run the check, remove the file.
5. Remove group and world write permission and print the venv path.

### Method
- `UV_SYSTEM_CERTS` defaults to true as in the other deploy scripts.

### Details
- A requirement line may carry a marker or a version: take the name before the first of space, `=`, `;`, `[`, `<`, `>`, `@`.

## Compatibility considerations
N/A: a new file.

## Security considerations
- Copy link mode keeps the venv independent of the user's cache.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `bash -n`; `uv run pytest tests/deploy/test_provision_runtime_venv.py -q`; one run into a temporary root (Plan Phase 3).

## Completion criteria
- The tests pass and a temporary root is provisioned on this host.

## Out of Scope
- Writing under `/opt/llm` in this cycle.

- `deploy/deploy.sh`, the service scripts, `/opt/llm`, `CommandValidator`, `config/agent.toml`, and the onefile builds (Plan Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the script | Completed | 20261226-173338 | 20261226-173338 |  |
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
- **Requirement ID**: `REQ-005` (provisioning)
- **Source issue**: issues/20261226-134901_binmod002_launcher-stub-runtime-venv.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-171713_binmod002_launcher-stub-runtime-venv.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-171852
- **Related target files**: `deploy/provision_runtime_venv.sh`
