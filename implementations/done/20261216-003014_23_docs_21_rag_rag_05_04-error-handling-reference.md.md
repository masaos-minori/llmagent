## Goal
- Add one row to the RagPipeline error table for an empty or absent `sqlite_vec_so` when `use_search=True`, so the new startup rejection is documented in the table that already lists startup config-validation failure (REQ-005, REQ-015, AC-7).

## Scope
**Release unit**: documentation and hand-off

## Assumptions
- `Gated`: `plans/done/20261215-082930_piprev004_drop-unused-rag-vocabulary.md` phase 3, phase 6, and phase 8 - that Plan deletes the `Embedding*` data DTO and exception names from `scripts/rag/models_data.py` and `scripts/rag/exceptions.py` and rewrites the RagPipeline error table in this page in its phase 8, the same table this Plan adds one row to, so this row's insert must be re-located by content after those edits land (Plan Assumptions, `Depends on` bullet at plan line 13). The gated Plan's procedures are written but its phases are not executed, so the overlap is live at execution time.
- Verified at HEAD 146f02001: `## RagPipeline` at `:132`, its table header `| Error | Action |` at `:134` and `|---|---|` at `:135`, and the table body spanning `:136-140` - `DB open error` at `:136`, `use_search=False` at `:137`, `Retrieval leg failure` at `:138`, `Cross-encoder failure` at `:139`, and `Startup config validation failure` at `:140`, which states that `RagPipeline.__init__()` runs `RagConfigValidator().validate()` and a failing result raises `ValueError` and aborts construction. Matches the row's Repository Evidence (`:132-140`).
- The table is a two-column `Error`/`Action` shape, and the Ingester table above it ends at `:130`, so the insert point is inside the RagPipeline body only (REQ-015).
- The error this row documents is the resolver-side rejection raised by `_require_search_fields` (seq 04) before `RagPipeline` construction completes, which is a different mechanism from the `RagConfigValidator().validate()` rejection described at `:140` (REQ-005).

## Design decisions
- Add one row rather than extend `:140`: REQ-015 names one new row, and the two failures have different raise sites - one is the validator over the MCP-side config object, the other is the rag-layer resolver's required-key check - so folding them into one row would misattribute the mechanism (REQ-005, REQ-015).
- The row's `Action` text names the mechanism precisely: `ValueError` naming `sqlite_vec_so` aborts construction when `use_search=True`, and `use_search=False` is unaffected because `_require_search_fields` gates on the flag (REQ-005, AC-4).
- No numeric timeout value appears in the new row, and no wording describes the embedding keys as gone: AC-7 forbids restating `30` or `30000` on a rag-side page and forbids "removed", "previously", and "no longer" phrasing on an edited page (AC-7).

## Alternatives considered
- Extend the existing `Startup config validation failure` row with a clause about `sqlite_vec_so`: rejected - the two checks live in different modules (`shared.config_validator` versus `rag.config_resolution`), and REQ-015 asks for a distinct row (REQ-005, REQ-015).
- Also add a row for the `RagDatabaseConnection.__enter__` empty-knob `ValueError` (seq 05's knob requirement): rejected - REQ-015 names exactly one row for this page, and the connection-side rejection is the same startup abort rather than a runtime pipeline error an operator distinguishes (REQ-006, REQ-015).
- Add an `Error`/`Action` row for embedding-key validation changes: rejected - validation behavior for `embed_retry` and `embed_workers` is unchanged, and this page documents pipeline error handling rather than config ownership (REQ-003, REQ-015).

## Implementation
### Target file
`docs/21_rag/rag_05_04-error-handling-reference.md`

### Procedure
1. In the Commit 5 commit, after the gated `piprev004` phases have landed, re-locate the RagPipeline table by content (`## RagPipeline` header and its `| Error | Action |` rows) and confirm the table still has the same two-column shape (REQ-015; Gated gate applied).
2. Insert one row into that table for an empty or absent `sqlite_vec_so` with `use_search=True`: the `Action` column states that construction aborts with a `ValueError` naming the key, and no other row is reordered, deleted, or reworded (REQ-005, REQ-015).
3. Run `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_quality.py` and confirm no finding, then confirm the Markdown table renders as two columns with the new row inside the RagPipeline body (Plan Phase 6, Validation plan).

### Method
- One inserted table row in one section; the executable proof is the documentation checker set plus a table-shape check.

### Details
- The neighboring `use_search=False` row at `:137` already documents the opposite posture, so the new row's `use_search=True` condition reads consistently with the existing table rather than contradicting it (REQ-005, AC-4).
- The page's Keywords block at `:145` is maintained by the documentation tooling; this row adds no keyword and leaves it to the generator (Plan Validation plan).
- The Ingester table above at `:124-130` mentions `embed_retry` retry behavior, which this Plan leaves true for the ingestion side, so this row touches neither (REQ-003, REQ-015).

## Compatibility considerations
- This row lands in Commit 5 and describes the behavior Commits 2-4 produce; landing it earlier would document a rejection the resolver does not yet perform (REQ-005, REQ-015).
- The gated `piprev004` phase 8 rewrites the embedding-exception prose in this same table; a content-anchored insert keeps its rewrite intact and keeps the new row inside the RagPipeline section rather than the Ingester section (Plan Assumptions, Step 8b).
- Blast radius is documentation only; no code imports this page (Affected areas).

## Security considerations
- No security surface changes. The change tells an operator that a missing `sqlite_vec_so` value stops the pipeline at startup rather than degrading silently at query time (AC-7).

## Rollback considerations
- Revert with Commit 5: reverting this page alone removes the documentation of a rejection the code still performs, so any rollback must be the whole Commit 5 unit to keep prose and code consistent (REQ-015).

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_quality.py` report no finding (REQ-015, Validation plan).
- `uv run python -m tools.check_compat_shims --check-removed-names --check-doc-symbols` reports no finding for this page (AC-7).
- `rg -n "sqlite_vec_so" docs/21_rag/rag_05_04-error-handling-reference.md` matches exactly the new row, and `rg -n "removed|previously|no longer" docs/21_rag/rag_05_04-error-handling-reference.md` returns no match (AC-7).

## Completion criteria
- The RagPipeline table contains exactly one new row for the empty `sqlite_vec_so` with `use_search=True` condition, its two-column shape is intact, no other row changed, and both documentation checkers report no finding (REQ-005, REQ-015; AC-7).

## Out of Scope
- `docs/21_rag/rag_05_01-configuration-reference.md` and `docs/21_rag/rag_01_system_overview.md` (seq 22 and seq 24); the Ingester error table above this section; `piprev004`'s embedding-exception rewrite of this table (the gate for this file); the resolver and connection code that raise the errors (seq 04 and seq 05).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm the gated `piprev004` phases have landed and re-locate the RagPipeline table by content | Completed | 2026-12-16 | 2026-12-16 | REQ-015 ; executed in Commit 5 d36b477cc; gates green at Plan Phase 5 |
| 2 | Insert the one `sqlite_vec_so` row into that table | Completed | 2026-12-16 | 2026-12-16 | REQ-005, REQ-015; Gated: plans/done/20261215-082930_piprev004_drop-unused-rag-vocabulary.md phase 3, phase 6, and phase 8 - all three edit this page's tables ; executed in Commit 5 d36b477cc; gates green at Plan Phase 5 |
| 3 | Run the documentation checker set | Completed | 2026-12-16 | 2026-12-16 | AC-7 ; executed in Commit 5 d36b477cc; gates green at Plan Phase 5 |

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
- **Requirement ID**: REQ-015
- **Source issue**: issues/20261214-204009_piprev009_sqlite-default-conflict.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110742_piprev009_sqlite-default-conflict.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-003014
- **Related target files**: `docs/21_rag/rag_05_04-error-handling-reference.md`
## Execution Result (2026-12-16)
- Anchor re-confirmed at HEAD: the "Startup config validation failure" row of the RagPipeline table was byte-identical to the record; the new row was inserted directly below it with no other row reordered or reworded.
- Executed in Commit 5 (d36b477cc): one table row - empty or absent `sqlite_vec_so` with `use_search=True` raises `ValueError` naming the key before the database is opened - matching the resolver behavior recorded in seq 04 (the guard test is `tests/rag/test_config_resolution.py`'s vec-requirement cases).
