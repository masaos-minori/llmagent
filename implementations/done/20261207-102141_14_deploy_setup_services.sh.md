## Goal
Create the run directory, start the Writer before the Event Bus and gate on its readiness check (REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit
`deploy/setup_services.sh` only: a new marked Writer section before the Event Bus section and the sandbox override variables it reads.

## Assumptions
- The Plan's phases apply in order (protocol and configuration, server and entry point, client Writer and bindings, service scripts, documents, verification), so a row may rely on every earlier row of the Plan.
- The script starts resident processes in the background with a PID and a readiness loop (the Event Bus section is the pattern); there is no stop script, so shutdown order is documented in the deployment document and the Writer stops on SIGTERM by draining.
- Sandbox overrides follow the existing pattern (`DEPLOY_SCRIPTS`, `DEPLOY_DB`, `DEPLOY_LOGS`): add DEPLOY_RUN (default `/opt/llm/run`) and AUDIT_WRITER_START (default `1`, and only the exact value `0` skips the Writer section; production never sets it).
- The existing Event Bus sandbox test sets `AUDIT_WRITER_START=0` (its own Plan row); the new test extracts the marked section.

## Design decisions
- Wrap the new section in two marker comment lines (`# --- audit-writer:begin ---` and `# --- audit-writer:end ---`) so a test can extract and run it without running the rest of the script.
- Create the run directory with mode 0700 before starting the Writer; start `python -m audit_store.writer_main` under the same `uv run` flags as the Event Bus, logging to `audit_writer.log` in `DEPLOY_LOGS`.
- Gate on `python -m audit_store.writer_main --check` with the existing retry count and interval variables; on failure kill the Writer PID and exit 1 with a FATAL message naming the log.

## Alternatives considered
Starting the Writer from the Agent launch script was rejected: ADR-018 requires the Writer to start before the Agent and every MCP server, and the Event Bus section already shows the resident-service pattern.

## Implementation
### Target file
`deploy/setup_services.sh`
### Procedure
1. Near the other sandbox variables, add DEPLOY_RUN and AUDIT_WRITER_START with their defaults and comments.
2. Immediately before the Event Bus section, add the marked section: skip with a message when AUDIT_WRITER_START is `0`; otherwise create DEPLOY_RUN with mode 0700, start the Writer in the background, record AW_PID, and loop on the `--check` command up to the retry count.
3. On a failed gate or an exited process, print a FATAL message with the log path, kill the Writer and exit 1; on success print a ready line.
4. Leave the Event Bus section and the readiness gate functions unchanged.

### Method
Bash under `set -euo pipefail`; reuse `UV_PROD_FLAGS`, `DEPLOY_SCRIPTS`, `DEPLOY_LOGS`, `LLM_HEALTH_RETRIES` and `LLM_HEALTH_INTERVAL`; `kill -0` detects an exited process as the Event Bus loop does.

### Details
- The Writer's configuration path resolves through AUDIT_WRITER_CONFIG_PATH, then the deployed `/opt/llm/config/audit_writer.toml`, then the repository copy, mirroring the Event Bus config resolution.
- If the Event Bus gate later fails, the Writer keeps running (like the other resident services in this script); the failure message does not change.

## Compatibility considerations
The service start sequence gains one resident process; existing sandbox tests must disable it through the override (their own row). The Event Bus section is untouched.

## Security considerations
The run directory is owner-only (0700) and the Writer creates its socket 0600; the script prints no secret and logs to the existing log directory.

## Rollback considerations
N/A: revert the commit; a Writer already started by the script is stopped by the operator.

## Validation plan
- `bash -n deploy/setup_services.sh` and `shellcheck` if installed (record `Tool shellcheck not available` otherwise).
- `uv run pytest tests/deploy -q` after the test rows are applied.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The Writer section creates the run directory with mode 0700, starts the Writer before the Event Bus and aborts the script when the readiness check fails (REQ-007).
- The section is skippable only through the exact `AUDIT_WRITER_START=0` override (REQ-007).

## Out of Scope
- The Agent launch script and the deployment copy list (their own rows); a stop script.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261207-110826 | 20261207-110826 | validated: ruff, mypy, bandit, lint-imports, targeted tests, full suite (1 inherited failure outside this plan), diff-cover 98% |
| 2 | Add or update tests per Validation plan | Completed | 20261207-110826 | 20261207-110826 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261207-110826 | 20261207-110826 |  |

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
- **Requirement ID**: REQ-007 (create the run directory and start the Writer before the Event Bus)
- **Source issue**: `issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-095623_auditwriter001_audit-writer-process-ipc.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-102141
- **Related target files**: `deploy/setup_services.sh`
