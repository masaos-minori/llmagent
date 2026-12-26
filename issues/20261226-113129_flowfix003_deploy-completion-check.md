# Complete one binary-only deployment and close its gaps

## Priority
High

## Summary
The deploy scripts now run from binaries only, but no completed deployment of that layout is recorded. Run it through once on a host, and close the gaps in tracking and documentation that stand in the way.

## Background
Commit `186901383` stopped copying `scripts/` to the host. Commit `1b73307f5` moved the Python steps of `start_agent.sh`, `init_db.sh`, and `setup_services.sh` into a compiled `llmctl` binary, so these scripts no longer need the source tree (`Explicit in code`). `d29dd5ad0` added the Event Bus binary.

## Problem
- `Operationally observed` on 2026-12-26: the development host has no `/opt/llm/bin` and no `/opt/llm/DEPLOYED_REV`, and still holds the old `/opt/llm/scripts`.
- `tools/manage_binaries.py` names neither `llmctl` nor `eventbus` (`rg -n 'llmctl|eventbus' tools/manage_binaries.py` finds nothing), so their freshness and source revision are not checked or recorded.
- `deploy/deploy.sh` places neither of the two, so a build in another output directory does not deliver them.
- `skills/deploy/workflow.md` "First-run only" lists no build step, and its Phase 1b still says the Event Bus and ingestion run from the deployed `scripts/`.
- `docs/90_deployment/deployment_01_deployment.md` still says in places that the start script requires `/opt/llm/scripts` and that `scripts/` stays deployed.
- `uv run python tools/check_db_separation.py` exits non-zero on the current `master`, and the deploy skill blocks a deploy on that.

## Reason for Change
Security fixes made on 2026-12-26 show no sign of being deployed.

## Implementation Intent
Make one documented build and deploy order that covers every binary, track all of them the same way, and confirm the order on a real host.

## Target Files or Areas
- `deploy/deploy.sh`
- `tools/manage_binaries.py`
- `skills/deploy/workflow.md`
- `docs/90_deployment/deployment_01_deployment.md`

## Required Changes
- Include `llmctl` and `eventbus` in placement, freshness check, and revision record.
- State the full build order for a first deployment and for an update.
- Remove the statements that production needs or holds `scripts/`.
- Run the documented order on a host and record the result.

## Constraints
Existing databases are not recreated or deleted without the owner's approval. A deployment runs only on the user's instruction.

## Acceptance Criteria
- Build, deploy, database initialization, service setup, and agent start complete by following the documented order only.
- `/opt/llm/DEPLOYED_REV` records the deployed commit and every binary, including `llmctl` and `eventbus`.
- A stale `llmctl` or `eventbus` is reported by the freshness check.
- No deployment document or skill says that production runs from `scripts/`.

## Testing Expectations
Unit tests for the added binaries in the freshness check; `tests/deploy` passing; one manual deployment run on the host.

## Documentation Impact
Deployment documentation and the deploy skill: build order, placed binaries, failure behavior.

## Out of Scope
Migration of database contents; the listing of undeployed commits; fixing the database separation violations.

## Dependencies
- Depends on the `check_db_separation.py` violations in `scripts/db/schema_gate.py` and `scripts/shared/mcp_dedup_init.py` being resolved first; no issue for them was found under `issues/` at filing time.
- `plans/20261226-075402_planclose001_close-status-and-deploy.md` adds the pending-deployment list. Either order works.

## Unresolved Questions
- `Needs confirmation`: whether the `llmctl` and `eventbus` builds succeed on this host.
- `Needs confirmation`: another session reported that five databases under `/opt/llm/db` are rejected by the current schema gate, and that one of them holds memory entries.
- `Needs confirmation`: what to do with the old `/opt/llm/scripts` and `/opt/llm/tests` on existing hosts.

## AI Implementation Instruction
Report the open questions before changing anything that touches database files. Do not run a deployment or delete anything under `/opt/llm` without the user's instruction.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-113129
- **Related target files**: deploy/deploy.sh, tools/manage_binaries.py, skills/deploy/workflow.md, docs/90_deployment/deployment_01_deployment.md
