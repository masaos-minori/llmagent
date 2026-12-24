## Goal
- Remove the store-count statements that remain in db_08, db_01, and db_03 and replace them with scoped references, so adding a store does not require editing a number in several documents.

## Priority
Medium

## Scope
- **In-Scope**: Three one-sentence rewordings in `docs/41_db/` and a recheck of count statements.
- **Out-of-Scope**: The `platform database` definition and its four-database wording (terminology issue); ADR text and Approval Record history; `db_07` attribute count.
- **Dependencies**: N/A: none (the terminology issue is ordered after this one; it is recorded in that Plan).


## Background
- The ADR review plan `plans/done/20261224-100631_adrrev006_adr008-remove-store-count.md` removed counts from ADR-008 and ten referencing files; its target list was frozen before these three files were found.
- `docs/41_db/db_08_active_databases.md` line 33 says the scoped term "is narrower than the inventory of the seven stores in this document" (Explicit in code of the document: `rg -n -i "seven" docs/41_db/db_08_active_databases.md`).
- `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` line 34 says "the system-wide inventory count of seven stores is owned by db_08", but db_08 carries no such count, so the cross reference points at nothing (`rg -n -i "seven|inventory" docs/41_db/db_08_active_databases.md`).
- `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` line 72 says "The rule for the six stores" (`rg -n -i "six stores" docs/41_db`).
- db_08 has seven store sections today (`rg -c "^## .*\.sqlite" docs/41_db/db_08_active_databases.md`); the counts are correct now and become wrong when a store is added.
- Adversarial verification (2026-12-24, issue-to-plan): `db_03` line 72 states the count twice ("The rule for the six stores" and "outside this six-store scope"); it is a scoped count (four platform databases plus the two stores outside that scope, audit excluded), so the replacement must keep the scope by name, not by number (Explicit in code of the document: `rg -n -i "six" docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`). The `four platform databases` wording in `agent_04_03` line 38 and `db_06`, `db_07` is an enumeration of a defined term, handled by the terminology issue.

## Problem
Each repeated count is a maintenance hazard: adding or retiring a store requires finding every document that states the number, and db_01 already cites a count that does not exist where it says it lives.

## Reason for Change
The same hazard motivated the ADR-008 count removal. Leaving three documents behind keeps the documents inconsistent with the ADR wording. No time pressure; a documentation correctness and maintainability change.

## Implementation Intent
State scope by name (the stores inventoried in db_08, the stores of the ADR-008 Recovery Policy Matrix) instead of by number. Keep the enumerated lists. In db_03, keep the scope statement (four platform databases plus the two stores outside that scope; audit excluded) without the numeral.

## Requirements
- `REQ-001`: The db_08 line 33, db_01 line 34, and db_03 line 72 sentences contain no store count and keep their meaning.
- `REQ-002`: A repeat search of the DB, overview, and ADR documents finds no remaining store count outside Approval Record history and the defined four-database list.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/41_db/db_08_active_databases.md` | Modify the sentence ending "the inventory of the seven stores in this document". | Repeats a count. | `REQ-001`, `AC-1` | Line 33 contains the sentence (checked in Step 3) | N/A: documentation | Verified |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Modify the sentence that says the count of seven stores is owned by db_08. | db_08 holds no count; the reference points at nothing. | `REQ-001`, `AC-1` | Line 34; `rg -n -i seven docs/41_db/db_08_active_databases.md` shows only line 33 (checked in Step 3) | N/A: documentation | Verified |
| `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | Modify the two sentences "The rule for the six stores" and "this six-store scope". | Repeats a count twice. | `REQ-001`, `AC-1` | Line 72 (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Wording of the Recovery Policy Matrix scope that the rewording mirrors. | `REQ-001` |
| `plans/done/20261224-100631_adrrev006_adr008-remove-store-count.md` | Earlier count-removal Plan whose list this extends. | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the three sentences name no store count; `rg -n -i "\b(five|six|seven) (sqlite )?(stores|databases)|six-store|seven stores" docs/41_db` shows no hit in them.
- `AC-2` (`REQ-002`): the same search over `docs/01_overview docs/10_adr docs/23_agent docs/90_deployment` has no hit outside Approval Record history bullets; `uv run python tools/run_validation_gates.py` passes.

## Tests
- `REQ-001`, `REQ-002`: documentation only; the `rg` search above and the documentation gates (`uv run python tools/run_validation_gates.py`).

## Documentation Impact
- The three `docs/41_db/` documents change in wording only (`REQ-001`).

## Assumptions
- The four-platform-database enumeration is a defined term and stays untouched here.
- db_07 line 85 "six per-store attributes" counts attributes and stays untouched.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether db_07 "six per-store attributes" should stop pinning a number. | Owner preference. | Raise at review; not part of this Plan. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/41_db/db_08_active_databases.md` | Modify | Low | N/A | N/A | none |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Modify | Low | N/A | N/A | none |
| `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | Modify | Low | N/A | N/A | none |

## Design
- Decision: reword by reference. Rejected: keeping the numerals and updating them (the hazard remains).
- Path A: three documentation files, no interface change (checked in Step 3).
- Consumer scan: not applicable (no symbol changes).

## Implementation steps
1. **Phase 1: Rewording**
   - [ ] Reword the db_08 line 33 sentence without the count (`REQ-001`; `docs/41_db/db_08_active_databases.md`).
   - [ ] Reword the db_01 line 34 sentence so it names no count and points at the db_08 inventory (`REQ-001`; `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`).
   - [ ] Reword the two db_03 line 72 count phrases keeping the scope by name (`REQ-001`; `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`).
2. **Phase 2: Verification**
   - [ ] Run the count search and `uv run python tools/run_validation_gates.py`; no deploy step (documentation only; `REQ-002`; `docs/41_db/db_08_active_databases.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `docs/41_db/` | Documentation checks | `uv run python tools/run_validation_gates.py` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: the db_03 scope statement loses meaning without the numeral → **Mitigation**: keep the named scope (four platform databases plus the two stores outside it).
- **Risk**: a count remains elsewhere → **Mitigation**: the AC-2 search over five documentation areas.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the three DB document sentences | Completed | — | 20261224-115427 |  |
| 2 | Recheck count statements and run the gates | Completed | — | 20261224-115427 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-115006_01_docs_41_db_db_08_active_databases.md.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261224-115006_02_docs_41_db_db_01_architecture_and_schema-overview-and-config.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-115006_03_docs_41_db_db_03_architecture_and_schema-migration-and-scaling.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-113002_adrfu001_db-remove-store-counts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-113921
- **Evidence revision**: c5de57c46ca23cb3a6bf13f01b1abb5879c2a22e
- **Related target files**: {paths} — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes, Implementation Intent | N/A: verification only, no file row | — | AC-1 | N/A: documentation only | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes, Acceptance Criteria | N/A: verification only, no file row | — | — | N/A: documentation only | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-115006 -->
