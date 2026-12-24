## Goal
- Remove the generated-document and fact-manifest name lists from ADR-015 Implementation Notes so that a generator change no longer needs an ADR amendment.

## Priority
Low

## Scope
- **In-Scope**: ADR-015 Implementation Notes (document list paragraph and `Fact manifests:` bullet) and the one Completion Checklist item that depends on the list.
- **Out-of-Scope**: Decision text, INV-01, the Approval Record, the generator, and generated documents.
- **Dependencies**: N/A: none.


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
Replace the paragraph that lists generated documents by a sentence naming `DOMAIN_DOCS` in `tools/generate_reference_table.py` and `--check`; replace the `Fact manifests:` name list by a pointer to `registry/manifests/`; keep the rendering-manifest, `component_mandatoriness`, `adr_authority`, `architecture_assumptions` bullets and the Entry field contract; reword the Completion Checklist item so it names the documents carrying a guarded block. The adversarial check withdrew two claims of the issue (no `rag` drift, `prompt_source.toml` is not a manifest) and found the checklist dependency; Notes and the checklist are not Decision text, so no approval text is written.

## Requirements
- `REQ-001`: ADR-015 Implementation Notes carry no generated-document or fact-manifest name list, keep the decision bullets and the Entry field contract, and the Completion Checklist item no longer depends on the removed list.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_07_015_docs-reference-document-class-disposition.md` | Modify Implementation Notes and the Completion Checklist item. | The lists mirror `DOMAIN_DOCS` and `registry/manifests/`, and each change of them has needed an approved amendment. | `REQ-001`, `AC-1` | Notes at lines 121-141; checklist item at line 207; all eight guarded documents declare `class: Reference` (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/generate_reference_table.py` | `DOMAIN_DOCS` and `DOMAIN_GENERATORS` are the sources the pointer names. | `REQ-001` |
| `docs/00_governance/governance_01_documentation-policy.md` | ADR Change Protocol: a wording or evidence edit does not reopen approval. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the Notes contain neither the eight-document list nor the nine manifest names, still contain the Entry field contract and the decision bullets, and the checklist item names the documents by their guarded block; `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_adr_structure.py`, `check_adr_reference.py`, and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `REQ-001`: documentation checks only.

## Documentation Impact
- ADR-015 Implementation Notes and Completion Checklist (`REQ-001`).

## Assumptions
- Implementation Notes and the Completion Checklist are not Decision text; the edit changes no decision and needs no pending bullet (`governance_01` ADR Change Protocol).
- Every document carrying a guarded block declares `class: Reference` (checked at plan time for the eight documents).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner wants the lists kept for readers. | No owner statement. | The recommended pointer stands unless the owner objects. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_07_015_docs-reference-document-class-disposition.md` | Modify | Low | N/A | N/A | none |

## Design
- Decision: pointer to the tool tables. Rejected: keeping the lists (three amendments in two months were spent keeping them in step).
- Path A: one documentation file (checked in Step 3).
- Consumer scan: no other document cites the lists (checked in Step 3).

## Implementation steps
1. **Phase 1: ADR text**
   - [ ] Update the Implementation Notes lists and the Completion Checklist item as described (`REQ-001`; `docs/10_adr/adr_02_07_015_docs-reference-document-class-disposition.md`).
2. **Phase 2: Verification**
   - [ ] Run the generator check, the ADR checkers, and `uv run python tools/run_validation_gates.py`; no deploy step (documentation only; `REQ-001`; `docs/10_adr/adr_02_07_015_docs-reference-document-class-disposition.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| the ADR document | Documentation checks | `uv run python tools/check_adr_structure.py`, `check_adr_reference.py`, and `uv run python tools/run_validation_gates.py` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: removing a bullet that records a decision (for example the `adr_authority` manifest status) → **Mitigation**: those bullets are named as kept in the intent and AC-1.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the ADR text | Completed | — | 20261224-131948 |  |
| 2 | Verify | Completed | — | 20261224-131948 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-131621_01_docs_10_adr_adr_02_07_015_docs-reference-document-class-disposition.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-130738_adrnxt002_adr015-notes-inventory-trim.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-131117
- **Evidence revision**: 55e91d2a405da317819167cd4125d915e0184532
- **Related target files**: {paths} — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (adversarially re-verified) | `docs/10_adr/adr_02_07_015_docs-reference-document-class-disposition.md` | 1, 2 | AC-1 | N/A: documentation only | Verified |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-131621 -->
