# Migrate ADR-008 implementation detail (class B) to the DB design documents

## Priority
Medium

## Summary
Run the first bounded step of the owner's ADR migration method (Option B of `plans/done/20261225-112238_adrcmp001_revise-adr-compression-target.md`): classify the `## Decision` content of `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` into the owner's classes A to D, move class B (implementation detail, processing specification, operating procedure) to the existing `docs/41_db/db_*.md` pages that own it, and leave the decision and a reference in the ADR. Measure the size per step. Other ADRs are out of this issue.

## Background
- The owner's prompt (`memo-issue.md`, ignored by git via `.gitignore:2`, user-owned) sets a 30-40% size goal as an effort target and ranks decision integrity above it. It lists ADR-008 as the pilot (its section 8 Step 2).
- The duplication-removal pilots measured 497 B (1.1%, `47b603145`) and 80 B (0.2%, `698e741e6`) on ADR-008; the owner chose Option B (migration, as a separate Plan) after that measurement.
- Current ADR-008 size is 45734 B (`wc -c`); section sizes: Decision 16791 (Store Lifecycle Matrix 6880, Decision Details 6822, Stores Outside the Platform Domains 1736), Verification 8630, Approval 4653, Invariants 3133.
- Protections that bound any method (`tools/check_adr_preservation.py`): ERROR for a change in `## Approval`, `## Known Deviations`, an Invariant text, Related ADRs, Implementation References, and any added or removed `path.py::test` citation; `## Decision` is WARNING only and needs a sentence-level mapping (`--expect-change` with `--reason` records a justified change).
- `tools/check_adr_invariant_matrix.py` treats the ADR Verification section as the canonical evidence record, so the owner prompt's work 05 (Verification lists to references) conflicts with it and is excluded here.
- The `docs/41_db/` pages exist: `db_01` to `db_10` (`ls docs/41_db/`); `db_08` already holds per-store `Capacity policy`, `Capacity behavior`, `Capacity recovery`.

## Problem
The `## Decision` section is 37% of ADR-008, and its `### Decision Details` (6822 B) and matrix cells mix decisions with implementation detail that the DB design documents may already own. Without a per-item classification, no one can tell which text can leave the ADR without losing a decision, so the size cannot be reduced safely.

## Reason for Change
The owner asked for the migration method after the pilots showed that duplication removal reaches about 1%. A bounded first step on ADR-008 gives a measured result before the method is applied to the other 19 ADRs.

## Implementation Intent
- Produce a classification table for the ADR-008 `### Decision Details` items and the remaining matrix cells (columns of the owner's work 02: item, class A to D, destination, action keep/move/reference/hold, reason, impact).
- For each class B item, find the owning section in `docs/41_db/`; if it already states the content, replace the ADR text with the decision plus a link; add text to the design page only when the page lacks it (owner work 03 order: open, locate, check duplicate, add missing only, set reference).
- Keep every Decision ID, normative condition, prohibition, and `(ADR-008 DD-NN)` attribution in the ADR. Where no owner page exists or the owner is unclear, keep the text and record it as held.

## Target Files or Areas
- `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` (`## Decision` only)
- `docs/41_db/db_02_architecture_and_schema-schema-reference.md`, `db_03_architecture_and_schema-migration-and-scaling.md`, `db_06_api_and_operations-maintenance-and-rotation.md`, `db_07_api_and_operations-recovery-and-reference.md`, `db_08_active_databases.md` (candidate owners; the plan confirms which are edited)
- `config/adr_authority.toml`, `config/documentation_canonical_sources.toml` (read only, to confirm ownership)

## Required Changes
- Classify each `### Decision Details` item and each remaining matrix cell of ADR-008 (A to D) and record the table in the plan or report.
- Reference-ize class B items already owned by a `db_*` page; add missing content to an existing page only.
- Record the byte size before and after (ADR-008 and each edited design page) and the `check_adr_preservation` result.
- Report held items and every Decision change that would need approval, without making it.

## Constraints
- Do not change Status, Decision ID, Invariant ID, `## Approval`, `## Known Deviations`, Invariants, Related ADRs, Implementation References, or test citations; ADR-008 and ADR-020 keep their responsibility split.
- A design page must not redefine a Decision; the ADR wins on conflict; an Accepted Decision change is reported as pending, not applied.
- No new design document; if one seems needed, report it and wait for approval.
- Do not decide the open items the owner prompt lists (SHARED-003, SHARED-005, NC-003, NC-013, NC-014, NC-015, Approval Ledger pending items).
- An ADR text is removed only after the design page's content is confirmed.

## Acceptance Criteria
- A classification table covers every `### Decision Details` item of ADR-008.
- `check_adr_preservation` reports no ERROR; its WARNING for `Decision` is explained by the sentence-level mapping.
- `check_adr_structure`, `check_adr_reference`, `check_adr_invariant_matrix`, `check_adr_authority`, `generate_adr_authority --check`, `check_known_deviation_sync`, `check_docs_consistency`, `check_docs_quality`, `check_docs_content_policy --strict`, `check_docs_structure`, and `run_validation_gates` pass.
- The report states the size before and after in bytes and percent for ADR-008 and for each edited design page, so the owner can decide whether to extend the method to the other ADRs.

## Testing Expectations
Documentation-only: the checkers above; `tests/tools/test_check_adr_preservation.py` stays green. No runtime test.

## Documentation Impact
The ADR-008 `## Decision` section and the existing `docs/41_db/` pages named above. The ADR index and Invariant matrix are read to confirm they stay consistent; they change only if a checker requires it.

## Out of Scope
- The other 19 ADRs (Phases 2 to 5 of the owner prompt), ADR-010 history, ADR-011.
- Verification consolidation (owner work 05) and any checker change (Option C).
- Application code, tests, schema, configuration values.
- `memo-issue.md` itself.

## Dependencies
- Follows `plans/done/20261225-112238_adrcmp001_revise-adr-compression-target.md` (measurement done; owner chose Option B).
- No open plan targets the ADR-008 file or `docs/41_db/` pages named above (checked with `uv run python tools/check_plan_target_overlaps.py` at planning time).

## Unresolved Questions
- Which `db_*` section owns each Decision Details item: unknown until the classification is done; an item without an owner stays in the ADR.
- Whether the owner wants the method extended to other ADRs: decided after this issue's size report.
- Whether work 05 should override `tools/check_adr_invariant_matrix.py`'s rule: separate policy question, not decided here.

## AI Implementation Instruction
Documentation only, ADR-008 `## Decision` only. Classify before editing; never delete text whose destination is unconfirmed; run `check_adr_preservation --base <rev>` after each edit and revert the edit on an ERROR; commit only the target files.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261225-112238_adrcmp001_revise-adr-compression-target.md
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-125714
- **Related target files**: `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`, `docs/41_db/db_02_architecture_and_schema-schema-reference.md`, `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`, `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`, `docs/41_db/db_08_active_databases.md`
