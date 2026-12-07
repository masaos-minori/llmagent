## Goal
Document the Audit Writer in the deployment guide: start order, run directory, readiness check and the configuration copy (REQ-008). Documentation-only.

## Scope
**Release unit**: N/A: not part of a release unit
Section 2.3 (Starting Services) and the summary table of what needs a restart after a deploy, in one document.

## Assumptions
- The Plan's phases apply in order, so the documents are edited after the code and scripts they describe exist.
- Current behavior to state: the Audit Writer is a separate process (`scripts/audit_store/writer_main.py`) that is the only writer of audit.sqlite, serves a Unix domain socket at a fixed path, authenticates callers by kernel peer credentials against an allow-list, queues appends in a bounded queue and answers a typed queue-full reply when it overflows, acknowledges an event only after its commit, and refuses to start on a missing, drifted or corrupt store without migrating or recreating it; its own settings are in `config/audit_writer.toml`; it starts before the Event Bus and the Agent and stops after them; the audit query interface is still not implemented (NC-004).
- Facts from the Plan's service script rows: the service script creates the run directory with mode 0700, starts the Writer before the Event Bus, gates on a readiness check, and aborts when the check fails; the Agent launch script refuses to start when the Writer is unreachable; there is no stop script, so the Writer is stopped by the operator after the Agent and the MCP servers, and it drains on SIGTERM; `config/audit_writer.toml` is copied by the deployment script.

## Design decisions
- State the order and the failure behavior; do not restate script internals or retry counts.

## Alternatives considered
N/A: the Plan prescribes documenting the running Writer in current-behavior wording.

## Implementation
### Target file
`docs/90_deployment/deployment_01_deployment.md`
### Procedure
1. In section 2.3, add that `deploy/setup_services.sh` also creates the run directory and starts the Audit Writer first, and that the Event Bus starts only after the Writer check passes.
2. Add the stop-order sentence (Agent and MCP servers first, Writer last, SIGTERM drains) and that `deploy/start_agent.sh` refuses to start the Agent without a reachable Writer.
3. In the table of what needs a restart after a deploy, add a Writer row (deployed `scripts/` source and the configuration file; restart the Writer, which interrupts audit appends and so is done with the Agent stopped).

### Method
Edit the named section and table row; keep numbering and links.

### Details
- The section already describes the Event Bus gate; mirror its wording for the Writer.

## Compatibility considerations
N/A: prose only; links and front matter are preserved.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py`, `uv run python tools/check_docs_structure.py docs/90_deployment/deployment_01_deployment.md`.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The deployment guide states the Writer start order, the Agent pre-flight, the stop order and the restart row (REQ-008).
- Only the named places changed and the docs checkers pass (REQ-008).

## Out of Scope
- The scripts themselves and any deployment run; the operations health document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261207-110826 | 20261207-110826 | validated: ruff, mypy, bandit, lint-imports, targeted tests, full suite (1 inherited failure outside this plan), diff-cover 98% |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261207-110826 | 20261207-110826 |  |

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
- **Requirement ID**: REQ-008 (add the Writer to the startup order and health check procedure)
- **Source issue**: `issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-095623_auditwriter001_audit-writer-process-ipc.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-102141
- **Related target files**: `docs/90_deployment/deployment_01_deployment.md`
