## Goal

Rewrite `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` section 4.9 to describe `ETagManager` through the live guard API and record the write-path retirement (REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Corrected 20261218 (adversarial verification): the page is **not** unchanged since the evidence revision `632771286` — the ingestrev001 Plan's seq 09 landed first (`c16f60dca`) and added the `ChunkReadCache` paragraph at the end of `4.9.2` (now `:81-86`, heading `4.9.2` at `:62`, `## 4.10` at `:88`). The rows this document edits sit above that addition, so the cited anchors are unaffected, and the plan's contingency "if this Plan lands first, seq 09 re-anchors by heading" is moot: seq 09 already landed.
- Live anchors re-verified 20261218: section `4.9` (`:29-34`) names `update()` in the intro sentence and carries the two-mode bullet list (**Freshness Mode** `:32`, **Resolution Mode** `:33`); `4.9.1` (`:36-59`) carries the **Both `etag` and `last_modified` absent:** bullet naming `update()` at `:53-54` (the plan cited `:55-56`; corrected), and the **Missing/empty stored `fetched_at`:** bullet at `:49-52`.
- Defect found in the kept bullet: `:50-52` says `_is_stale_update()` "returns `False`" for a missing stored row, but the helper returns `None` and the callers read "no stored value" as not stale. REQ-006 keeps the edge-case list "true to the live API", so the wording is corrected in place rather than left wrong.
- Cross-plan check: this row edits `4.9` intro and `4.9.1` bullets; the landed ingestrev001 sentence sits at the end of `4.9.2` — different subsections, no conflict.

## Design decisions
- The page describes the API the ingestion path calls: `is_stale_incoming` (bool staleness) and `resolve_incoming` (winning values returned, persisted by the caller's transaction) (REQ-006).
- Edge-case list stays true to the live API: equal timestamps are not stale; both-absent means no staleness check and the stored values are kept (`is_stale_incoming` returns `False`; `resolve_incoming` keeps stored `etag`/`last_modified`); the equal-timestamp bullet's "so the update proceeds" phrasing is restated as the incoming values winning in the commit path.
- One sentence records the decision: the write entry point was retired (not an intentional public API) because the commit boundary persists freshness (retirement record per the plan's Documentation Impact).

## Alternatives considered
- Keeping a historical note describing `update()`'s behavior: rejected — the retirement sentence plus the caller set in `etag_manager.py`'s class docstring is the record; a behavior paragraph for a deleted method is the stale-doc failure mode the Plan removes.

## Implementation
### Target file
`docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`

### Procedure
- Intro paragraph (`:31`): describe `ETagManager` as the freshness decision the ingestion path calls through `is_stale_incoming` and `resolve_incoming`; remove the "two modes" framing and the **Freshness Mode** bullet (`:32`); keep a **Resolution Mode**-equivalent sentence naming `resolve_incoming` and the caller-owned persistence.
- `4.9.1` both-absent bullet (`:53-54`): restate without naming `update()`: no staleness check occurs; `is_stale_incoming` returns `False` and `resolve_incoming` keeps the stored `etag`/`last_modified`.
- Add the retirement sentence at the end of `4.9.1` (write entry point retired; freshness persists through `TransactionManager.commit`).
- Keep the timestamp-format, invalid-timestamp (both exception classes), equal-timestamp, and missing/empty-stored bullets; correct the missing/empty-stored bullet's "returns `False`" wording to the live contract (`_is_stale_update()` finds no stored value, so the incoming value wins) per Assumptions; restate the equal-timestamp bullet's "so the update proceeds" as the incoming values winning in the commit path; do not edit `4.9.2`, `4.10`, or `docs/21_rag/rag_05_04-error-handling-reference.md` (its `_is_stale_update()` rows stay true — the helper survives).

### Method
- Intent-level wording, no line numbers or counts added (docs content policy).

### Details
- `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` is read-back only: confirm no sentence names `update()` (it does not today).

## Compatibility considerations
- AC-5 readback: the section contains no `update()` and no Freshness Mode after the edit; `uv run python tools/run_validation_gates.py` passes for the changed doc.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | docs gates + stale-reference scan | `uv run python tools/run_validation_gates.py`; `uv run python tools/detect_stale_references.py docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Pass (AC-5) |

## Completion criteria
- Section 4.9 names only `is_stale_incoming`/`resolve_incoming`, records the retirement, and the edge-case list matches the live API (AC-5).

## Out of Scope
- `4.9.2` stale-skip prose (owned by ingestrev003 later; the ingestrev001 seq 09 sentence is additive at its end); `rag_05_04` error rows; `rag_02_05` read-back only.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-142845 | 20261218-142845 | Files: docs/21_rag/rag_02_06 (4.9 intro rewritten, two-mode bullets removed, both-absent + equal-timestamp + missing-stored bullets restated to the live API, retirement sentence added at end of 4.9.1); repo-wide rg finds no ETagManager.update / Freshness Mode mentions; rag_05_04 untouched |
| 2 | N/A: doc-only row | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-142845 | 20261218-143538 | detect_stale_references Pass; closes with the end-of-batch run_validation_gates End-of-batch validation green: full suite 20050 passed / 1 skipped; junit known failures 0; diff-cover: no measurable added production lines (deletions + docstrings only); CI mypy 719 files; lint-imports 10 kept; check_module_size ALL OK; run_validation_gates all Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This document is the documentation update |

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
- **Requirement ID**: `REQ-006` (docs rewrite through the live API, retirement record)
- **Source issue**: issues/20261214-215046_ingestrev002_etagmanager-update-unreachable.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175608_ingestrev002_etagmanager-update-unreachable.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-103626
- **Related target files**: `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`
