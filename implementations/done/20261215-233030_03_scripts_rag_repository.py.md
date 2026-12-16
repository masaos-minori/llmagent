## Goal
- Make `rrf_k` a required keyword-only parameter of `RagScorer.rrf_merge` - `def rrf_merge(results_list: list[list[RawHit]] | list[list[RagHit]], *, rrf_k: int) -> list[RagHit]` - in the commit-2 commit, keeping the body, the signal merge, and the `MergedHit` output shape untouched (REQ-004).

## Scope
**Release unit**: single-owner declarations

## Assumptions
- Verified at HEAD 146f02001: the signature `def rrf_merge(results_list: list[list[RawHit]] | list[list[RagHit]], rrf_k: int = 60)` spans `:223-225`, the docstring at `:226`, `for rank, item in enumerate(results, start=1):` at `:232`, the division `1.0 / (rrf_k + ...)` at `:234`, `_min_signal` at `:235-236`, and the `MergedHit` construction at `:238-248`; `scripts/rag/stages/fusion.py:39` is the only production call and already passes the keyword; `rg -n "RagScorer" scripts` matches only `scripts/rag/repository.py` (the definition) and `scripts/rag/stages/fusion.py:8,39`. Matches the Plan's recorded evidence.
- `Gated`: `plans/done/20261215-085053_piprev005_unconsumed-repository-api.md` phases 2, 3, 4, 5, 7 edit this file - phase 2 repoints `RagHit` and drops the two `# noqa: F401` markers, phases 3 to 5 delete `vector_search`, `fts_search`, and `fetch_full_document`, and phase 7 is the gate run. That Plan is Frozen and archived but its phases are unexecuted, so the `rrf_merge` signature must be re-located by content, not by the `:223-225` numbers recorded in the Plan (Plan `Depends on` bullet 1).
- UNK-01: `RagScorer` is in no manifest under `registry/manifests/` and no consumer exists under `scripts/`, `tests/`, `docs/`, `tools/`, `config/`, `deploy/`, or `.github/`; if an out-of-repo caller turns out to exist, the recorded fallback is a required positional parameter `def rrf_merge(results_list, rrf_k: int)`, which satisfies every acceptance criterion except the keyword-only intent.
- Adversarial verification 2026-12-16 at HEAD f00ed6e33: the gated `piprev005` Plan landed (phases 2, 3, 4, 5, 7 - commits `caf023054`, `e05c843c7`, `bcff7a560`, `92843cfae`), so the re-location gate is satisfied; re-located by content and confirmed: `def rrf_merge` still spans `:223-225` (the gated deletions sit below `RagScorer`), the division at `:234`, `RagScorer` matched in `scripts/` only by `repository.py` and `stages/fusion.py`. `radon cc -n B scripts/rag/repository.py` lists only `_build_fts_query` and `RagRepository.fts_search` - unchanged.

## Design decisions
- Keyword-only required parameter with no test-only convenience (Plan Design decision 3, the Issue's Option B), keeping the keyword name `rrf_k` so `scripts/rag/stages/fusion.py:39` needs no edit (REQ-004).
- The body stays byte-identical: the `_min_signal` merge and the `MergedHit` shape are settled decisions from `issues/done/20261108-131010_ragrev006_rrf-merge-drops-signals.md` (Plan Scope Out-of-Scope).

## Alternatives considered
- Keeping the `= 60` default and documenting it as test-only - rejected: the Issue's Problem statement is precisely that a reader cannot tell the configured value from a fallback.
- Required positional parameter as the first choice - the UNK-01 fallback, rejected because `rrf_merge(results_list, 60)` would let a later caller pass the constant positionally.

## Implementation
### Target file
`scripts/rag/repository.py`

### Procedure
1. Plan Phase 1: record `rg -n "rrf_k" scripts/rag` (13 matches in 6 files) and the HEAD reproduction `RagScorer.rrf_merge([hits], rrf_k=-1)` raising `ZeroDivisionError` from `:234` in the commit-2 message (REQ-001).
2. Plan Phase 3 (commit 2): after the Frozen `piprev005` phases 2 to 5 and 7 land, re-read the file and locate the `def rrf_merge` head by content; rewrite it as `def rrf_merge(results_list: list[list[RawHit]] | list[list[RagHit]], *, rrf_k: int) -> list[RagHit]` - the parameter list moves to the `*, rrf_k: int` form, the return annotation stays (Plan Design decision 3).
3. Change nothing else in the method: the docstring, the `enumerate(results, start=1)` loop, the `1.0 / (rrf_k + rank)` division, the `_min_signal` merge, and the `MergedHit` construction stay byte-identical (REQ-004).
4. Same commit: seq 10 passes `rrf_k=` at the ten default-omitting test call sites so collection never breaks (Plan Release units).

### Method
- Content-anchored signature rewrite after the gated deletions land; after the commit run `rg -n "RagScorer\.rrf_merge\(" tests/rag/test_rag_repository.py` (12 matches, all carrying `rrf_k`) and `rg -c "rrf_k" tests/rag/test_rag_repository.py` (rises from 3 to 13: twelve calls plus the hand-computed comment) - the measured-count form AC-4 requires instead of the Issue's `rg -v "rrf_k"` (Plan AC-4, Assumptions item on AC scoping).

### Details
- Keep every other member of the class and every surviving module-level function of the file untouched; `RawHit`, `RagHit`, and `MergedHit` stay used by the surrounding methods (Plan Predictable fallout check).
- Do not re-format the signature beyond the keyword-only marker: `uv run ruff check .` and `uv run mypy scripts` must report no new finding (AC-7).

## Compatibility considerations
- `scripts/rag/stages/fusion.py:39`'s call form is unchanged because the keyword name is preserved (AC-4); the new `TypeError` for a positional call enters no manifest, because no manifest declares `RagScorer` and no generated documentation page carries its signature (`rg -n "def rrf_merge" docs` matches only the memory-side `docs/23_agent/agent_11_04_memory-module-reference-generated.md:68`) (Plan Documentation Impact).
- `uv run radon cc -n B scripts/rag/repository.py` shows no rank change: the body is untouched (Plan Validation quality baseline).
- Forward overlaps recorded, none gating: `plans/20261215-110742_piprev009_sqlite-default-conflict.md` and `plans/20261215-140156_piprev013_merge-small-rag-modules.md` land later in the execution order; the Frozen `piprev005` Plan's `REQ-008` already protects `RagScorer.rrf_merge` from its deletions.

## Security considerations
- N/A for behavior: the merge algorithm, the signal merge, and the output shape are byte-identical; the change removes only a parameter default (REQ-004, REQ-009).

## Rollback considerations
- The signature is one line; rollback reverts this commit together with seq 02's constant deletion and the seq 08/09/10 test-site updates, because the twenty call-site changes and the two signatures are one semantic change (Plan Release units).

## Validation plan
- `uv run pytest tests/rag/test_rag_repository.py -q` passes with 69 collected and every numeric assertion's expected value intact (Plan Validation plan).
- `rg -n "RagScorer\.rrf_merge\(" tests/rag/test_rag_repository.py` returns 12 matches and `rg -c "rrf_k"` there returns 13 after seq 10 lands (AC-4).
- `rg -n "rrf_k.*60|60.*rrf_k" scripts/rag` returns exactly one match, `scripts/rag/config_resolution.py` `"rrf_k": 60`, after this commit and seq 02 land (AC-1).
- `uv run radon cc -n B scripts/rag/repository.py` shows no new B-rank function (Plan Validation quality baseline).

## Completion criteria
- `rrf_merge` declares `(*, rrf_k: int)` with the keyword name kept, the body from the docstring through the `MergedHit` return is byte-identical, all twelve test calls carry `rrf_k`, the suite passes unchanged, and the AC-1 pattern reports the single resolver default (REQ-004; AC-1, AC-4, AC-7).

## Out of Scope
- The ten test call-site updates (seq 10); `FusionStage` (seq 02); `_min_signal`, `MergedHit`, and the `use_rrf=False` mode (Plan Scope Out-of-Scope); the three module-level retrieval functions the Frozen `piprev005` Plan deletes; any change to `scripts/rag/pipeline.py`'s `rrf_config` debug payload (`:240-243`) or init log (`:140-142`) (REQ-009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the declaration counts and the `rrf_k=-1` reproduction for the commit-2 message (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | REQ-001; 13 matches re-measured at HEAD 146f02001 executed in commit 0e57129b3; gates green at Plan Phase 6 |
| 2 | Re-locate `rrf_merge` after the gated landings and rewrite the signature keyword-only required in the commit-2 commit (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | REQ-004; AC-4; Gated: plans/done/20261215-085053_piprev005_unconsumed-repository-api.md phases 2, 3, 4, 5, 7 - edits this file and shifts every cited line executed in commit 0e57129b3; gates green at Plan Phase 6 |
| 3 | Run ruff, mypy, the four fusion-and-scorer suites, and radon (Plan Phases 3, 6) | Completed | 2026-12-16 | 2026-12-16 | AC-1, AC-4, AC-7 executed in commit 0e57129b3; gates green at Plan Phase 6 |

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
- **Requirement ID**: REQ-001, REQ-004, REQ-009
- **Source issue**: issues/20261214-204007_piprev007_single-source-rrf-k.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-094805_piprev007_single-source-rrf-k.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-233030
- **Related target files**: `scripts/rag/repository.py`
