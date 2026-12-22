# Plan: Qualify merge_text_items' size invariant with the short-tail exemption

## Goal
- Make `merge_text_items`' docstring state the size bound as a rule with its short-tail merge exemption, so the helper's contract matches its own `finalize_buffer` behavior and the docs page that already records the exemption.

## Priority
Low

## Scope
- **In-Scope**: one docstring sentence in `merge_text_items` — the first sentence qualified with the short-tail merge exemption; no behavior change, no path reference added.
- **Out-of-Scope**: the docs page wording (already correct, constraint: not edited); the code path's character-total accounting (issue chunkrev002, Out-of-Scope of this issue and owned by its plan); any change to `finalize_buffer`, `fits`, or the callback wiring.
- **Dependencies**: issue ragcrv010 chunking-docs-max-chunk (closed, landed) — the docs-side record of the exemption the docstring aligns with. No `Depends on` bullets needed for closed plans; the overlap on `scripts/rag/ingestion/chunk_utils.py` with the open plan 20261222-190235 is judged compatible (Assumptions).

## Background
- `scripts/rag/ingestion/chunk_utils.py` `merge_text_items` (`scripts/rag/ingestion/chunk_utils.py:96` (`merge_text_items`)) opens with "Accumulate items into chunks satisfying min_chunk <= len <= max_chunk." (`scripts/rag/ingestion/chunk_utils.py:103` (`min_chunk`), then states the short-tail merge (`scripts/rag/ingestion/chunk_utils.py:105` (`chunk`)). The merge branch in its `finalize_buffer` callback (`scripts/rag/ingestion/chunk_utils.py:141` (`finalize_buffer`)) rewrites the last chunk with `result[-1] = (result[-1] + sep + buf).strip()` (`scripts/rag/ingestion/chunk_utils.py:146` (`result`), which can exceed `max_chunk`: Step 2 re-ran the Issue's reproduction at `76e90cad56be07777dfbbeec642225cd19d9668d` (blocks 5/30/5, `min_chunk=10`, `max_chunk=18`, separator `"\n\n"`) and got chunks of 18 and 19 — the second chunk is the merged short tail and is over `max_chunk`. The docstring's hard bound is therefore false; the claims that depend on it are the first sentence only.
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:59` (`max_chunk`) already records the exemption — "that merged chunk can exceed `max_chunk` (the same rule as `merge_text_items` in `scripts/rag/ingestion/chunk_utils.py`)" — so the docs page is correct and only the helper's docstring is not. Confirmed in Step 2.
- No test asserts the docstring text; `tests/rag/ingestion/test_chunk_utils.py` pins the merge behavior (import at `tests/rag/ingestion/test_chunk_utils.py:13` (`merge_text_items`)), so a docstring-only change keeps them green by construction. Step 2 grep found no `inspect.getsource` pin on `chunk_utils.py`.

## Problem
- A caller reading the helper's contract can assume an upper bound the helper does not provide, because its own finalize callback can produce an over-`max_chunk` chunk.

## Reason for Change
- The doc/code disagreement is confined to the function docstring; correcting it aligns the contract text with both the implementation and the docs page.

## Implementation Intent
- Qualify the docstring's first sentence with the short-tail merge exemption, as the docs page does, and stop restating an absolute invariant. No path or cross-reference is added to the docstring, so the docstring-path checker has nothing new to resolve.

## Requirements
- `REQ-001`: `merge_text_items`' docstring states the `min_chunk <= len <= max_chunk` bound as the general rule with the short-tail merge exemption, matching the behavior of its `finalize_buffer` callback.
- `REQ-002`: no behavior change and no docs page change; the docstring keeps its existing summary form (single-line summary, then the exemption sentence).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_utils.py` | Modify: `merge_text_items` docstring first sentence qualified with the short-tail exemption | The Issue's defect: the docstring asserts an invariant its finalize callback breaks | REQ-001, REQ-002; AC-1 | `scripts/rag/ingestion/chunk_utils.py:103` (`min_chunk`), `:141` (`finalize_buffer`), `:146` (`result`) (checked in Step 2) | `tests/rag/ingestion/test_chunk_utils.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | The wording the docstring must align with (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:59` (`max_chunk`)); reference only, the constraint forbids editing it | REQ-001; AC-1 |
| `tests/rag/ingestion/test_chunk_utils.py` | Pins merge behavior that must stay green unmodified; must not be edited for a docstring-only change | REQ-002; AC-2 |
| `issues/done/20261119-112022_ragcrv010_chunking-docs-max-chunk.md` | The docs-side record of the exemption referenced by the Issue's Dependencies | Background; REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): the docstring no longer asserts an invariant its finalize callback breaks; the qualified wording states the rule plus the exemption.
- AC-2 (REQ-002): `tests/rag/ingestion/test_chunk_utils.py` stays green unmodified, `uv run python tools/check_docstrings.py` reports no finding on `scripts/rag/ingestion/chunk_utils.py`, and `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` is unchanged.

## Tests
- Targeted pytest on `tests/rag/ingestion/test_chunk_utils.py` (issue expects no new test; existing pins confirm no behavior shift). No full-suite run.

## Documentation Impact
- The docstring itself is the documentation being corrected. No docs page change: `docs/00_index.md`'s task mapping for the RAG pipeline spec already records the exemption, so `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` stays as is per the Issue's constraint.

## Assumptions
- Step 8b overlap judgment: `scripts/rag/ingestion/chunk_utils.py` is shared with the open plan 20261222-190235 (chunkrev002). Judged compatible: that plan adds an optional callback and calls it at the two drop sites; this Plan changes only the docstring's first sentence — different parts of the same function, no contradiction, no dependency order required. If both land, the docstring's exemption sentence and that plan's accounting sentence coexist.
- The exemption is stated in prose, not as a doc path, to avoid creating a docstring path reference that `tools/fix_docstring_paths.py` would later have to resolve; the docs page already carries the cross-reference in the other direction.
- No new test is added because a docstring change cannot be pinned behaviorally; the existing behavior pins plus the docstring checker are the validation.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the docstring should cross-reference the docs page by path | Owner preference on docstring cross-references; the Issue says "point to the documented exemption", which prose satisfies | Owner confirmation; the recommended option (prose exemption statement, no path) proceeds meanwhile | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_utils.py` | Modify | Low (docstring only; consumers are `chunk_splitter._chunk_code` and `test_chunk_utils.py` pins, checked in Step 3) | 1 | High (89% single author) | not applicable (rsynced) |

## Design
- Path classification (Step 3): Path A — one target file, docstring-only, no interface, schema, or behavior change.
- Consumer scan (Path A, trigger: shared helper contract): production caller `scripts/rag/ingestion/chunk_splitter.py:450` (`merge_text_items`); test callers in `tests/rag/ingestion/test_chunk_utils.py`; no `tools/`, `db/`, or `mcp_servers/` consumer reads the docstring. No consumer change required.
- Predictable fallout check: `scripts/rag/ingestion/chunk_utils.py` is 5,853 B against the 32,768 B size gate (headroom 26,915 B); one qualified sentence stays far below the gate — confirm at the gate run. Pins that must stay green: the `test_chunk_utils.py` behavior pins; no `inspect.getsource` pins on this module (Step 2 grep). The docs quality gate is not affected because no docs file changes. `uv run python tools/check_docstrings.py` applies after touching `scripts/` (`rules/tool-gates.md`).
- Validation quality baseline (Step 5): batch baseline recorded 2026-12-22 at `76e90cad56be07777dfbbeec642225cd19d9668d` (one run for the batch, idempotent-command rule): filtered suite 0 failed, 20326 passed, 1 skipped; overall `scripts/` coverage 97%. The 90% diff-coverage threshold is not applicable here: no executable line changes, so the diff contains no coverable lines.

## Implementation steps
1. **Phase 1: Docstring qualification**
   - [ ] Qualify `merge_text_items`' first docstring sentence with the short-tail merge exemption (REQ-001, REQ-002; AC-1) (`scripts/rag/ingestion/chunk_utils.py`, row 1).
2. **Phase 2: Verification**
   - [ ] Run targeted pytest on `tests/rag/ingestion/test_chunk_utils.py`, `uv run python tools/check_docstrings.py`, and `uv run python tools/run_validation_gates.py`; confirm the docs page is unmodified (REQ-002; AC-2).
   - [ ] Hand off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); required because a `scripts/` file changes.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/chunk_utils.py` | Manual review of the docstring against `finalize_buffer` | `uv run python tools/check_docstrings.py` | AC-1, AC-2 |
| `tests/rag/ingestion/test_chunk_utils.py` | Targeted pytest (existing pins) | `uv run pytest tests/rag/ingestion/test_chunk_utils.py` | AC-2 |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Confirm unmodified (constraint) | `git diff --name-only` | AC-2 |

## Risks
- **Risk**: wording drift — a future edit to the docstring could restore the absolute bound and re-create the contradiction with the docs page → **Mitigation**: AC-1's criterion is the rule-plus-exemption form; the docs page is the reference wording, so a reviewer can compare the two directly.
- **Risk**: shared file with the open plan 20261222-190235 → **Mitigation**: judged compatible at Step 8b (docstring sentence versus callback call sites); no dependency order required.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Docstring qualification (`scripts/rag/ingestion/chunk_utils.py`) | Completed | — | 20261222-212009 |  |
| 2 | Phase 2: Verification | Completed | — | — | verification step completed via procedure 20261222-200625_01 execution; batch close could not map this row to a target path |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-200625_01_scripts_rag_ingestion_chunk_utils.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261221-052004_chunkrev005_merge-docstring-invariant.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-192111
- **Evidence revision**: 76e90cad56be07777dfbbeec642225cd19d9668d
- **Related target files**: `scripts/rag/ingestion/chunk_utils.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent and Required Changes; the invariant and the finalize branch confirmed in Step 2 (`scripts/rag/ingestion/chunk_utils.py:103` (`min_chunk`), `:146` (`result`)) | `scripts/rag/ingestion/chunk_utils.py` | 1 | AC-1 | `tests/rag/ingestion/test_chunk_utils.py` | Confirmed by repository evidence |
| REQ-002 | Constraints; the docs page already records the exemption (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:59` (`max_chunk`)) | `scripts/rag/ingestion/chunk_utils.py` | 1 | AC-1 | `tests/rag/ingestion/test_chunk_utils.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-200625 -->
