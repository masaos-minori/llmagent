# Tidy ADR-009 Decision Details 4, 10 and the INV numbering

## Priority
Low

## Summary
ADR-009 repeats one rule in two Decision Details, states one non-normatively, and has an invariant numbering gap. Tidy the wording without changing the rules.

## Background
- Decision Detail 10 (Markdown heading chunks and non-Japanese text have `normalized_content = NULL`) repeats Decision Detail 5 and INV-04, which already includes Markdown heading chunks.
- Decision Detail 4 reads "Japanese text can use values normalized by Sudachi or similar tools", which sets no rule.
- The invariants skip INV-09 ("INV-09 is not used"); Decision Detail 9 maps to INV-08 and Decision Detail 11 to INV-10, so the two numberings are offset.
- The behavior itself matches the code: `COALESCE(normalized_content, content)` in `scripts/db/schema_sql.py` (trigger) and `scripts/agent/services/rag_maintenance_service.py` (rebuild); `scripts/rag/stages/augment.py` does not reference `normalized_content` (Explicit in code: `rg -n "COALESCE\(normalized_content" scripts`).
- Adversarial verification (2026-12-24, issue-to-plan): no document outside the ADR cites an `ADR-009 Decision` number (`rg -n "ADR-009 Decision" docs`, excluding ADR-009 itself, has no hit), so renumbering Decision Details would not break external citations; citations inside ADR-009 and the index still need a check.

## Problem
Redundant and non-normative text in an approved ADR dilutes the rules that matter.

## Reason for Change
Documentation hygiene only; the rules are correct and verified. Low urgency.

## Implementation Intent
Merge Decision Detail 10 into 5, and restate 4 as an explanatory sentence under the Rationale, or leave it. Keep every invariant ID unchanged (the preservation checker errors on INV changes). Because the Decision Details change, write it in the pending form with a new ledger entry.

## Target Files or Areas
- `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (new ledger entry)
- `docs/10_adr/adr_01_index.md` only if a decision number cited there changes

## Required Changes
- Reword Decision Details 4 and 10 as above; renumbering Decision Details is allowed only if every citation (`rg -n "ADR-009 Decision"`) is updated in the same change.
- Add one sentence next to "INV-09 is not used" explaining the offset.
- Add the pending bullet and ledger entry (next free `AAL-NNN`; the highest used is AAL-051).

## Constraints
- No INV ID, no title, no Approval Record bullet is changed.
- The implementer writes no approval text.

## Acceptance Criteria
- The ADR states each rule once; invariants unchanged; `uv run python tools/check_adr_structure.py`, `check_adr_reference.py`, `check_adr_invariant_matrix.py`, and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
Not required: documentation only.

## Documentation Impact
ADR-009 and the ledger.

## Out of Scope
- Changing normalization behavior or the schema.

## Dependencies
- N/A: none (sibling check `uv run python tools/view_workitem.py list --dir all --since 20261124 --grep "ADR-009"` found no open item).

## Unresolved Questions
- Whether the owner wants the Decision Details left as approved is 不明.

## AI Implementation Instruction
Wording only. Stop and report if a citation of a Decision Detail number cannot be updated.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-122336
- **Related target files**: `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
