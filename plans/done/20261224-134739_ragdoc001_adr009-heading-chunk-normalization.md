## Goal
- Correct ADR-009 INV-04, Decision Detail 5, and the Notes sentence so that Markdown heading chunks have a NULL `normalized_content` only for non-Japanese sources.

## Priority
Medium

## Scope
- **In-Scope**: INV-04, Decision Detail 5, and the Implementation Notes sentence of ADR-009, and one new ledger entry.
- **Out-of-Scope**: The chunker, its tests, the rag chapters, ADR numbering, and approval text.
- **Dependencies**: N/A: none.


## Background
- `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` INV-04: `For English, code, and text not subject to normalization — including Markdown heading chunks — normalized_content = NULL, falling back to content`; Decision Detail 5 carries the same clause (merged from the former Decision Detail 10 by the ADR-009 cleanup of 2026-12-24); the Implementation Notes sentence on `ChunkSplitter` says English text, code blocks, and Markdown heading chunks get an empty `normalized_content` (Explicit in code of the ADR: `rg -n "heading" docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`).
- `scripts/rag/ingestion/chunk_splitter.py` `_chunk_markdown_by_heading` (lines 412 to 425): for `lang == "ja"` a heading section within `md_snippet_max_chars` gets `normalized = self._normalize_ja_sentence(prepared) or None`; for other languages the value stays empty (Explicit in code).
- `tests/rag/ingestion/test_chunk_splitter.py` (class documented as `REQ-004: ja .md sources must follow Japanese chunking semantics with normalized pairs`, and `test_ja_markdown_strategy_pin_is_heading`) pins the Japanese behavior (Explicit in code).
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` line 57 already states the correct rule: `Japanese chunks routed through heading chunking therefore carry non-empty normalized_content`; `rag_04_dto-models-types.md` line 37 says `normalized_content` is always `None` for crawl artifacts, English chunks, and code chunks (consistent).
- Origin: INV-04 and the former Decision Detail 10 carried the broad wording before this review; the ADR-009 cleanup (plan adrimp004, approved as AAL-053) merged it into Decision Detail 5 without comparing it with the chunker. This issue corrects both.
- Adversarial verification (2026-12-24, issue-to-plan): confirmed. Which side is wrong? The code side is intentional: the test class documented as `REQ-004: ja .md sources must follow Japanese chunking semantics with normalized pairs` in `tests/rag/ingestion/test_chunk_splitter.py` pins `test_ja_in_section_stays_whole_but_carries_normalized` and `test_ja_oversized_chunks_carry_non_empty_normalized`, and `rag_02_03` states the same rule, while ADR-009 Decision Detail 3 and 4 say Japanese text is normalized. The ADR wording is the outlier, so the ADR is narrowed (the alternative, changing the chunker to emit NULL for Japanese Markdown, would break an approved requirement and is rejected).
- Non-Japanese Markdown heading sections emit an empty value that `scripts/rag/ingestion/chunk_splitter.py` line 663 stores as `None` (`norm_content or None`), so the narrowed INV-04 is true for them.
- The index and the manifest carry no copy of the INV-04 wording that needs editing (`rg -n "ADR-009 INV-04" docs/10_adr/adr_01_index.md` finds no row; the matrix lists ADR-009 invariants by range), but the plan step must re-check after the edit with `uv run python tools/check_adr_invariant_matrix.py`.
- Approval path (ADR Change Protocol in `governance_01`): the change alters Decision text and an Invariant, so a new approval is needed; the recommended path is the pending form with ledger entry AAL-054 (the next unused id after AAL-053), as for the earlier ADR-017 and ADR-009 amendments.

## Problem
The ADR states, as an invariant, a rule that the implementation and its test contradict for Japanese Markdown sources, so a reader of the ADR would expect NULL where the index holds Sudachi text.

## Reason for Change
Medium: it is a wrong invariant in an Accepted ADR, found by reading code, and one of the three statements was re-stated by a change made in this review series. No runtime behavior is wrong.

## Implementation Intent
Narrow the three statements to non-Japanese Markdown heading chunks and state that a Japanese Markdown heading chunk carries the Sudachi-normalized value. The adversarial check showed the code side is intentional (test class REQ-004, `rag_02_03`), so the ADR is the outlier. The change alters Decision text and an Invariant, so it is written in the pending form with a new ledger entry (AAL-054 unless a higher id exists); no approval text is written and no ID or number changes.

## Requirements
- `REQ-001`: ADR-009 INV-04, Decision Detail 5, and the `ChunkSplitter` Notes sentence limit the NULL rule for Markdown heading chunks to non-Japanese sources; a pending bullet cites a ledger entry that exists.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | Modify INV-04, Decision Detail 5, the Notes sentence at line 266, and add one pending Approval Record bullet. | The three statements claim NULL for all Markdown heading chunks, but `_chunk_markdown_by_heading` normalizes Japanese sections. | `REQ-001`, `AC-1` | INV-04 at line 168, Decision Detail 5 at line 70, Notes at line 266; `chunk_splitter.py` lines 412-425 (checked in Step 3) | N/A: documentation | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify Part 5 Active Items by adding one ledger entry for the amendment. | A pending bullet must cite a ledger entry. | `REQ-001`, `AC-1` | Part 5 Active Items is empty at plan time (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | `_chunk_markdown_by_heading` shows the Japanese normalization. | `REQ-001` |
| `tests/rag/ingestion/test_chunk_splitter.py` | Pins the Japanese heading behavior (REQ-004 class). | `REQ-001` |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | States the correct rule at line 57. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): INV-04, Decision Detail 5, and the Notes sentence no longer claim NULL for Japanese Markdown heading chunks; a pending bullet cites an existing ledger entry; no INV ID or Decision Detail number changes; `uv run python tools/check_adr_structure.py`, `check_adr_reference.py`, `check_adr_invariant_matrix.py`, `check_adr_authority.py`, `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q`, and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `REQ-001`: documentation checks and the cited test run.

## Documentation Impact
- ADR-009 and the approval ledger (`REQ-001`).

## Assumptions
- The ledger is empty after the AAL-053 approval; the highest used id is AAL-053, so the entry is AAL-054 unless the file shows a higher id.
- `check_adr_preservation.py` always errors on INV changes and is not a gate; the diff is reviewed by hand.
- The index and manifest carry no copy of the INV-04 wording (re-checked after the edit).
- Compatible overlap (judged at post-freeze): the Frozen Plans `govdoc002` and `govdoc003` edit existing text of `governance_03` (the AAL-044 Decision field and the NC-015 Evidence line), while this Plan adds a new entry under Part 5 Active Items; the regions are disjoint, and whichever Plan is implemented later re-reads the file before editing. Note: the AAL-044 entry no longer exists in `governance_03` (its approval was recorded and the entry removed), so `govdoc002` needs its own re-check; that is outside this Plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner wants the ADR narrowed or the chunker changed. | No owner statement; the test REQ-004 and `rag_02_03` show the code is intended. | The recommended narrowing stands; the pending bullet keeps the decision with the owner. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | Modify | Low | N/A | N/A | none |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | N/A | N/A | none |

## Design
- Decision: narrow the ADR. Rejected: changing the chunker (it would break an approved requirement).
- Path A: two documentation files (checked in Step 3).
- Consumer scan: no document outside the ADR cites the INV-04 wording.

## Implementation steps
1. **Phase 1: Text**
   - [ ] Update INV-04, Decision Detail 5, the Notes sentence, and the pending bullet of ADR-009 (`REQ-001`; `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`).
   - [ ] Update Part 5 of the ledger with the new entry (`REQ-001`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
2. **Phase 2: Verification**
   - [ ] Run the checks in Validation plan and `uv run python tools/run_validation_gates.py`; no deploy step (documentation only; `REQ-001`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| the edited documents | Documentation checks | `uv run python tools/check_adr_structure.py`, `check_adr_reference.py`, `check_adr_invariant_matrix.py`, `check_adr_authority.py`, and `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: the narrowed wording is read as a new rule for non-Japanese sources → **Mitigation**: it restates the current behavior that the chunker already has for those sources.
- **Risk**: a second ADR-009 statement about heading chunks is missed → **Mitigation**: Step 3 searches the ADR for `heading` and the Verification rows for INV-04.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit ADR-009 and add the ledger entry | Completed | — | 20261224-140329 |  |
| 2 | Verify | Completed | — | — | gates 18 Pass, full suite no new failure |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-140306_01_docs_10_adr_adr_02_06_009_rag-fts5-text-separation.md.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261224-140306_02_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-133551_ragdoc001_adr009-heading-chunk-normalization.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-134739
- **Evidence revision**: 2fc9bff331e0dbc2c699a908e084aa5f91771b7d
- **Related target files**: {paths} — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (adversarially re-verified) | `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | 1 | AC-1 | N/A: documentation only | Verified |
| REQ-001 | Issue Required Changes (adversarially re-verified) | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1, 2 | AC-1 | N/A: documentation only | Verified |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-140306 -->
