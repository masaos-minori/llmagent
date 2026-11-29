## Goal

Document the retention tables, the one-Event purge unit, the replay floor, and the archive-and-recreate consequence of the schema change in the EventBus persistence document (REQ-001, REQ-003; AC-1, AC-3).

## Scope
**Release unit**: N/A: documentation row for the retention-core unit

- Updates `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` (Plan row 12).

## Assumptions

- Implementation evidence from documents 01, 04, 06-07 exists before this document is written (Phase 6 runs after Phases 1-3).
- The document already names `earliest_available_seq` and the 410 code at the "Replay Behavior" section (`:70`) with the "not yet implemented, EVENTBUS-002" qualifier.

## Design decisions

- Keep the existing structure: extend the Schema section with the two new tables and add a Retention subsection next to "Replay Behavior" rather than restructuring the document.
- State only implemented behavior with file and symbol references; the archive-and-recreate wording must match `scripts/shared/schema_fingerprint.py` refusal text and the db_03 section 8e runbook already cited at `:37`.

## Alternatives considered

- N/A: single documentation target with an established section layout.

## Implementation
### Target file
`docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md`

### Procedure

- Schema section (`:27-50`): add `retention_participants` and `retention_state` paragraphs describing columns, the `active`/`decommissioned` status check, the single-row maintenance table, and the `earliest_available_seq` default of 0.
- Add a Retention subsection: the blocker set (unacknowledged active participant, `dlq_outbox` `pending`/`failed`, legal hold, retained requeue lineage), the one-Event purge transaction and delete order, and that age alone never qualifies.
- "Replay Behavior" (`:68-70`): drop the "not yet implemented, EVENTBUS-002" qualifier and state the 410 `replay_position_expired` contract as implemented, pointing to `eventbus_11_replay_endpoint.md`.
- Fingerprint paragraph (`:31`) and the Recreate procedure (`:37-41`): record that this Plan's DDL change is a shape deviation, so an existing deployed database is refused and must be archived and recreated (cross-reference `eventbus_07_configuration-and-operations.md`, document 16).
- Consistency-check step (`:90`): rewrite the "Once retention is implemented ... (EVENTBUS-002)" sentence to the implemented floor rule.
- Idempotency/`published_at` bullet (`:62`): the "the `events` table stores no such receive time yet" clause keeps its gap statement (Plan UNK-04) but drops the `EVENTBUS-002` citation, since that issue closes for the retention behavior this Plan implements and not for the missing event timestamp.

### Method

- Edit in place; keep the existing Keywords section last and update its keywords if the checker requires.

### Details

- Timestamp wording must reuse the document's `now_iso()` convention paragraph (`:41`) for the new `registered_at`/`updated_at` columns.

## Compatibility considerations

- Byte growth is modest, but this file's ceiling in `tools/_docs_size_exceptions.py` must be checked by `tools/check_docs_structure.py` after the edit (document 25 covers the three files that sit at their ceilings).

## Security considerations

- N/A: documentation.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain eventbus`
- `uv run python tools/generate_reference_table.py --check` (no generated content in this file).

## Completion criteria

- AC-1 and AC-3: the document describes the implemented tables, purge unit, and floor with no remaining "not yet implemented" claim for behavior this Plan ships.

## Out of Scope

- Endpoint-level 410 contract (document 13) and config keys (document 16).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-110658 | 20261129-110658 | Implemented and validated 2026-11-29: docs quality/structure/consistency gates pass. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-110658 | 20261129-110658 | Implemented and validated 2026-11-29: docs quality/structure/consistency gates pass. |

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
- **Requirement ID**: `REQ-001`, `REQ-003`
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md`
