## Goal

Name the two new EventBus tables in the `eventbus.sqlite` store inventory of ADR-008 (REQ-001;
AC-1).

## Scope
**Release unit**: N/A: evidence row for the retention-core unit

- Updates `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` (Plan row 35).

## Assumptions

- Documents 01 and 04 land the tables and their reader before this row runs (Plan step 7 wording:
  "after evidence lands").
- Decision Detail #4 (`:120`) and the store inventory table's System of record row (`:88`) already
  describe `eventbus.sqlite` as owning "retention state"; the row adds the table names that state now
  lives in.

## Design decisions

- Update the two inventory statements only: the store boundary rules, the recovery policy, and the
  capacity policy (Decision Details #22, #23, #26) already cover this Plan's behavior and must not be
  rewritten here.
- Keep the ADR's existing phrasing "as defined by ADR-006" so the table names do not become a second
  normative schema statement.

## Alternatives considered

- Naming the tables only in `tools/check_db_separation.py` (document 33) and leaving the ADR generic
  — rejected: ADR-008 owns the per-store inventory, and `db_03` and the EventBus documents both point
  at it when they describe what each store holds.

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`

### Procedure

- Decision Detail #4 (`:120`): extend the `eventbus.sqlite` entry with the participant registry table
  and the maintenance-state table created by document 01, keeping the "as defined by ADR-006"
  qualifier.
- Store inventory table, System of record row, `eventbus.sqlite` column (`:88`): add the same two
  table names to the listed state.

### Method

- Two in-place text additions inside existing list item and table cell; no new rows or sections.

### Details

- Use the exact table names from `scripts/eventbus/schema.sql` (document 01); do not describe their
  columns, which ADR-006 and `eventbus_06_persistence_schema_and_replay.md` own.
- Decision Detail #23 (`:139`) already states that ADR-008 accepts no unbounded growth for
  `eventbus.sqlite`; this row must not weaken it into an accepted-risk statement.

## Compatibility considerations

- `adr_02_05_008_...md` is 54845 B against a recorded ceiling of 54865 B, so the additions must stay
  within the remaining headroom or document 25 must re-accept this file's ceiling in the same commit
  group.
- `tools/check_adr_preservation.py` reports a WARNING when Decision text changes; the addition to
  Decision Detail #4 is intended and must be recorded, not suppressed.

## Security considerations

- N/A: documentation of store ownership.

## Rollback considerations

- N/A: revert the commit together with document 01.

## Validation plan

- `uv run python tools/check_adr_structure.py`
- `uv run python tools/check_adr_reference.py`
- `uv run python tools/check_adr_preservation.py`
- `uv run python tools/check_docs_structure.py docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
- `uv run python tools/check_db_separation.py`

## Completion criteria

- AC-1: ADR-008 names both new tables as `eventbus.sqlite` state owned by the EventBus service, and
  the ADR and DB-separation checkers report no finding.

## Out of Scope

- The DDL (document 01), the table-ownership inventory in the checker (document 33), and the EventBus
  schema documentation (document 12).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two table names to the Decision Detail 4 and inventory entries | Completed | 20261129-112902 | 20261129-112902 | Implemented and validated 2026-11-29: ADR-008 store inventory names both new tables; db_03 section 11 states the implemented retention contract; adr-structure/adr-reference/db-separation/docs-structure/docs gates pass; adr_008 ceiling 54865 -> 55003 (doc 25); preservation Decision-section WARNING recorded. |
| 2 | Run the ADR and documentation checkers in Validation plan (`rules/tool-gates.md`) | Completed | 20261129-112902 | 20261129-112902 | Implemented and validated 2026-11-29: ADR-008 store inventory names both new tables; db_03 section 11 states the implemented retention contract; adr-structure/adr-reference/db-separation/docs-structure/docs gates pass; adr_008 ceiling 54865 -> 55003 (doc 25); preservation Decision-section WARNING recorded. |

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
- **Requirement ID**: `REQ-001` (persist the approved registry and maintenance-state tables)
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
