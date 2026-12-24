# Replace the generated-document inventory in ADR-015 Notes by a pointer

## Priority
Low

## Summary
ADR-015 Implementation Notes list the generator domains, the generated documents, and the fact manifests. Those lists mirror `tools/generate_reference_table.py` and `registry/manifests/` and go stale; keep the entry field contract and point to the tool.

## Background
- `docs/10_adr/adr_02_07_015_docs-reference-document-class-disposition.md` Implementation Notes list seven domains with their documents, nine fact manifests, and the rendering manifests, followed by the Entry field contract (Explicit in code of the ADR).
- `tools/generate_reference_table.py` `DOMAIN_GENERATORS` has nine domains: rag, mcp, deployment, agent, agent_subpackages, eventbus, memory, mandatoriness, agent_config_migration (Explicit in code: `rg -n "DOMAIN_GENERATORS" tools/generate_reference_table.py`); the ADR text does not mention `rag`, and no document under `docs/` carries a `generate_reference_table.py` guard block for it (`rg -l "AUTO-GENERATED: generate_reference_table.py" docs` lists eight documents).
- `registry/manifests/` holds 13 files including `prompt_source.toml`, which the ADR list does not mention (Explicit in code: `ls registry/manifests`).
- The same stale-inventory pattern was removed from ADR-019 in the earlier ADR review (plans archived under `plans/done/`).

## Problem
An inventory that mirrors a tool's tables becomes wrong when the tool changes and nobody is told; it already omits one domain and one manifest-directory file.

## Reason for Change
Low: the listed documents are accurate today. The cost is future drift, so do it when ADR-015 is next touched.

## Implementation Intent
Keep the decision, the Scope, the Entry field contract, and the rule that manifests are generated; replace the document and manifest lists by a sentence pointing to `DOMAIN_GENERATORS` and the manifest directory as the sources of truth. Because the Notes carry approved amendments (2026-12-04, 2026-12-06, 2026-11-19) naming those lists, write the change in the pending form with a new ledger entry and do not edit the existing approval bullets.

## Target Files or Areas
- `docs/10_adr/adr_02_07_015_docs-reference-document-class-disposition.md`
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (new ledger entry)

## Required Changes
- Reread the Notes and the three amendment bullets that cite the lists.
- Replace the lists with a pointer; keep the field contract bullets.
- Add the pending bullet and ledger entry (next unused `AAL-NNN`).

## Constraints
- No Decision Detail text, INV, or existing approval bullet changes.
- Follow `skills/DESIGN.md` Docs content policy: no implementation-location mapping.

## Acceptance Criteria
- The Notes carry no document or manifest list and keep the field contract; `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_adr_structure.py`, `check_adr_reference.py`, and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
Not required: documentation only.

## Documentation Impact
ADR-015 and the ledger.

## Out of Scope
- Changing the generator or any generated document.

## Dependencies
- N/A: none (sibling check found no open item).

## Unresolved Questions
- Whether the `rag` domain is intentionally without a guarded document is 不明 (read the generator before editing).

## AI Implementation Instruction
Wording only. Do not edit generated blocks.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-130738
- **Related target files**: `docs/10_adr/adr_02_07_015_docs-reference-document-class-disposition.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
