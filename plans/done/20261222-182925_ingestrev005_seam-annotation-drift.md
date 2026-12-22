# Plan: Complete the type annotations at the two ingestion public seams

## Goal
- Annotate the two unannotated public-seam positions in the ingestion package (`on_ingest_complete` in `ingest_all`, the `build_error_metadata` return type) and align `file_routing.py`'s datetime import with the package's direct-name form, with no behavior change.

## Priority
Low

## Scope
- **In-Scope**: `on_ingest_complete: Callable[[], None] | None = None` in `ingest_all` plus the `collections.abc.Callable` import it needs; `build_error_metadata` return annotation `dict[str, object]`; the `file_routing.py` datetime import alignment and its four module-style usage sites; mypy gate.
- **Out-of-Scope**: package-wide annotation audits; callback protocol design (Issue Out of Scope); any behavior change.
- **Dependencies**: none new. Overlap with the open plans 20261222-175438_ingestrev002_free-text-failure-reasons and 20261222-182335_ingestrev004_embed-cost-before-stale on `scripts/rag/ingestion/ingester.py` and `scripts/rag/ingestion/file_routing.py` is judged compatible (Assumptions); no dependency order required.

## Background
- `scripts/rag/ingestion/ingester.py` `ingest_all` (`scripts/rag/ingestion/ingester.py:243` (`ingest_all`)) has `on_ingest_complete=None` (`scripts/rag/ingestion/ingester.py:246` (`on_ingest_complete`)) unannotated while the sibling parameters are annotated; `scripts/rag/ingestion/document_manager.py:135` (`Callable`) already carries the same callback annotated as `Callable[[], None] | None`, confirming the callable shape the Issue proposes matches actual use (called with no arguments, `scripts/rag/ingestion/document_manager.py:144` (`_invoke_callback`)).
- `scripts/rag/ingestion/file_routing.py` `build_error_metadata` (`scripts/rag/ingestion/file_routing.py:331` (`build_error_metadata`)) returns bare `dict` although the body builds string and integer values (envelope keys, `chunk_index` integer, `error` note), i.e. `dict[str, object]`.
- `scripts/rag/ingestion/file_routing.py:15` (`datetime`) imports the module style with four module-style usage sites (`scripts/rag/ingestion/file_routing.py:71` (`datetime`), `:83` (`datetime`), `:356` (`datetime`), `:365` (`datetime)` is cited at `:71`, `:83`, `:356`, `:365`); package siblings `scripts/rag/ingestion/etag_manager.py:9` (`datetime`) and `scripts/rag/ingestion/crawl_persister.py:11` (`datetime`) use the direct-name form `from datetime import UTC, datetime`. The four usage sites are `scripts/rag/ingestion/file_routing.py:71` (`datetime`), `scripts/rag/ingestion/file_routing.py:83` (`datetime`), `scripts/rag/ingestion/file_routing.py:356` (`datetime`), `scripts/rag/ingestion/file_routing.py:365` (`datetime`). The Issue also names `pipeline_utils.py` as a direct-name sibling; that sub-claim is disconfirmed: `pipeline_utils.py` has no datetime import at all. The drift stands on the two confirmed siblings.
- `ingester.py` currently imports `Sequence` from `collections.abc` (`scripts/rag/ingestion/ingester.py:19` (`Sequence`)); the annotation requires adding `Callable` to that import, which stays inside the Issue's constraint (annotations and imports only).
- Baseline: `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` was clean at this cycle (707 source files, 2026-12-22), so the acceptance criterion measures the annotations added, not a pre-existing failure.

## Problem
- Two public-seam positions are readable only through prose, and the import-style split is package-local drift; a divergent sidecar key set would not be caught statically.

## Reason for Change
- `rules/coding.md` typing conventions apply at public seams; these are the only unannotated positions found in the reviewed package.

## Implementation Intent
- Add the two annotations and align the datetime import, touching nothing else. The annotation shapes are fixed by existing evidence: `Callable[[], None] | None` matches the already-annotated sibling contract in `document_manager.py`, and `dict[str, object]` matches the values the `build_error_metadata` body actually builds.

## Requirements
- `REQ-001`: `ingest_all`'s `on_ingest_complete` gains the annotation `Callable[[], None] | None = None` matching the actual callable shape, with `Callable` added to the existing `collections.abc` import in `scripts/rag/ingestion/ingester.py`. No other parameter is touched.
- `REQ-002`: `build_error_metadata` in `scripts/rag/ingestion/file_routing.py` is annotated `dict[str, object]`; no other bare generic is introduced or changed.
- `REQ-003`: `scripts/rag/ingestion/file_routing.py` switches to `from datetime import UTC, datetime` and its four module-style usage sites are updated to the direct names; no other module's import style is touched (the `pipeline_utils.py` sub-claim is not actionable, see Background).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/ingester.py` | Modify: annotate `on_ingest_complete` and add `Callable` to the `collections.abc` import | REQ-001; the unannotated seam position | REQ-001; AC-1 | `scripts/rag/ingestion/ingester.py:246` (`on_ingest_complete`), `scripts/rag/ingestion/ingester.py:19` (`Sequence`) (checked in Step 2) | none (mypy gate; Issue Testing Expectations: no pytest) | Verified |
| `scripts/rag/ingestion/file_routing.py` | Modify: `dict` → `dict[str, object]` return annotation; import aligned to the direct-name form with the four usage sites updated | REQ-002, REQ-003 | REQ-002, REQ-003; AC-1 | `scripts/rag/ingestion/file_routing.py:331` (`build_error_metadata`), `scripts/rag/ingestion/file_routing.py:15` (`datetime`), `scripts/rag/ingestion/file_routing.py:71` (`datetime`) (checked in Step 2) | none (mypy gate) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/document_manager.py` | The already-annotated sibling contract (callback with no arguments returning None) and the call shape that fixes the annotation form | REQ-001 |
| `scripts/rag/ingestion/etag_manager.py`, `scripts/rag/ingestion/crawl_persister.py` | Confirmed direct-name import style the aligned module must match | REQ-003 |
| `tests/rag/ingestion/test_file_routing.py` | Behavior pins on `build_error_metadata` (call at `tests/rag/ingestion/test_file_routing.py:65` (`build_error_metadata`)) that must stay green unmodified | AC-2 |
| `tests/rag/ingestion/test_rag_ingester_callback.py` | Callback-shape pin: `tests/rag/ingestion/test_rag_ingester_callback.py:83` (`test_ingest_all_calls_on_ingest_complete`) must stay green unmodified | AC-2 |

## Acceptance Criteria
- AC-1: `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` stays clean with the annotations added (baseline clean at this cycle).
- AC-2: no behavior change — the existing pins in `tests/rag/ingestion/test_file_routing.py` and `tests/rag/ingestion/test_rag_ingester_callback.py` stay green unmodified (regression insurance run, see Tests).

## Tests
- Issue Testing Expectations: none beyond the mypy gate. The plan adds one insurance run only: targeted pytest on `tests/rag/ingestion/test_file_routing.py` and `tests/rag/ingestion/test_rag_ingester_callback.py` to confirm the annotations change no behavior (assumption recorded; not required by the Issue).

## Documentation Impact
- None expected (Issue Documentation Impact). No docs target row.

## Assumptions
- Step 8b overlap judgment: compatible for both shared files. The open plan 20261222-175438_ingestrev002_free-text-failure-reasons changes `file_routing.py` by adding a `detail` key to sidecar metadata and the journal entry, and `ingester.py` by using the enum member in the partial-embedding branch; this Plan changes only the return annotation, the import header, and one parameter annotation, so the designs do not contradict on either file. The open plan 20261222-182335_ingestrev004_embed-cost-before-stale adds the pre-check branch and counters in `ingester.py`; no contradiction on the annotated parameter line.
- The Issue's `pipeline_utils.py` sub-claim is disconfirmed (no datetime import); the import-style alignment proceeds on the two confirmed siblings only. Recorded here instead of in the Issue's original claim.
- The annotation `dict[str, object]` is the narrowest honest type for the sidecar body (str and int values); `dict[str, str]` would be wrong for `chunk_index`. No widening beyond the verified seams per the Issue Constraint.
- Regression insurance run added beyond the Issue's "no pytest needed"; it is cheap (two modules) and guards the no-behavior-change constraint. This is an assumption to confirm if the owner prefers the strict mypy-only gate.
- `ingester.py` headroom to the module-size gate is 2108 B and this Plan adds roughly two lines, well inside; confirm at the gate run.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/ingester.py` | Modify | Low (annotation-only; no behavior change, checked in Step 2) | 15 | High (98% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/file_routing.py` | Modify | Low (annotation and import header only; consumers are the module itself plus tests, checked in Step 2) | 8 | High (100% single author) | not applicable (rsynced) |

## Design
- Consumer scan (Path A): `build_error_metadata` production callers are `file_routing.py` itself (`scripts/rag/ingestion/file_routing.py:214` (`build_error_metadata`)) and tests; `ingest_all` callers are the CLI entry (`scripts/rag/ingestion/ingester.py:705` (`ingest_all`)) and tests — no tools/, db/, or MCP consumer passes `on_ingest_complete` (no `mcp_servers/` directory exists; the Issue's "MCP ingestion paths" refers to future collaborators).
- Architecture analysis (Path A): no new cross-module import beyond `Callable` from `collections.abc` in `ingester.py` (same standard-library source as the existing `Sequence` import, `scripts/rag/ingestion/ingester.py:19` (`Sequence`)); `uv run lint-imports` at this cycle: 10 kept, 0 broken.
- Historical analysis (Path A): `Churn (30d)` and `Bus Factor` are filled by `tools/fill_affected_areas.py` at the implementation gate run.
- Operational dependency inspection (Path A): N/A — no MCP server, DB, or dependency change, so no `ss`/`fuser`/`pip-audit` targets; recorded as not applicable.
- Persisted schema check: N/A for SQLite (no DDL, schema version, or migration). Journal and sidecar key sets are unchanged; the annotations make the existing shape statically visible, they do not change it.
- Predictable fallout check: `scripts/rag/ingestion/file_routing.py` is 14,078 B against the 32,768 B size gate; `scripts/rag/ingestion/ingester.py` is 30,660 B with 2108 B headroom (roughly two added lines) — confirm at the gate run. No source-inspection pins on the annotated lines (Step 2 grep: no `inspect.getsource` pins in `tests/rag/ingestion/`); no docs text pins on the import style.
- Validation quality baseline (Step 5): batch baseline recorded 2026-12-22 at `bca66ea45e6a86bf778ce7e25ca0e09eba59a6ac` (one run for the batch, idempotent-command rule): filtered suite 1 failed (flaky, `tests/integration/test_session_sqlite.py::test_b04_concurrent_writes_no_corruption` passed on single re-run), 20291 passed, 1 skipped; overall `scripts/` coverage 97.08%. The 90% diff-coverage threshold does not apply: this Plan changes no executable branch, only annotations and an import (no new lines diff-cover counts as coverable statements beyond the import, which the insurance test run exercises).

## Implementation steps
1. **Phase 1: Annotations and import alignment**
   - [ ] Annotate `on_ingest_complete` in `ingest_all` and add `Callable` to the `collections.abc` import (REQ-001; AC-1) (`scripts/rag/ingestion/ingester.py`, row 1).
   - [ ] Change the `build_error_metadata` return annotation to `dict[str, object]` and align the datetime import with the four usage sites (REQ-002, REQ-003; AC-1) (`scripts/rag/ingestion/file_routing.py`, row 2).
2. **Phase 2: Verification**
   - [ ] Run `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` (AC-1), `uv run lint-imports` (Design), the regression insurance pytest on the two pin modules (AC-2), and `uv run python tools/run_validation_gates.py`.
   - [ ] Hand off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); required because `scripts/` files change.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/ingester.py` | Type gate | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | AC-1 |
| `scripts/rag/ingestion/file_routing.py` | Type gate | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | AC-1 |
| `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_rag_ingester_callback.py` | Regression insurance (behavior unchanged) | `uv run pytest tests/rag/ingestion/test_file_routing.py tests/rag/ingestion/test_rag_ingester_callback.py` | AC-2 |
| Import contract | Contract check | `uv run lint-imports` | 10 kept, 0 broken |

## Risks
- **Risk**: the four module-style usage sites in `file_routing.py` must be updated with the import or the module breaks at runtime → **Mitigation**: all four sites (`:71`, `:83`, `:356`, `:365`) are in the same row-2 step; the insurance pytest pins the journal timestamp path (`tests/rag/ingestion/test_file_routing.py:65` route path exercises `_journal_entry`).
- **Risk**: overlap with the open plans 20261222-175438 and 20261222-182335 on `ingester.py` and `file_routing.py` → **Mitigation**: judged compatible at Step 8b (annotation-only lines, different regions; see Assumptions); no design contradiction, no dependency order required.
- **Risk**: `dict[str, object]` is looser than some consumers might expect (e.g. `json.dump` on the sidecar) → **Mitigation**: no consumer type-depends on the annotation (consumer scan); mypy is the only gate affected and stays clean by AC-1.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Annotations and import alignment (`scripts/rag/ingestion/ingester.py`, `scripts/rag/ingestion/file_routing.py`) | Completed | — | 20261223-082638 |  |
| 2 | Phase 2: Verification | Completed | 20261223-082644 | 20261223-082644 | mypy full gate clean, insurance pytest green, lint-imports kept, run_validation_gates fast Pass; annotations-only change, diff-cover N/A per plan. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-210328_01_scripts_rag_ingestion_ingester.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-210328_02_scripts_rag_ingestion_file_routing.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261221-043854_ingestrev005_seam-annotation-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-182925
- **Evidence revision**: bca66ea45e6a86bf778ce7e25ca0e09eba59a6ac
- **Related target files**: `scripts/rag/ingestion/ingester.py`, `scripts/rag/ingestion/file_routing.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 |  | `scripts/rag/ingestion/ingester.py` | 1 | AC-1 | N/A |  |
| REQ-002 |  | `scripts/rag/ingestion/file_routing.py` | 1 | AC-1 | N/A |  |
| REQ-003 |  | `scripts/rag/ingestion/file_routing.py` | 1 | AC-1 | N/A |  |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-210328 -->
