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
  module-level constants in this module, so in-memory ranking matches the required persistent FTS index; no
  top-k value and minimum-score `0` (owner decision of 2026-12-01, UNK-02). `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:422`
  records only "Initial Repository Context selection is in-memory BM25" and does not name the values, so the
  constants' authority is the owner decision, not that line.
- "Matches the required persistent index" means FTS5's own idf form, `log((N - df + 0.5) / (df + 0.5))` with
  a zero floor, not the Lucene `log(1.0 + ...)` variant: the two weight terms differently, so a multi-term
  query can rank differently. On 300 random corpora the orders diverged in 128 cases with the Lucene form;
  a single-term query always agrees because idf is then a constant multiplier for every section.
- At the zero floor the two paths differ by rule, not by formula: FTS5 reports a match whose only term has a
  clamped idf, while the minimum-score `0` rule drops a zero-scoring section at the `no-match` stage. Only the
  rank order is required to agree, so the test fixture keeps every query term below half the sections.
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
2. Rank the snapshot entries with BM25 over term frequency and document length, using FTS5's idf form with
   its zero floor (see Assumptions), so the ranking does not drift from the persistent index on a multi-term
   query.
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
     assertions stay open for row 22 when its procedure is generated. Resolved 2026-12-02: under the current
      `code-implementation` workflow this document's own `Companion test files` section is the test
      procedure, so the module was written in this cycle.

### Verification findings (2026-12-02)

- Finding 1, idf form: `rank_sections` used `log(1.0 + (N - df + 0.5) / (df + 0.5))`, the Lucene variant,
  while SQLite FTS5 computes `log((N - df + 0.5) / (df + 0.5))` and clamps a value below the zero floor.
  Measured on 300 random corpora the rank order diverged in 128 cases; single-term queries agree because idf
  is then a constant multiplier for every section. Owner ruling 2026-12-02: align the module with FTS5's form
  so the Assumptions premise and the Completion criteria hold for a multi-term query. Applied to
  `rank_sections`; the companion test asserts the FTS5 order on the fixture and keeps the fixture
  discriminative between the two forms.
- Finding 2, citation: `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:422` records only
  "Initial Repository Context selection is in-memory BM25", not the `k1`/`b` values; their authority is
  UNK-02 (owner decision of 2026-12-01). Corrected in Assumptions and in the module's constant comment.
- Finding 3, zero floor: FTS5 still reports a match whose only term has a clamped idf, while the
  minimum-score `0` rule drops a zero-scoring section at the `no-match` stage. A rule difference, not an
  arithmetic one; recorded in Assumptions and asserted as a companion-test case.
- Finding 4, caller-path fixtures (2026-12-02): Finding 1 makes Finding 3 reachable for a snapshot with one
  section, because every query term is then carried by every section and the section is dropped at
  `no-match`. Three cases in `tests/agent/test_conversation_state_manager.py::TestRepositoryReferenceInjection`
  built a one-section fixture and expected `candidate_count == 1` and an injected block, so they failed after
  the alignment; the rule itself is unchanged and these cases do not assert ranking. The fixture now writes
  three sections with the query terms carried by one of them, which is the condition Assumptions require, so
  the cases test the caller path instead of the degenerate single-section case. Measured: `candidate_count`
  1, `selected_count` 1, `exclusion_reasons` empty.
- Finding 5, out of scope (2026-12-02, owner direction): `tests/agent/test_config_effective_snapshot.py` failed
  before this cycle for a reason this procedure does not touch — `_SECTION_CLASS` had no entry for the
  `repository_context` section that amem002 rows 8-14 registered, so `_classify` raised `KeyError`
  against 38 registry entries. Re-measured against the current source: equal 23 (the previous 18 plus the
  five `repository_context` fields, all explicit and equal to their code defaults), differing 12, absent 3.
  The mapping entry and the recorded counts were updated to the measured inventory; no source file was changed.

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
- `tests/agent/repository_context/test_selector.py` (declared new at plan freeze; the marker is dropped now
  that the file exists, written in the 2026-12-02 cycle)
  - Procedure: add BM25 ranking, authority-preference, no-merge, and budget-limit cases over a fixture
    snapshot built from row 7 entries.
  - Validation: `uv run pytest tests/agent/repository_context/test_selector.py -v` (Validation plan row 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the constants, ranking, tie-break, and budget-filling functions | Completed | 20261201-154009 | 20261201-154009 | ranking and budget stages as separate functions; rank order matches FTS5 bm25 on the smoke corpus; tie-break, budget drop, no-merge verified |
| 2 | Add or update tests per Validation plan (companion row 22) | Completed | 20261201-154009 | 20261202-074053 | test module written (17 cases, contract); ranking, authority tie-break, budget drop, no merge, counters on a copy, and the module boundary asserted; the fixture keeps the two idf forms distinguishable. Three caller-path cases in `tests/agent/test_conversation_state_manager.py` were moved to a three-section fixture (Finding 4); `tests/agent/test_config_effective_snapshot.py` inventory mapping and counts updated (Finding 5) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-180642 | 20261202-074059 | fast gates pass except the stale-manifest gate; full sequence at batch end Batch end 2026-12-01: full suite 17233 passed / 4 skipped / 0 failed; diff-cover 93% over 147 changed lines (fail-under 90); fast gates pass on the changed files; pre-commit clean; reference-table manifests and generated docs regenerated. 2026-12-02 cycle: ruff format/check, mypy, import contracts, bandit, and the targeted test run pass on the changed files; the module's idf form aligned to FTS5. |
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
