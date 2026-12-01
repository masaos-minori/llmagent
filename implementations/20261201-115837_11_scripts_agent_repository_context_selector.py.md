## Goal
Implement in-memory BM25 selection over the snapshot entries with the owner-approved parameters and the
no-merge rule (REQ-003; Decision D4).

## Scope
- New module inside the package: section splitting consumption, ranking, authority preference, budget
  filling. No merge in the first implementation (UNK-03).
- No file access, no persistence, no framing here.
**Release unit**: N/A: not part of a release unit

## Assumptions
- The approved parameters are the SQLite FTS5 hard-coded constants `k1 = 1.2` and `b = 0.75`, recorded as
  module-level constants in this module, so in-memory ranking matches the required persistent FTS index
  (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:422`); no top-k value and minimum-score
  `0` (owner decision of 2026-12-01, UNK-02).
- Markdown is split by heading and plain text by paragraph upstream in the loader path, so the selector
  ranks entries that already carry path, heading, and authority (row 7).
- No BM25 parameters become configuration keys (`docs/23_agent/agent_08_02_configuration-llm-rag.md:45`).

## Design decisions
- Selection fills the per-turn token budget in rank order; there is no top-k cutoff (UNK-02).
- Authority preference orders equal-scoring candidates only; it never changes the message role
  (Decision D4), so `canonical` ranks above `observed` on a tie.
- Token estimation uses the module's existing ratio convention, the same one `scripts/agent/services/context_view.py`
  applies to history, so the budget is measured the way `/context` reports it.

## Alternatives considered
- Reusing persistent FTS5. Rejected by Decision D4 and the plan's persistence boundary: Repository Context
  is never persisted, so the ranking is computed in memory with the same constants.

## Implementation
### Target file
`scripts/agent/repository_context/selector.py` — created by this cycle (declared new at plan freeze, so the
`(new)` marker is dropped now that the file exists; `tools/detect_stale_references.py` reads the marker as
the procedure's premise and reports `new_target_exists` once the file is present)

### Procedure
1. Define `k1 = 1.2` and `b = 0.75` as module-level constants.
2. Rank the snapshot entries with BM25 over term frequency and document length.
3. Apply the authority preference as a tie-breaker after scoring, not as a score multiplier.
4. Fill the per-turn token budget in rank order, dropping entries that do not fit; record exclusion
   reasons for the diagnostics path (rows 15 and 16).
5. Do not merge adjacent sections; each selected entry passes through framing individually (UNK-03).
   - Corrections (Step 3a, 2026-12-01, owner decisions):
     - `select()` returns `SelectionResult`, the fourth frozen dataclass added to row 7's module; it
       carries the rank-ordered `selected` tuple and the counter-updated snapshot copy.
     - Exclusion reasons are recorded as `stage:count` strings, one per stage that dropped entries,
       matching "counts and stage names, never content excerpts".
     - Minimum score `0` means candidates must score above zero; zero-scoring sections are counted at the
       `no-match` stage. Terms are casefolded whitespace terms; ties after authority are ordered by
       snapshot position so the result is deterministic.
   - Blocker (Step 2, 2026-12-01, owner decision): the companion test row 22 has no generated procedure
     document, so no test file is written in this cycle; ranking, tie-break, budget, and no-merge
     assertions stay open for row 22 when its procedure is generated.

### Method
- Keep ranking and budget filling as separate functions so the exclusion reasons recorded for `/debug
  verbose` name the stage that dropped the entry.

### Details
- The module stays under the 24576 B gate.
- Exclusion reasons are counts and stage names, never content excerpts.

## Compatibility considerations
- Additive; the selector is reached only through the package public API (row 8).
- The companion test row is row 22 (`tests/agent/repository_context/test_selector.py`), the only row that
  names it in Related Tests.

## Security considerations
- Authority preference never promotes repository text to a System or Developer instruction (Decision D4);
  the role is decided by the framing module, not here.

## Rollback considerations
Remove the module; nothing persisted is touched.

## Validation plan
- `uv run pytest tests/agent/repository_context/test_selector.py -v` — ranking with `k1 = 1.2`, `b = 0.75`,
  authority preference, budget filling in rank order, and no merge (Validation plan row 4).
- Full sequence per `rules/toolchain.md`.

## Completion criteria
- Ranking reproduces the approved FTS5 constants' order for the test corpus, authority preference changes
  ties only, budget filling is rank-ordered, and the no-merge rule holds.

## Out of Scope
- Framing and escaping (row 12), the caller wiring (row 26), diagnostics rendering (rows 14 to 16).
- Any `docs/*.md` change (amem009).

### Companion test files
- `tests/agent/repository_context/test_selector.py` (new)
  - Procedure: add BM25 ranking, authority-preference, no-merge, and budget-limit cases over a fixture
    snapshot built from row 7 entries.
  - Validation: `uv run pytest tests/agent/repository_context/test_selector.py -v` (Validation plan row 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the constants, ranking, tie-break, and budget-filling functions | Completed | 20261201-154009 | 20261201-154009 | ranking and budget stages as separate functions; rank order matches FTS5 bm25 on the smoke corpus; tie-break, budget drop, no-merge verified |
| 2 | Add or update tests per Validation plan (companion row 22) | Blocked | 20261201-154009 | — | companion row 22 procedure document not generated; validation-plan cases open |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-180642 | 20261201-180642 | fast gates pass except the stale-manifest gate; full sequence at batch end Batch end 2026-12-01: full suite 17233 passed / 4 skipped / 0 failed; diff-cover 93% over 147 changed lines (fail-under 90); fast gates pass on the changed files; pre-commit clean; reference-table manifests and generated docs regenerated. |
| 4 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | N/A | — | — | N/A: no docs/ row in this Plan (amem009 owns it) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | Companion test row 22 has no generated procedure document, so the validation-plan cases (ranking, authority tie-break, budget filling, no merge) cannot be executed in this cycle | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003`
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `scripts/agent/repository_context/selector.py`, `tests/agent/repository_context/test_selector.py`
