# Remove the remaining store-count statements from the DB documents

## Priority
Medium

## Summary
Three DB documents still state a store count that the ADR-008 count-free rewrite removed elsewhere. Replace each by a reference to the store inventory of `db_08_active_databases.md`, so the count is not repeated in several documents.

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
State scope by reference ("the stores inventoried in db_08") instead of by number. Keep the enumerated lists that name the stores. Do not change the scoped term `platform database` here; that is a separate decision.

## Target Files or Areas
- `docs/41_db/db_08_active_databases.md`
- `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`
- `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`

## Required Changes
- Reword the three sentences so they name no store count.
- Re-run `rg -n -i "\b(five|six|seven) (sqlite )?(stores|databases)" docs/41_db docs/01_overview docs/10_adr` and record the remaining hits; history bullets of an ADR Approval Record are excluded.

## Constraints
- Documentation only. Follow `skills/DESIGN.md` Docs content policy: no implementation-location mapping or port numbers.
- Approval Record history bullets keep their historical wording.

## Acceptance Criteria
- The three sentences contain no store count and keep their meaning.
- The `rg` command above reports no hit outside Approval Record history bullets and the enumerated "four platform databases" list.
- `uv run python tools/run_validation_gates.py` passes.

## Testing Expectations
Not required: documentation only. Run the documentation gates.

## Documentation Impact
The three documents above change; no other document is affected.

## Out of Scope
- The `platform database` definition (see the terminology issue).
- ADR text and Approval Record history.

## Dependencies
- depends on nothing; sibling check: `uv run python tools/view_workitem.py list --dir all --since 20261124 --grep "seven stores|six stores"` found only the archived Plan `plans/done/20261224-100631_adrrev006_adr008-remove-store-count.md`, which this issue extends.

## Unresolved Questions
- Whether `db_07_api_and_operations-recovery-and-reference.md` line 85 "six per-store attributes" should also stop pinning a number is 不明 (it counts attributes, not stores).

## AI Implementation Instruction
Edit only the three sentences. Do not touch ADR files. Stop and report if a sentence cannot be reworded without losing its meaning.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-113002
- **Related target files**: `docs/41_db/db_08_active_databases.md`, `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`, `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`
