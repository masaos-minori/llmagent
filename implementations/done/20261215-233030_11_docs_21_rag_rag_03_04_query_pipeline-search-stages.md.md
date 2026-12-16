## Goal
- Rewrite the `rrf_k` configurability bullet of `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` so it names the owner (`_DEFAULTS_FOR_ALL` in `rag/config_resolution.py`), the default `60`, and that values below 1 fail at config resolution, keeping the formula sentence intact (REQ-008).

## Scope
**Release unit**: documentation and hand-off

## Assumptions
- Verified at HEAD 146f02001: `:51` "Merges `ctx.search_results` using Reciprocal Rank Fusion: `score = sum(1 / (rrf_k + rank))`."; `:52` "- `rrf_k` is configurable (`cfg.rrf_k`)."; `:65` the `use_rrf=True` table row repeating the formula; `:73` the `use_rrf=false` startup-warning sentence. Matches the Plan's recorded evidence.
- `Gated`: `plans/done/20261215-085053_piprev005_unconsumed-repository-api.md` phases 6, 7 rewrite this page's retrieval and scorer sections (its phase 6 names the live callables and prefixes the two names at `:41-42`), shifting this page's line numbers. That Plan is Frozen and archived but its phases are unexecuted, so the bullet must be re-located by content (Plan `Depends on` bullet 3).
- Adversarial verification 2026-12-16 at HEAD f00ed6e33: all five gated Plans have landed (piprev005 phase 6 in commit `e25de2eb0`); despite the page edits, the four recorded anchors re-confirmed byte-identical at `:51`, `:52`, `:65` and `:73` - the gated edits touched regions whose net line effect left these numbers measure.
- The formula sentence (`:51`), the `use_rrf=True` table row, and the startup-warning sentence stay as they are (REQ-008, REQ-009).

## Design decisions
- Rewrite the existing bullet in place rather than add a new paragraph: the page already carries the configurability statement, and the Issue's Required Changes are that no page may keep the formula without the default (Plan target-file row).
- State the owner as `_DEFAULTS_FOR_ALL` in `rag/config_resolution.py` for the rag layer, without claiming it supplies the shipped MCP value - the MCP file is that process's own source (Plan Assumptions; no-parity sentence rejection).

## Alternatives considered
- Also editing the `:65` table row - not needed: the row states the formula, which stays correct; the owner and default belong in the bullet (REQ-008).
- Adding a benchmark or tuning hint - rejected: `:75` already records that no quantitative benchmark exists, and retuning is out of scope (UNK-04).

## Implementation
### Target file
`docs/21_rag/rag_03_04_query_pipeline-search-stages.md`

### Procedure
1. Plan Phase 5 (commit 3): after the gated `piprev005` phase 6 lands, re-read the FusionStage section and locate the "`rrf_k` is configurable" bullet by content (REQ-008).
2. Rewrite the single bullet so it states: the formula is unchanged; `rrf_k`'s rag-layer default is `60`, owned by `_DEFAULTS_FOR_ALL` in `rag/config_resolution.py`; values below 1 are rejected at config resolution. One bullet, present tense (REQ-008; AC-6).
3. Keep every other section of the page byte-identical, including the `use_rrf=False` warning sentence the gated Plan also touches - re-read after its edit lands (REQ-009).

### Method
- Content-anchored rewrite; after the commit run `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain rag` (no findings) - `check_function_references` tolerates `_DEFAULTS_FOR_ALL` because it is a map name, not a backticked `name()` call (Plan Design decision 4, Compatibility impact).

### Details
- No removal or history phrasing ("removed", "previously", "no longer") on the page (REQ-008; AC-6).
- Use the `rag/config_resolution.py` path form the page already uses for source references.

## Compatibility considerations
- This page is also edited by the Frozen `piprev005` (phases 6, 7) and targeted by `plans/20261215-120829_piprev011_false-lazy-import-claims.md` and `plans/20261215-125921_piprev012_leg-failure-taxonomy.md` in later positions of the execution order; each edit occupies a different region and lands first-come re-located by content (Plan Assumptions, Step 8b overlaps).
- `docs/21_rag/rag_05_04-error-handling-reference.md` already documents the startup config-validation failure path the new rejection joins and needs no edit (Plan Reference Files).

## Security considerations
- The page now tells the operator that a below-1 value fails at startup, matching the enforced behavior (AC-6).

## Rollback considerations
- One bullet reverts as text within the commit-3 unit; reverting the whole commit series restores the page's pre-Plan state (Plan Release units).

## Validation plan
- `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain rag` report no issues (Plan Validation plan; AC-6).
- `uv run python -m tools.check_compat_shims --check-removed-names --check-doc-symbols` reports no finding (AC-6).
- The page contains none of the strings "removed", "previously", "no longer" after the edit (AC-6).

## Completion criteria
- The bullet names the owner, the default `60`, and the below-1 rejection; the formula sentence and every other region of the page are unchanged; the docs checkers report nothing (REQ-008; AC-6).

## Out of Scope
- The `use_rrf=False` mode text and warning (Plan Scope Out-of-Scope); the other three documentation pages (seq 12-14); any benchmark or tuning statement (UNK-04); the retrieval-section rewrite `piprev005` phase 6 performs before this row executes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the FusionStage section after the gated landings and rewrite the `rrf_k` bullet in the commit-3 commit (Plan Phase 5) | Completed | 2026-12-16 | 2026-12-16 | REQ-008; AC-6; Gated: plans/done/20261215-085053_piprev005_unconsumed-repository-api.md phases 6, 7 - rewrites this page's retrieval and scorer sections and shifts the cited lines executed in commit 00708a81f; docs gates and Plan Phase 6 checks green |
| 2 | Run check_docs_quality.py, check_docs_consistency.py --domain rag, and check_compat_shims (Plan Phases 5, 6) | Completed | 2026-12-16 | 2026-12-16 | AC-6 executed in commit 00708a81f; docs gates and Plan Phase 6 checks green |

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
- **Requirement ID**: REQ-008
- **Source issue**: issues/20261214-204007_piprev007_single-source-rrf-k.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-094805_piprev007_single-source-rrf-k.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-233030
- **Related target files**: `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`
