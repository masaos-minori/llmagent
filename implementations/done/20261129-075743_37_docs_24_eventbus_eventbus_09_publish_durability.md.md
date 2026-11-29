## Goal

Rewrite the capacity-signal clause that cites `EVENTBUS-002` to the implemented readiness behavior
for critical disk shortage (REQ-004, REQ-006; AC-4, AC-6).

## Scope
**Release unit**: N/A: documentation row for the retention-core unit

- Updates `docs/24_eventbus/eventbus_09_publish_durability.md` (Plan row 37).

## Assumptions

- Documents 08 and 20 land the health signals and close the issue before this row runs.
- The durability behavior described around the clause (a failed commit returns a non-success response)
  is unchanged by this Plan; only the status qualifier of the capacity clause is stale.

## Design decisions

- Rewrite the single clause in place inside the Disk-Full Scenario list; the chapter keeps its role of
  describing publish durability and defers the signal inventory to `eventbus_10_health_endpoint.md`.
- State readiness behavior as implemented, not as a target: the clause currently reads as a future
  promise, which is the stale claim the row corrects.

## Alternatives considered

- Removing the clause and leaving capacity behavior to the health chapter — rejected: the durability
  chapter is where an operator reads what a full disk does to publishing, and the readiness consequence
  belongs next to it.

## Implementation
### Target file
`docs/24_eventbus/eventbus_09_publish_durability.md`

### Procedure

- Disk-Full Scenario bullet (`:56`): replace "makes readiness false once the capacity signals are
  implemented (EVENTBUS-002; see ...)" with the implemented rule: a critical free-disk shortage reported
  by `/health` sets readiness false, and a warning level returns 503 while readiness stays unchanged;
  keep the pointer to `eventbus_10_health_endpoint.md`.

### Method

- One bullet rewritten in place; no new section and no change to the surrounding commit-failure bullets.

### Details

- The thresholds that decide warning and critical are configuration-managed and documented in
  `eventbus_07_configuration-and-operations.md` (document 16); this clause must not name values.
- Keep the existing statement that a full disk before the SQLite commit fails the publish: retention
  does not change the write-admission behavior, only the readiness reporting.

## Compatibility considerations

- The file is 4780 B, far below the documentation size ceiling, so no ceiling entry is needed.
- `EVENTBUS-001` statements elsewhere in the EventBus chapter set belong to Plan adrr005 and are not
  touched here.

## Security considerations

- N/A: documentation.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_quality.py`
- `uv run python tools/check_docs_structure.py docs/24_eventbus/eventbus_09_publish_durability.md`
- `uv run python tools/check_docs_content_policy.py`
- `uv run python tools/check_docs_consistency.py --domain eventbus`

## Completion criteria

- AC-4 and AC-6: the chapter states the implemented readiness behavior for a critical disk shortage,
  distinguishes it from the warning level, and no longer cites the closed issue.

## Out of Scope

- The signal inventory and level semantics (document 15) and the threshold configuration (document 16).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-112956 | 20261129-112956 | Implemented and validated 2026-11-29: ceilings re-accepted adr_006 40950 -> 42729, adr_013 35602 -> 35654, adr_01_index 45685 -> 46268, adr_008 54865 -> 55003; governance_03 shrank 41548 -> 40130 so its entry stays; docs-structure/module-size/own tests pass. |
| 2 | Run the documentation checkers named in Validation plan (`rules/tool-gates.md`) | Completed | 20261129-112956 | 20261129-112956 | Implemented and validated 2026-11-29: ceilings re-accepted adr_006 40950 -> 42729, adr_013 35602 -> 35654, adr_01_index 45685 -> 46268, adr_008 54865 -> 55003; governance_03 shrank 41548 -> 40130 so its entry stays; docs-structure/module-size/own tests pass. |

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
- **Requirement ID**: `REQ-004` (capacity and retention health signals), `REQ-006` (close `EVENTBUS-002`)
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `docs/24_eventbus/eventbus_09_publish_durability.md`
