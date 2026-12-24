# Correct ADR-009 on normalized_content of Japanese Markdown heading chunks

## Priority
Medium

## Summary
ADR-009 INV-04, Decision Detail 5, and one Implementation Notes sentence say that Markdown heading chunks have `normalized_content = NULL`. The code and a test normalize Japanese Markdown heading chunks, so the rule is wrong for Japanese `.md` sources. Limit the statements to non-Japanese sources.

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
Restrict INV-04, Decision Detail 5, and the Notes sentence to non-Japanese sources, for example: `For English, code, and text not subject to normalization — including Markdown heading chunks of non-Japanese sources — normalized_content = NULL, falling back to content`, and state that a Japanese Markdown heading chunk carries the Sudachi-normalized value like any Japanese chunk. Because this corrects a Decision Detail and an Invariant, write it in the pending form with a new ledger entry; the implementer writes no approval text and does not renumber any Decision Detail or INV ID.

## Target Files or Areas
- `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` (INV-04, Decision Detail 5, Implementation Notes sentence, and the Verification row that cites INV-04 if its wording changes)
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (new ledger entry)
- `docs/10_adr/adr_01_index.md` and `registry/manifests/invariant_coverage.yaml` only if the INV-04 text appears there (regenerate the manifest with `uv run python tools/generate_reference_table.py --manifests`)

## Required Changes
- Re-read the chunker lines and the test before editing; confirm the Japanese behavior.
- Edit INV-04, Decision Detail 5, and the Notes sentence as above.
- Check whether a test verifies INV-04 for the non-Japanese heading case; if the Verification row cites a test, confirm it still matches the narrowed wording.
- Add the pending bullet and ledger entry (next unused `AAL-NNN`; the highest used so far is AAL-053).

## Constraints
- No INV ID, Decision Detail number, or existing Approval Record bullet changes.
- The implementer writes no approval text.
- Documents are written in English.

## Acceptance Criteria
- INV-04, Decision Detail 5, and the Notes sentence no longer claim that Japanese Markdown heading chunks have a NULL `normalized_content`.
- A pending bullet cites an existing ledger entry.
- `uv run python tools/check_adr_structure.py`, `check_adr_reference.py`, `check_adr_invariant_matrix.py`, `check_adr_authority.py`, and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
Run `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` to confirm that the pinned behavior still passes; no test change is expected.

## Documentation Impact
ADR-009 and the approval ledger.

## Out of Scope
- Changing the chunker or its tests.
- The rag chapter wording (already correct).

## Dependencies
- N/A: none (sibling check: `uv run python tools/view_workitem.py list --dir all --since 20261124 --grep "normalized_content|ADR-009"` shows archived items only).

## Unresolved Questions
- Whether any other ADR-009 statement (for example the `min_chunk` discard of short heading sections) differs from `_chunk_markdown_by_heading` is 不明; this issue covers only the normalization clause.
- Whether a test verifies the non-Japanese heading case under INV-04 is Needs confirmation; the Verification row for INV-04 cites `tests/rag/test_fts_fallback.py` and `tests/rag/test_fts_japanese.py`, which the implementer must read.

## AI Implementation Instruction
Edit ADR-009 and the ledger only. Stop and report if the chunker or the test no longer shows the Japanese normalization.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-133551
- **Related target files**: `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `scripts/rag/ingestion/chunk_splitter.py`
