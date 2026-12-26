# Finish the move of the deploy scripts to binary-only deployment

## Priority
High

## Summary
`deploy.sh` no longer copies source, but the start, service setup, and database initialization scripts still run from `/opt/llm/scripts`. Make one consistent deployment path that completes on a host.

## Background
Commit `186901383` stopped syncing `scripts/`, `tests/`, and `docs/`, and states that the `start_agent.sh`, `setup_services.sh`, and `init_db.sh` paths are not adapted. `d29dd5ad0` added a standalone Event Bus binary build.

## Problem
`Explicit in code`: `start_agent.sh` requires the `/opt/llm/scripts` directory; `setup_services.sh` and `init_db.sh` set `PYTHONPATH` to it and run Python modules from it, including `eventbus.app`. `deploy.sh` no longer updates that directory, so a host that has an old copy runs old code against new configuration.

## Reason for Change
`Operationally observed` on 2026-12-26: the development host has `/opt/llm/scripts` dated September 12, no `/opt/llm/bin`, and no `/opt/llm/DEPLOYED_REV`, so recent security fixes show no sign of being deployed.

## Implementation Intent
Decide what runs from a binary and what still needs source, then make every deploy step follow that decision. Fail with a clear message instead of running a stale copy.

## Target Files or Areas
- `deploy/deploy.sh`
- `deploy/start_agent.sh`
- `deploy/setup_services.sh`
- `deploy/init_db.sh`
- `deploy/build_binaries.sh`
- `deploy/build_eventbus_binary.sh`
- `docs/02_deployment.md`

## Required Changes
- Remove or replace every dependency on `/opt/llm/scripts`.
- Start the Event Bus from its binary.
- Provide schema creation and verification without the source tree, or deploy the needed source explicitly.
- State the full build and deploy order.

## Constraints
Existing databases are not recreated or deleted without the owner's approval.

## Acceptance Criteria
- On a host without `/opt/llm/scripts`, build, deploy, database initialization, service setup, and agent start complete.
- `/opt/llm/DEPLOYED_REV` records the deployed commit.
- No deploy script silently uses files that the deployment did not place.

## Testing Expectations
Existing `tests/deploy` tests updated; a manual deployment run on a clean target.

## Documentation Impact
Deployment documentation: build and deploy order, what is placed on the host, failure behavior.

## Out of Scope
Migration of database contents; the listing of undeployed commits.

## Dependencies
`plans/20261226-075402_planclose001_close-status-and-deploy.md` adds the pending-deployment list. It does not fix the deploy path; either order works.

## Unresolved Questions
- `Needs confirmation`: another session reported that five databases under `/opt/llm/db` are rejected by the current schema gate, and that one of them holds memory entries.
- `Needs confirmation`: whether the RAG ingestion commands, which run from source, are still needed on a deployed host.

## AI Implementation Instruction
Report the open questions before changing anything that touches database files. Do not run a deployment without the user's instruction.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-113129
- **Related target files**: deploy/deploy.sh, deploy/start_agent.sh, deploy/setup_services.sh, deploy/init_db.sh, deploy/build_binaries.sh, deploy/build_eventbus_binary.sh, docs/02_deployment.md
