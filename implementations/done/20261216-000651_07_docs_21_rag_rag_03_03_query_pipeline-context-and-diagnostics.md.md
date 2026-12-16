## Goal
- Add one sentence to the `### 4.3 get_diagnostics() Return Value` paragraph of `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` stating that `SearchDiagnostics` in the `search_diagnostics` sub-dict is the only carrier of per-run search-failure counts and that the pipeline holds no cumulative counter (REQ-007).

## Scope
**Release unit**: replacement coverage and ownership record

## Assumptions
- Verified at HEAD 146f02001: `:45` the `### 4.3 get_diagnostics() Return Value` heading, `:47` the payload paragraph ending with the `disabled`/`skipped` clarification and containing "The authoritative key set is the method itself.", `:49` the note that the structured payload is not exposed on any HTTP endpoint, `:41-43` the `### 4.2 SearchDiagnostics` per-leg counter paragraph. Matches the Plan's recorded evidence.
- `rg -n "stat_search_embed_failed|stat_search_fts_errors" docs` returns nothing at HEAD, and the only `cumulative` match in the rag and mcp documentation trees is `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md:128` about `/mcp` serialization statistics, so no other page needs a correction (Plan Documentation Impact).
- `Gated`: `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 11 (its phases 8 and 11 edit this page). That Plan is Frozen and archived but its phases are unexecuted, so the paragraph must be re-located by content (Plan `Depends on` bullet 1, Phase 4).

## Design decisions
- Add one sentence to the existing paragraph rather than rewrite the section: the page already describes the payload and its non-exposure, and the gap is only the ownership statement (Plan Documentation Impact).
- State the current shape only, with no removal history: the Issue asks for `rag_04_dto-models-types.md:67-68`-style "removed" phrasing, and this Plan follows the opposite convention the Frozen `piprev004`, `piprev005`, and `piprev006` plans established, with the guard module and commit message carrying the record (Plan Assumptions, documented deviation).

## Alternatives considered
- Add a new subsection about the removed counters - rejected: it would be removal history in a page that states current shape only (REQ-007).
- Also edit `docs/21_rag/rag_04_dto-models-types.md` or `docs/21_rag/rag_03_01_query_pipeline-overview.md` - rejected: `docs/00_index.md:183` routes this change to this page alone, and neither page names the counters (Plan Documentation Impact).

## Implementation
### Target file
`docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`

### Procedure
1. Plan Phase 4 (commit 3): after the gated `piprev001` phases 8 and 11 land, re-read the `### 4.3 get_diagnostics() Return Value` section and locate the payload paragraph by content (by the sentence "The authoritative key set is the method itself.") (REQ-007).
2. Insert one sentence immediately after that sentence: per-run search-failure counts are carried only by `SearchDiagnostics` in the `search_diagnostics` sub-dict, and the pipeline holds no cumulative counter (REQ-007; AC-6).
3. Keep the `### 4.2` per-leg paragraph, the `> **Note:**` block, and every other section byte-identical, re-reading them after the gated edits land (REQ-008).
4. Run `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain rag`, and `uv run python -m tools.check_compat_shims --check-removed-names --check-doc-symbols` (Plan Phase 4; AC-6).

### Method
- Content-anchored single-sentence insertion; verified by the two docs checkers reporting no finding and by grepping the page for the forbidden history words (AC-6).

### Details
- Present tense only: the page contains none of "removed", "previously", "no longer" (REQ-007; AC-6).
- Reference the model as `SearchDiagnostics` and the payload key as `search_diagnostics`, matching the page's existing naming (REQ-007).

## Compatibility considerations
- The page is also edited earlier by the Frozen `piprev001` (phases 8, 11) and later by `plans/20261215-120829_piprev011_false-lazy-import-claims.md` and `plans/20261215-125921_piprev012_leg-failure-taxonomy.md`; each edit occupies a different region and lands first-come re-located by content (Plan Assumptions, Step 8b overlaps).
- `uv run python tools/generate_reference_table.py --check` has nothing new to compare: the generated rag reference content is configuration and DTO tables (Plan Documentation Impact).

## Security considerations
- N/A: documentation-only change.

## Rollback considerations
- One sentence reverts as text within the commit-3 unit; the ownership record would then exist only in the guard module (Plan Release units).

## Validation plan
- `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain rag` report no finding (Plan Validation plan; AC-6).
- `uv run python -m tools.check_compat_shims --check-removed-names --check-doc-symbols` reports no finding (AC-6).
- The page contains none of the strings "removed", "previously", "no longer" after the edit (AC-6).

## Completion criteria
- The `### 4.3` paragraph states the single carrier and the absence of a pipeline-level cumulative counter, no history phrasing appears on the page, and the docs checkers report nothing (REQ-007; AC-6).

## Out of Scope
- Any other documentation page (Plan Documentation Impact); the `> **Note:**` block's HTTP-exposure statement (already correct); the removal record itself, which lives in `tests/rag/test_removed_pipeline_counters.py` and the commit message (seq 05).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the 4.3 payload paragraph after the gated landings and insert the ownership sentence in the commit-3 commit (Plan Phase 4) | Completed | 2026-12-16 | 2026-12-16 | REQ-007; AC-6; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 11 - its phases 8 and 11 edit this page and shift the cited lines executed in commit b40a5fe67; docs gates and Plan Phase 5 checks green |
| 2 | Run check_docs_quality.py, check_docs_consistency.py --domain rag, and check_compat_shims (Plan Phase 4) | Completed | 2026-12-16 | 2026-12-16 | AC-6 executed in commit b40a5fe67; docs gates and Plan Phase 5 checks green |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-007
- **Source issue**: issues/20261214-204008_piprev008_unread-cross-run-counters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-101408_piprev008_unread-cross-run-counters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-000651
- **Related target files**: `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`

## Adversarial Verification (2026-12-16)
- Confirmed at HEAD 7bf09298c: the gated `piprev001` page edits have landed; `### 4.3 get_diagnostics() Return Value` heading at `:45`, payload paragraph at `:47` containing "The authoritative key set is the method itself." and ending with the `disabled`/`skipped` clarification, `> **Note:**` block at `:49`, `### 4.2` per-leg paragraph at `:41-43`. Insert after the authoritative-key-set sentence inside the `:47` paragraph.
- AC-6 wording correction: the page already contains "no longer" at `:43` and "was removed" at `:49` in pre-existing text outside this row's edit region; the no-history-phrasing check applies to the inserted sentence and the edited paragraph, and those pre-existing strings must not be touched (different Plan's regions; a whole-page grep would demand out-of-scope edits).
- `rg -n "stat_search_embed_failed|stat_search_fts_errors" docs` re-measured empty; `rg -n "cumulative" docs/21_rag` empty.
