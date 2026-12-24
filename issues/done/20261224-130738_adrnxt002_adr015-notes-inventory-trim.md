# Replace the generated-document inventory in ADR-015 Notes by a pointer

## Priority
Low

## Summary
ADR-015 Implementation Notes list the generated documents (the paragraph at line 123 and its eight bullets) and the fact manifests (the `Fact manifests:` bullet). Both lists mirror `tools/generate_reference_table.py` (`DOMAIN_DOCS`, `DOMAIN_GENERATORS`) and `registry/manifests/`, and each change to them has needed an approved amendment. Replace the two lists by a pointer to those sources and keep the decisions in Notes.

## Background
- `docs/10_adr/adr_02_07_015_docs-reference-document-class-disposition.md` Implementation Notes list seven domains with eight documents and a `Fact manifests:` bullet naming nine manifests, followed by the Entry field contract (Explicit in code of the ADR).
- The Approval Record carries three approved amendments (2026-11-19, 2026-12-04, 2026-12-06) whose subjects include only keeping these lists in step with the generator (adding `agent_14_reference-api-subpackages-generated.md`, `agent_08_04`, and the `agent_config_migration` domain and manifest). That is the maintenance cost this issue removes.
- Adversarial verification (2026-12-24, issue-to-plan): two claims of the first version were wrong and are withdrawn. (1) The `rag` domain is a stdout-only generator (`DOMAIN_DOCS` has no entry for it, and no document carries its guard block), so the Notes list of generated documents is accurate today; there is no current drift. (2) `registry/manifests/prompt_source.toml` is not a contract manifest: it is the typed system-prompt source read by `scripts/agent/prompt_source.py`, so the ADR correctly omits it. The motivation is the recurring amendment cost, not present error.
- The Completion Checklist of ADR-015 has an item `The documents listed in Implementation Notes declare class: Reference in their front matter`; it depends on the list and must be reworded when the list is replaced.
- The ADR Change Protocol (`governance_01`) says an edit that does not change the decision (wording, evidence, references) does not reopen approval. Implementation Notes and the Completion Checklist are not Decision text, so no pending bullet or ledger entry is needed (corrects the first version of this issue).
- The bullets that record decisions stay: the `component_mandatoriness` manifest rendering the `agent_08_04` table, `adr_authority` having a source and no manifest (a maintainer decision), and the deferred `architecture_assumptions` manifest.

## Problem
Two lists in Implementation Notes duplicate tool tables; each change to the tool has needed an approved amendment of the ADR, although the lists carry no decision.

## Reason for Change
Low: the lists are accurate today; removing them lowers future amendment cost. Do it when ADR-015 is next touched.

## Implementation Intent
Replace the paragraph that lists the generated documents (the paragraph starting `Documents carrying a generated guarded block` and its eight bullets, and the line `See Implementation References for the tool list.`) by one sentence: the documents carrying a guarded block are those named by `DOMAIN_DOCS` in `tools/generate_reference_table.py`, and `uv run python tools/generate_reference_table.py --check` verifies them. Replace the `Fact manifests:` name list by a pointer to `registry/manifests/` while keeping the rendering-manifest, `component_mandatoriness`, `adr_authority`, and `architecture_assumptions` bullets and the Entry field contract. Reword the Completion Checklist item so that it names the documents carrying a guarded block instead of the Notes list. Write no approval text and add no pending bullet.

## Target Files or Areas
- `docs/10_adr/adr_02_07_015_docs-reference-document-class-disposition.md` (Implementation Notes and Completion Checklist)

## Required Changes
- Replace the generated-document list and the `Fact manifests:` name list as described.
- Reword the Completion Checklist item that depends on the list.
- Verify that the checklist claim still holds: every document carrying a guarded block declares `class: Reference`.

## Constraints
- No Decision Detail text, INV, or Approval Record bullet changes.
- Follow `skills/DESIGN.md` Docs content policy: no implementation-location mapping.

## Acceptance Criteria
- The Notes carry no document or manifest name list and keep the field contract and the decision bullets; the checklist item names the documents by their guarded block.
- `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_adr_structure.py`, `check_adr_reference.py`, and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
Not required: documentation only.

## Documentation Impact
ADR-015 Implementation Notes and Completion Checklist.

## Out of Scope
- Changing the generator or any generated document.
- The Decision, Scope, INV-01, and Approval Record.

## Dependencies
- N/A: none (sibling check found no open item).

## Unresolved Questions
- N/A: none (the first version's question on the `rag` domain is resolved above).

## AI Implementation Instruction
Wording only. Do not edit generated blocks. Stop and report if a document with a guarded block lacks `class: Reference`.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-130738
- **Related target files**: `docs/10_adr/adr_02_07_015_docs-reference-document-class-disposition.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
