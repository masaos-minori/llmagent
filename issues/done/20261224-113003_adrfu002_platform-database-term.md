# Decide the meaning of the scoped term "platform database"

## Priority
Medium

## Summary
`db_08` defines `platform database` as four databases, while ADR-008 calls `audit.sqlite` the fifth platform domain. Decide one definition and align the documents that use the term.

## Background
- `docs/41_db/db_08_active_databases.md` line 33: "`platform database` names four databases: rag, session, workflow, eventbus ... narrower than the inventory of the stores in this document" (Documentation only).
- `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` Summary and the matrix header: `audit.sqlite` is "the fifth platform domain"; `DbConfig` has paths only for rag, session, and workflow.
- The four-database wording is repeated in `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` line 34, `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` line 52, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` line 85, `docs/01_overview/overview_02_files.md` line 120, and `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` line 38 (`rg -n -i "four platform databases|platform database names"`).
- The earlier plan left this as UNK-01 (`plans/done/20261224-100631_adrrev006_adr008-remove-store-count.md`): no owner statement.
- Adversarial verification (2026-12-24, issue-to-plan): the conflict is partly refuted. `docs/41_db/db_08_active_databases.md` line 97 already states that `audit.sqlite` has no `DbConfig` path key, so the `platform database` scope covers only the four path-key stores, and ADR-008 uses the different term "platform domain" (five). The two terms are intentionally different (Explicit in code of the documents).
- Confirmed residual defects: `docs/90_deployment/deployment_01_deployment.md` line 327 cites the heading "Stores Outside the Four Platform Domains", which does not exist (the ADR-008 heading is "Stores Outside the Platform Domains", `rg -n "^### Stores Outside" docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`); `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` line 170 and `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` line 38 say "the four domains" / "these four domains" although ADR-008 counts five platform domains.

## Problem
The terms "platform domain" (five, ADR-008) and "platform database" (four, db_08) are distinct by design, but three documents use "four domains" or cite a heading with "Four Platform Domains", which mixes them and leaves one broken heading citation.

## Reason for Change
The ambiguity affects which stores the recovery policy comparison and the path-key statements cover. It is a non-critical documentation inconsistency, so no urgency beyond keeping the DB documents unambiguous.

## Implementation Intent
Owner chooses one: (a) keep `platform database` as the four stores with a path key or `db_path` and stop calling audit a "platform domain" in the same breath, or (b) define `platform database` as every platform-domain store and list five. Recommended: (a) with ADR-008 using only "platform domain" for the persistence-domain identifier, because (a) matches `DbConfig` and `config/eventbus.toml` today and needs no list change in the five documents. After the decision, apply it by wording only.

## Target Files or Areas
- `docs/41_db/db_08_active_databases.md`
- `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`
- `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`
- `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
- `docs/01_overview/overview_02_files.md`
- `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`
- `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` (only if the owner chooses option b; a decision-text change needs the pending form)

## Required Changes
- Record the owner's choice in the issue before implementation.
- Align the term in the listed documents.

## Constraints
- A change to ADR-008 text is a decision-text change: write it as a `Current Decision Approval (pending)` bullet tied to a new ledger entry; the implementer writes no approval text.

## Acceptance Criteria
- One definition of `platform database` exists and the other documents either cite it or use the same membership.
- `rg -n -i "platform database"` over `docs/` shows no contradicting membership.
- `uv run python tools/run_validation_gates.py` passes.

## Testing Expectations
Not required: documentation only.

## Documentation Impact
The documents above change in wording only.

## Out of Scope
- Store counts (see the store-count issue).
- Changing `DbConfig` or any configuration key.

## Dependencies
- issues/20261224-113002_adrfu001_db-remove-store-counts.md depends on nothing here; apply that issue first so the sentences are count-free before the term is aligned (order: adrfu001, then this issue).

## Unresolved Questions
- The owner's choice between options (a) and (b) is 不明.

## AI Implementation Instruction
Do not start until the owner's choice is recorded in this issue. Edit wording only. Do not write approval text.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-113003
- **Related target files**: `docs/41_db/db_08_active_databases.md`, `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`, `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`
