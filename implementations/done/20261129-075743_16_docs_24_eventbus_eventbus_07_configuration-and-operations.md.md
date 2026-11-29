## Goal

Document the retention configuration keys and disabled-by-default flag, the maintenance task and its operational enablement, and the archive-and-recreate step required by the schema change (REQ-001, REQ-004; AC-1, AC-4).

## Scope
**Release unit**: N/A: documentation row for the retention-core unit

- Updates `docs/24_eventbus/eventbus_07_configuration-and-operations.md` (Plan row 16).

## Assumptions

- Documents 01-05 provide the config keys and the task behavior; `deploy/deploy.sh:172` already copies `config/eventbus.toml` to the deployed host.
- The document's config bullet list (`:53-67`), Health Endpoint Semantics (`:137-147`), Retention and Capacity Operations (`:212-230`), and Shutdown (`:232-258`) each carry an EVENTBUS-002 gap sentence.

## Design decisions

- Document only what this Plan implements: the ten keys with units and defaults, `retention_enabled = false` shipped default, the dedicated task lifecycle, and the operational archive-and-recreate step for the fingerprint refusal.
- Statements the Plan does not implement keep their gap stated without citing the now-closed `EVENTBUS-002`: the verified-archive bounded-growth rule (`:224-226`) and the WAL checkpoint around retention work (`:228`) remain gaps, since no checkpoint code ships with this Plan.

## Alternatives considered

- Recording the archive-growth and WAL-checkpoint sentences as satisfied because the issue closes: rejected — that is exactly the stale-claim class the docs checkers exist to catch.

## Implementation
### Target file
`docs/24_eventbus/eventbus_07_configuration-and-operations.md`

### Procedure

- Configuration Fields (`:53-67`): replace the "No retention or capacity key exists ... (EVENTBUS-002)" bullet (`:66`) with per-key bullets for the ten fields from document 02 (name, unit, default, validation rule), and state that `retention_enabled` defaults to false.
- Health Endpoint Semantics (`:137-147`): rewrite `:147` to reference the implemented signals in `eventbus_10_health_endpoint.md` (document 15) without duplicating threshold values.
- Retention Task (`:216-218`) and the section lead-in (`:214`): state the implemented task (interval from `retention_interval_seconds` (new), separate health state, no manual deletion) and drop the section-wide "None of the behavior below is implemented yet".
- Add an operational subsection for existing databases: the new DDL changes the canonical shape, so `open_db()` refuses an existing `eventbus.sqlite`; the operator archives it and recreates it (`deploy/init_db.sh`, eventbus_06 Recreate procedure at `:37-41`, db_03 section 8e runbook), with `retention_enabled` kept false until the maintenance window is planned.
- Shutdown (`:232-258`): rewrite the retention-task shutdown sentence (`:248`) to the implemented behavior (the task stops between cycles; a purge unit is never left half deleted).

### Method

- Documentation-only edit; key names copied from `scripts/eventbus/config.py` after document 02 lands.

### Details

- Capacity Measurements (`:220-222`): state which measurements the health route now reports and which remain unreported, consistent with document 15.

## Compatibility considerations

- This file is 17512 B; `tools/check_docs_structure.py` size ceilings are re-accepted only for the three files listed in document 25 — re-run the checker here to confirm this file stays under its ceiling.

## Security considerations

- N/A: documentation.

## Rollback considerations

- Document the rollback consequence for operators: reverting the code while keeping a recreated database leaves the old fingerprint, so the archived pre-change database is the restore point.

## Validation plan

- `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain eventbus` (config-key cross-check against `config/eventbus.toml`).

## Completion criteria

- AC-1 and AC-4: an operator can read this document and know how to enable retention, what each threshold gates, and what to do with an existing deployed database.

## Out of Scope

- Archive bounded-growth policy and WAL checkpoint behavior (stated gaps), and signal semantics owned by document 15.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-111238 | 20261129-111238 | Implemented and validated 2026-11-29: docs quality/structure/consistency gates pass. |
| 2 | Run the validation sequence (`rules/tool-gates.md` docs checks) | Completed | 20261129-111238 | 20261129-111238 | Implemented and validated 2026-11-29: docs quality/structure/consistency gates pass. |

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
- **Requirement ID**: `REQ-001`, `REQ-004`
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `docs/24_eventbus/eventbus_07_configuration-and-operations.md`
