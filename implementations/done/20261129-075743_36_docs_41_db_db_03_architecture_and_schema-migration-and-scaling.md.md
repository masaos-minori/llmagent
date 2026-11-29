## Goal

Rewrite the EventBus storage-growth claim to the retention contract this Plan implements and correct
the accepted-risk citation to what ADR-008 Decision Detail #23 actually states (REQ-005; AC-5).

## Scope
**Release unit**: N/A: correction row for the retention-core unit

- Updates `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` (Plan row 36).

## Assumptions

- Documents 01, 04, and 08 land the tables, the purge engine, and the capacity signals before this row
  runs, so the document can describe implemented behavior.
- ADR-008 Decision Detail #23 (`adr_02_05_008_db-six-sqlite-store-separation.md:139`) states that the
  retention rule of `eventbus.sqlite` is defined by ADR-006 and that this ADR accepts no unbounded
  growth for it; the current `db_03` sentence attributes an accepted risk to that Decision Detail.

## Design decisions

- Correct the claim in place inside section 11 rather than moving the EventBus growth discussion to
  another chapter: `eventbus_05_dlq_offsets_and_delivery_semantics.md` stays the normative EventBus
  statement and `db_03` keeps the cross-store storage view.
- State the growth bound as conditional on the disabled-by-default retention flag, so the document does
  not overstate what a default deployment gets.

## Alternatives considered

- Deleting the growth paragraph as "no longer relevant" — rejected: the delivery-row growth math
  (`consumer_delivery` grows with consumers times events) is still true and is what makes the purge
  obligation necessary.

## Implementation
### Target file
`docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`

### Procedure

- Section 11 (`:113-:120`): rewrite the "No cleanup is implemented ... the unbounded growth is an
  accepted risk (ADR-008 Decision Detail #23)" sentence to the implemented contract: the dedicated
  retention task, the state-aware purge unit that removes the `events`, `consumer_delivery`, and
  `dlq_outbox` rows of one Event in a single transaction, the persisted replay floor, and the
  capacity signals, each gated on the retention config flag.
- Replace the "Mitigation options (not implemented)" bullets (`:117-:120`) with the implemented
  mechanism and the explicitly rejected one: age-based deletion is not implemented and is not the
  rule (no EventBus-generated event timestamp exists, Plan UNK-04); keep the partitioning and
  per-consumer-database options out, since neither is implemented nor planned.
- Correct the citation so it reports ADR-008 Decision Detail #23 as what it says: the retention rule is
  owned by ADR-006 and no unbounded growth is accepted for `eventbus.sqlite`.
- Keep the `consumer_offsets` constant-growth sentence (`:122`) unchanged.

### Method

- Rewrite one paragraph and one bullet list inside section 11; no section renumbering, so the existing
  cross-references from ADR-008 (`db_03` section 8 and 8e) keep resolving.

### Details

- The archive-and-recreate consequence of the new DDL is already described in section 8b and 8e; this
  row must not restate it, only cite it if the growth paragraph needs the operator step.

## Compatibility considerations

- The file is 15260 B, well under the documentation size ceiling, so no ceiling entry is needed.
- `tools/check_adr_reference.py` and the invariant-matrix checker read ADR citations, not this file;
  the citation correction must match ADR-008's current wording so the documents do not contradict each
  other.

## Security considerations

- N/A: documentation.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_quality.py`
- `uv run python tools/check_docs_structure.py docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`
- `uv run python tools/check_docs_content_policy.py`
- `uv run python tools/check_docs_consistency.py --domain db`
- `uv run python tools/check_adr_structure.py`

## Completion criteria

- AC-5: no document in the DB or EventBus set claims EventBus growth is an accepted risk, and `db_03`
  states the implemented retention contract with a citation that matches ADR-008 Decision Detail #23.

## Out of Scope

- The EventBus-side statement of the same contract (document 24) and ADR-008's own text (document 35).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-112902 | 20261129-112902 | Implemented and validated 2026-11-29: ADR-008 store inventory names both new tables; db_03 section 11 states the implemented retention contract; adr-structure/adr-reference/db-separation/docs-structure/docs gates pass; adr_008 ceiling 54865 -> 55003 (doc 25); preservation Decision-section WARNING recorded. |
| 2 | Run the documentation checkers named in Validation plan (`rules/tool-gates.md`) | Completed | 20261129-112902 | 20261129-112902 | Implemented and validated 2026-11-29: ADR-008 store inventory names both new tables; db_03 section 11 states the implemented retention contract; adr-structure/adr-reference/db-separation/docs-structure/docs gates pass; adr_008 ceiling 54865 -> 55003 (doc 25); preservation Decision-section WARNING recorded. |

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
- **Requirement ID**: `REQ-005` (state unbounded growth as an implementation gap, not accepted design)
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`
