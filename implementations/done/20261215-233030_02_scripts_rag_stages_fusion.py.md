## Goal
- Delete `_DEFAULT_RRF_K` and declare `def __init__(self, *, rrf_k: int, use_rrf: bool = True) -> None` on `FusionStage` in the commit-2 commit, making `rrf_k` a required keyword-only parameter with no fallback a reader could mistake for the configured value (REQ-003).

## Scope
**Release unit**: single-owner declarations

## Assumptions
- Verified at HEAD 146f02001: `_DEFAULT_RRF_K = 60` at `:13`; `def __init__(self, rrf_k: int = _DEFAULT_RRF_K, use_rrf: bool = True) -> None:` at `:19`; `self._rrf_k = rrf_k` at `:21`; `self._use_rrf` at `:22`; `self._reason` at `:23`; the call `ctx.merged = RagScorer.rrf_merge(ctx.search_results, rrf_k=self._rrf_k)` at `:39`; the only production construction `scripts/rag/stage_lifecycle.py:124` is `FusionStage(use_rrf=self._cfg.use_rrf, rrf_k=self._cfg.rrf_k)` - already keyword-only-compatible. Matches the Plan's recorded evidence.
- Keyword-only blocks a later positional call from silently re-creating a default; all fourteen existing `FusionStage(` test sites already use keywords (REQ-003; Plan Design decision 3).
- No gate on this row: none of the five gated Frozen Plans edits `scripts/rag/stages/fusion.py`; the file's `RagScorer` and `_dedup_hits` imports at `:8` survive the Frozen `piprev005` deletions by that Plan's `REQ-008`.
- Adversarial verification 2026-12-16 at HEAD f00ed6e33: all five gated Plans have landed; this file is byte-identical to the recorded evidence - `_DEFAULT_RRF_K = 60` `:13`, `__init__` `:19`, `self._rrf_k` `:21`, `self._use_rrf` `:22`, `self._reason` `:23`, the `:39` call, file 1490 B, and `radon cc -n B` lists no function in it. `scripts/rag/stage_lifecycle.py:124` unchanged; `rg -n "FusionStage\(" scripts tests` confirms 1 production site and 14 test sites (4 already passing `rrf_k`).

## Design decisions
- Required keyword-only parameter, no documented test-only convenience kept (Plan Design decision 3, the Issue's Option B): the Issue's Problem statement is that a reader cannot tell the configured value from a fallback, and a documented fallback reproduces that ambiguity.
- `use_rrf` keeps its `True` default: it is behavior configuration covered by `issues/done/20261108-131010_ragrev006_rrf-merge-drops-signals.md` and the validator warning at `scripts/shared/config_validator.py:100-105`, not a constant.

## Alternatives considered
- Keeping the default and documenting it as a test-only convenience - rejected (recreates the ambiguity the Issue reports).
- Both parameters positional-without-default - the UNK-01 fallback shape, rejected as first choice because `rrf_merge(results_list, 60)` would let a later caller pass the constant positionally and every existing site already uses keywords.
- Deleting `use_rrf` from the signature - rejected (out of this Plan's Scope).

## Implementation
### Target file
`scripts/rag/stages/fusion.py`

### Procedure
1. Plan Phase 1: record `rg -n "FusionStage\(" scripts` (one production site) and `rg -n "FusionStage\(" tests` (14 sites, 4 already passing `rrf_k`) in the commit-2 message (REQ-001).
2. Plan Phase 3 (commit 2): delete the `_DEFAULT_RRF_K` line together with one of the blank-line pairs that separates it from the class (currently `:13-14`), and rewrite the `__init__` head as `def __init__(self, *, rrf_k: int, use_rrf: bool = True) -> None:` keeping the docstring (`:20`), `self._rrf_k` (`:21`), `self._use_rrf` (`:22`), and `self._reason` (`:23`) lines byte-identical (REQ-003; AC-3).
3. Same commit: seq 08 updates the nine default-omitting sites in `tests/rag/test_rag_stages.py` and adds the `TypeError` guard, and seq 09 updates `tests/rag/test_fusion_mode_diagnostics.py`; seq 03 changes `repository.py` in the same commit, because a signature change with unfixed call sites breaks test collection (Plan Release units).

### Method
- After the commit run `rg -n "_DEFAULT_RRF_K" scripts tests docs` (no match, AC-1) and `rg -n "FusionStage\(" tests` (15 matches: 14 carrying `rrf_k` plus the single `FusionStage()` inside the seq 08 `pytest.raises(TypeError)` guard, AC-3); run `uv run ruff check .` and `uv run mypy scripts` (no F401 for the deleted constant, no new error).

### Details
- Keep the module docstring (`:1-3`), `import logging` (`:5`), the three `rag.*` imports (`:7-9`), the class docstring, `get_status` (`:25-29`), and the `use_rrf=False` branch of `run` (`:33-38`) untouched (REQ-009).
- The file shrinks by one line from its measured 1490 B, staying well under the size gate (AC-7).

## Compatibility considerations
- `scripts/rag/stage_lifecycle.py:124` stays unchanged and remains the only `FusionStage(` match under `scripts/` (AC-3); `scripts/rag/stages/fusion.py:39`'s call form stays unchanged because the keyword name `rrf_k` is kept (REQ-004).
- The failure mode for a caller that omits the constant moves from a mid-request `ZeroDivisionError` to an immediate `TypeError` at construction; `tests/rag/test_rag_pipeline_stage.py:249,259` already pass `rrf_k=60` and stay untouched (Plan Design decision 3, REQ-007).
- `scripts/rag/stage_lifecycle.py:91-98`'s except tuple needs no change: with commit 1 landed, an invalid value fails before any stage runs (Plan Predictable fallout check).
- The module is unchanged by `plans/20261215-140156_piprev013_merge-small-rag-modules.md`, which does not target this file.

## Security considerations
- N/A for behavior: the fusion algorithm and the `use_rrf=False` dedup-only mode stay byte-identical; the change removes only a fallback declaration (REQ-003, REQ-009).

## Rollback considerations
- The signature is one line and the constant is six characters to restore, but restoring them would contradict the seq 08 guard test the Plan requires, so rollback means reverting this commit together with seq 03's signature and the seq 08/09/10 test-site updates (Plan Design decision 3, Reversibility).

## Validation plan
- `rg -n "_DEFAULT_RRF_K" scripts tests docs` returns no match after the commit (AC-1).
- `rg -n "FusionStage\(" tests` returns 15 matches with exactly one bare `FusionStage()` inside the guard (AC-3).
- `uv run pytest tests/rag/test_rag_stages.py tests/rag/test_fusion_mode_diagnostics.py -q` passes with explicit `rrf_k` values and the new guard (Plan Validation plan).
- `uv run pytest tests/rag/test_rag_pipeline_stage.py tests/rag/test_stage_lifecycle.py -q` passes unchanged, proving the untouched production construction (Plan Validation plan).
- `uv run python tools/check_module_size.py` shows the file smaller than 1490 B (AC-7).

## Completion criteria
- `_DEFAULT_RRF_K` is gone, `FusionStage.__init__` declares `(*, rrf_k: int, use_rrf: bool = True)`, the `:39` call form and every other line in the file are unchanged, the guard test passes, and `rg` counts match AC-1 and AC-3 (REQ-003; AC-1, AC-3, AC-7).

## Out of Scope
- The `RagScorer.rrf_merge` signature (seq 03); the nine test sites and the guard test (seq 08) and the diagnostics site (seq 09); the `use_rrf=False` mode and its warning (Plan Scope Out-of-Scope); `scripts/rag/stage_lifecycle.py` (read-only reference); any value change to `rrf_k` (Plan Scope Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the construction-site counts for the commit-2 message (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | REQ-001; 1 production / 14 test sites re-measured at HEAD 146f02001 executed in commit 0e57129b3; gates green at Plan Phase 6 |
| 2 | Delete `_DEFAULT_RRF_K` and declare the keyword-only required `rrf_k` in the commit-2 commit (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | REQ-003; AC-3; lands in the same commit as seq 03 executed in commit 0e57129b3; gates green at Plan Phase 6 |
| 3 | Run ruff, mypy, the fusion suites, and the untouched-construction regression set (Plan Phases 3, 6) | Completed | 2026-12-16 | 2026-12-16 | AC-1, AC-3, AC-7 executed in commit 0e57129b3; gates green at Plan Phase 6 |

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
- **Requirement ID**: REQ-001, REQ-003, REQ-009
- **Source issue**: issues/20261214-204007_piprev007_single-source-rrf-k.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-094805_piprev007_single-source-rrf-k.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-233030
- **Related target files**: `scripts/rag/stages/fusion.py`
