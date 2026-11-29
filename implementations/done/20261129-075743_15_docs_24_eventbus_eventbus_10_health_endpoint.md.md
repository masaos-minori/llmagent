## Goal

Document the implemented capacity and retention health signals, their warning and critical levels, and the readiness behavior at critical level (REQ-004; AC-4).

## Scope
**Release unit**: N/A: documentation row for the retention-core unit

- Updates `docs/24_eventbus/eventbus_10_health_endpoint.md` (Plan row 15).

## Assumptions

- The "Retention and Capacity Signals" section (`:80-86`) currently states that none of the ADR-006 Decision Detail 20 signals exists and refuses to name fields (EVENTBUS-002).
- Document 08 defines the implemented signal names, levels, and the readiness rule.

## Design decisions

- Replace the "none of them exists yet ... the implementation defines their names and values" framing with a signal table for the implemented subset, and keep an explicit statement that the remaining ADR-listed measurements (archive size, dead-letter directory size, audit-log size, event and purge-eligible counts, deleted-count and last-run fields) are not implemented — a stated gap, not a closed claim.
- Keep the existing "Possible Degraded Reasons" (`:50`) and "Health Tiers" (`:67-76`) sections authoritative: add only the degraded reasons the implementation actually emits.

## Alternatives considered

- Documenting the full ADR-006 signal list as if implemented: rejected — it would create a stale claim of the kind this repo's docs checkers exist to catch.

## Implementation
### Target file
`docs/24_eventbus/eventbus_10_health_endpoint.md`

### Procedure

- Rewrite "Retention and Capacity Signals" (`:80-86`): list the implemented signals from document 08 with their config threshold keys and the warning/critical semantics; state which critical states set `readiness` false (critical disk shortage, retention-invariant failure) and that warnings keep 503 with `readiness` true.
- Update "Possible Degraded Reasons" (`:50-65`) and the readiness-gate paragraph (`:76-78`) so `deploy/setup_services.sh` is described as failing only on the new critical states.
- Keep the "Retention health state" bullet, restated against the implemented separate task state (document 04/05).
- State explicitly that the age of the oldest retained event is not reported: `events` carries no EventBus-generated event timestamp and this Plan adds none (Plan UNK-04), so no age threshold or field exists.

### Method

- Documentation-only edit; signal names must be copied from the implementation, not invented here.

### Details

- `docs/24_eventbus/eventbus_07_configuration-and-operations.md` (document 16) owns the threshold key documentation; cross-reference rather than duplicating values.

## Compatibility considerations

- Payload descriptions must match document 11's tests; the docs consistency checker cross-checks config keys and symbol references.

## Security considerations

- N/A: documentation.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain eventbus`

## Completion criteria

- AC-4: the health document names each implemented signal, its levels, and the readiness rule, and states the unimplemented remainder as a gap.

## Out of Scope

- Signal implementation (document 08) and the operational enablement steps (document 16).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-111059 | 20261129-111059 | Implemented and validated 2026-11-29: docs quality/consistency gates pass. |
| 2 | Run the validation sequence (`rules/tool-gates.md` docs checks) | Completed | 20261129-111059 | 20261129-111059 | Implemented and validated 2026-11-29: docs quality/consistency gates pass. |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `docs/24_eventbus/eventbus_10_health_endpoint.md`
