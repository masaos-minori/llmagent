## Goal
- Add the default value `60` to the `FusionStage` line of the pipeline diagram in `docs/21_rag/rag_03_01_query_pipeline-overview.md`, so the overview page is not vaguer than the stage page it summarizes (REQ-008).

## Scope
**Release unit**: documentation and hand-off

## Assumptions
- Verified at HEAD 146f02001: the diagram line at `:39` reads `[3] FusionStage      — Merges via RRF (Σ 1/(rrf_k+rank); rrf_k is configurable), or deduplication only when use_rrf=False`. Matches the Plan's recorded evidence.
- `Gated`: `plans/done/20261215-075115_piprev003_refiner-concern-split.md` phase 8 ("Disambiguate the refiner naming in `docs/21_rag/rag_03_01_query_pipeline-overview.md`") edits the same page - its phase 8 names the policy-layer function in the pipeline diagram line and the augment result-chain row. That Plan is Frozen and archived but its phase is unexecuted, so the diagram must be re-read and the `FusionStage` line located by content (Plan `Depends on` bullet 7).
- The gated edit touches the refiner sentence of the diagram and the augment chain, not the `FusionStage` segment; the two edits occupy different text and neither contradicts the other (Plan Assumptions, Step 8b overlap judgment).
- Adversarial verification 2026-12-16 at HEAD f00ed6e33: the gate is satisfied - piprev003 phase 8 landed in commit `7565e6f03`; the `FusionStage` diagram line re-confirmed byte-identical at `:39`.

## Design decisions
- Extend the existing parenthetical in place - `(Σ 1/(rrf_k+rank); rrf_k defaults to 60 and is configurable)` in content form - rather than add a new diagram line, keeping the one-line-per-stage shape of the diagram (REQ-008).
- State the default only, not the owner: the owner sentence belongs on the configuration and stage pages; the overview stays a summary (Plan target-file row: "add the default value to the `FusionStage` line").

## Alternatives considered
- Copying the full owner sentence from seq 11 into the diagram - rejected: it lengthens a diagram line and duplicates text across pages with different scopes (Plan target-file row).
- Leaving `rrf_k is configurable` unchanged and adding a footnote - rejected: the Issue's Required Changes are that each page gains the default it lacks, and a footnote below a code-block diagram is not the page's style.

## Implementation
### Target file
`docs/21_rag/rag_03_01_query_pipeline-overview.md`

### Procedure
1. Plan Phase 5 (commit 3): after the gated `piprev003` phase 8 lands, re-read the pipeline diagram and locate the `FusionStage` line by content (REQ-008).
2. Rewrite that single line so the RRF parenthetical states the default `60` alongside configurability, keeping the `use_rrf=False` deduplication clause byte-identical and keeping the refiner naming text `piprev003` wrote (REQ-008, REQ-009).
3. Change no other line of the page (REQ-009).

### Method
- Content-anchored single-line rewrite inside the fenced diagram block; after the commit run `uv run python tools/check_docs_quality.py` (no finding) (Plan Validation plan).

### Details
- No removal or history phrasing on the page (REQ-008; AC-6).
- The `Σ 1/(rrf_k+rank)` formula text stays as written (REQ-008).

## Compatibility considerations
- `piprev003`'s phase 8 lands on this page first (gated); `plans/20261215-120829_piprev011_false-lazy-import-claims.md` and `plans/20261215-125921_piprev012_leg-failure-taxonomy.md` target the page later in the execution order; the recorded `:39` number is a baseline and every landing re-locates by content (Plan Assumptions, Step 8b).
- The page is a hand-written overview, not a generated reference, so `uv run python tools/generate_reference_table.py --check` is unaffected (Plan Documentation Impact).

## Security considerations
- N/A: text-only change (REQ-008).

## Rollback considerations
- One diagram line reverts as text within the commit-3 unit (Plan Release units).

## Validation plan
- `uv run python tools/check_docs_quality.py` reports no issue for the page (Plan Validation plan).
- The page states `60` after the edit and contains none of "removed", "previously", "no longer" (AC-6).

## Completion criteria
- The `FusionStage` diagram line names the default `60` while keeping the formula and the `use_rrf=False` clause, every other line is unchanged, and `check_docs_quality.py` reports nothing (REQ-008; AC-6).

## Out of Scope
- The refiner-naming edits `piprev003` phase 8 performs on this page before this row executes; the owner and range sentences on the other three pages (seq 11, 13, 14); the augment result-chain row (owned by `piprev003`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the `FusionStage` diagram line after the gated landing and add the default `60` in the commit-3 commit (Plan Phase 5) | Completed | 2026-12-16 | 2026-12-16 | REQ-008; AC-6; Gated: plans/done/20261215-075115_piprev003_refiner-concern-split.md phase 8 - edits this page's diagram and shifts the cited lines executed in commit 00708a81f; docs gates and Plan Phase 6 checks green |
| 2 | Run check_docs_quality.py (Plan Phases 5, 6) | Completed | 2026-12-16 | 2026-12-16 | AC-6 executed in commit 00708a81f; docs gates and Plan Phase 6 checks green |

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
- **Related target files**: `docs/21_rag/rag_03_01_query_pipeline-overview.md`
