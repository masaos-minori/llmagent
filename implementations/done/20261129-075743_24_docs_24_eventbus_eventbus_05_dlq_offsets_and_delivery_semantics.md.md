## Goal

Rewrite the seven `EVENTBUS-002` clauses in the offset and delivery-semantics document to the
implemented retention contract, keeping the two unbounded-growth gaps stated without citing the
closed issue (REQ-002, REQ-003, REQ-006; AC-2, AC-3, AC-6).

## Scope
**Release unit**: N/A: documentation row for the retention-core unit

- Updates `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md` (Plan row 24).

## Assumptions

- Documents 01, 04-07, and 20 land before this edit (Plan phases 1-3 and 7), so the statements
  describe implemented behavior.
- The two derived-artifact growth gaps (deadletter files, verified archives) and the missing
  EventBus-generated event timestamp stay open: this Plan does not bound them (Plan UNK-04), so
  they keep their gap wording without the closed-issue citation.

## Design decisions

- Rewrite in place clause by clause instead of restructuring the sections: the document is the
  normative statement of resume and retention semantics for the whole EventBus document set, and
  other chapters point at it.
- Where a bound is now configuration-managed, cite the config keys through
  `eventbus_07_configuration-and-operations.md` (document 16) rather than duplicating values.

## Alternatives considered

- N/A: single documentation target; moving the retention section to a new chapter would break
  the inbound cross-references in `eventbus_01` and `eventbus_03`.

## Implementation
### Target file
`docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md`

### Procedure

- Replay and subscribe floor clause (`:127`): drop "(EVENTBUS-002: not yet implemented)" and state
  the 410 `replay_position_expired` rejection and the no-offset-advanced guarantee as behavior
  enforced by `scripts/eventbus/replay_route.py` and `scripts/eventbus/subscribe_route.py`.
- Retention-task clause (`:177`): replace "The retention task is not yet implemented, and the
  current EventBus deletes no event (EVENTBUS-002)" with the implemented engine: the dedicated
  maintenance task, the blocker set, and the one-Event purge transaction; keep "No manual
  deletion procedure is supported".
- Age-criterion bullet (`:191`): keep the gap statement (the `events` table stores no
  EventBus-generated receive time) and drop the `EVENTBUS-002` citation; state that eligibility
  is the blocker set only and candidate order is `seq` ascending (Plan UNK-04).
- Bounds bullet (`:198`): rewrite "No values for these bounds exist yet (EVENTBUS-002)" to the
  implemented batch and per-cycle bounds with their config keys and the disabled-by-default flag,
  and the separate-task-and-shutdown behavior.
- Deadletter-file growth bullet (`:203`): keep the gap ("bounded-growth rule is not yet defined")
  and drop the `EVENTBUS-002` citation.
- Verified-archive growth bullet (`:205`): keep the gap (no retention logic for archives) and drop
  the `EVENTBUS-002` citation.
- Retained-history bullet (`:293`): rewrite "once retention is implemented ... (EVENTBUS-002)" to
  the implemented floor behavior: a position before `earliest_available_seq` fails with 410.

### Method

- Edit each clause in place; keep every cross-reference (`eventbus_03`, `eventbus_11`,
  `eventbus_06`, `eventbus_10`) in its current position.

### Details

- The floor value itself is never documented as a constant: state that it is read from the
  maintenance-state table written by the retention engine (document 04).
- Where the document already states the correct contract (for example the resume-position order),
  change nothing but the status qualifier.

## Compatibility considerations

- This file's `EVENTBUS-001` clauses belong to Plan adrr005 (Plan Assumptions overlap note); this
  document must not rewrite them.
- Byte growth is small but must be re-checked by the size gate because several EventBus chapters
  sit near their ceilings.

## Security considerations

- N/A: documentation.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_quality.py`
- `uv run python tools/check_docs_structure.py docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md`
- `uv run python tools/check_docs_content_policy.py`
- `uv run python tools/check_docs_consistency.py --domain eventbus`

## Completion criteria

- AC-2, AC-3, AC-6: every clause this Plan implements is stated as implemented, no clause claims
  a behavior the code does not ship, and the three remaining gaps are stated as gaps without a
  citation to the closed issue.

## Out of Scope

- Endpoint request/response detail (documents 13-14), schema text (document 12), and config key
  listing (document 16).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-112308 | 20261129-112308 | Implemented and validated 2026-11-29: docs quality/consistency/structure gates pass; also corrected the stale 'registry model not yet approved' sentence (AAL-042 approved, table implemented). |
| 2 | Run the documentation checkers named in Validation plan (`rules/tool-gates.md`) | Completed | 20261129-112308 | 20261129-112308 | Implemented and validated 2026-11-29: docs quality/consistency/structure gates pass; also corrected the stale 'registry model not yet approved' sentence (AAL-042 approved, table implemented). |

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
- **Requirement ID**: `REQ-002` (state-aware purge), `REQ-003` (replay floor), `REQ-006` (close `EVENTBUS-002`)
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md`
