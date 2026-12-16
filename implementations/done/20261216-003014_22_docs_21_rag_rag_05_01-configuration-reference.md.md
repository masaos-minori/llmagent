## Goal
- State the connection-value ownership and the `sqlite_vec_so` requirement in the rag_pipeline section of the configuration reference, and mark the two embedding keys as ingestion-only at the ingester section (REQ-015, AC-7).

## Scope
**Release unit**: documentation and hand-off

## Assumptions
- `Gated`: `plans/done/20261215-094805_piprev007_single-source-rrf-k.md` phase 5 - that Plan edits the key bullet, the startup-validation sentence, and the precedence rule of this same page, so this row's four sentence-level edits must be re-located by content after they land (Plan Assumptions, `Depends on` bullet at plan line 11). The gated Plan's procedures are written but its phases are not executed, so the overlap is live at execution time.
- Verified at HEAD 146f02001: `## `config/rag_pipeline_mcp_server.toml`` at `:59`; the key bullet at `:63` enumerates the SQLite path, the `sqlite-vec` library, the endpoints, the stage switches, the search sizing keys, `rrf_k`, `mqe_n_queries`, refiner limits, and the prompt templates but names neither SQLite timeout; the startup-validation sentence at `:68` enumerates `embed_retry`, `embed_workers`, `top_k_search`, `top_k_rerank`, `rag_top_k`, `max_chunks_per_doc`, and `mqe_n_queries` as integers of at least 1, `sqlite_busy_timeout_ms` as an integer of at least 0, and `rag_min_score` as a finite non-negative number; and the precedence rule at `:70` states that a `.toml` key overrides "the corresponding code default in `RagPipelineConfig`". Matches the row's Repository Evidence (`:54`, `:63`, `:68`, `:70`).
- The ingester-section bullet at `:54` already lists `sqlite_vec_so`, "SQLite timeouts", embedding retry, and `embed_workers` as `config/ingester.toml` keys, and the crawler bullet at `:33` independently mentions "SQLite timeouts" for `config/crawler.toml`; neither is this row's edit region except `:54` (REQ-015).
- `rg "30" docs/21_rag` and `rg "30000" docs/21_rag` currently return no rag-side statement of the connection values, and the only page that states them is `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:137-138`, which this Plan leaves as the single statement (AC-7).

## Design decisions
- Edit four sentences rather than adding a section: the page already enumerates the rag_pipeline keys at `:63`, the validated keys at `:68`, and the precedence rule at `:70`, and REQ-015 names exactly those three plus the ingester bullet at `:54`, because a stale enumeration is exactly the drift AC-7 measures (REQ-015, AC-7).
- Wording for the precedence rule must attribute the rag-layer connection values to the db-layer constants rather than to `RagPipelineConfig` defaults, because after Commits 1 and 3 the resolver no longer restates numbers while the MCP-side dataclass still does: the sentence has to stay true for both layers in one page (REQ-004, REQ-015).
- The embedding-key statements describe ownership, not history: REQ-015 forbids "removed", "previously", and "no longer" phrasing, so the ingester bullet states that `embed_retry` and `embed_workers` are ingestion-dict keys with no query-side DTO field, and the validation sentence states they are validated when present (REQ-015, AC-7).
- No numeric value is written into any rag-side page: the added text names keys and bounds (`sqlite_timeout` as an integer of at least 1) without the new `30` and `30000`, keeping `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:137-138` the only place those numbers are documented (AC-7).

## Alternatives considered
- Add a new "SQLite connection" subsection to the page: rejected - REQ-015 names four existing sentences as the edit regions, and a new section would duplicate the key enumerations the page already owns (REQ-015).
- Document the new `30` and `30000` values on this page for operator convenience: rejected - AC-7 states no rag-side page may restate them, and duplicating them here is the same duplication this Plan is removing in code (AC-7).
- Also edit the crawler bullet at `:33` because it mentions SQLite timeouts: rejected - that page region belongs to `config/crawler.toml`, whose resolver this Plan does not touch (Plan Scope).
- Rewrite the whole precedence paragraph to explain the three config files: rejected - the paragraph's other claims (independence from `agent.toml`) are correct and out of this Plan's evidence (Plan Out of Scope).

## Implementation
### Target file
`docs/21_rag/rag_05_01-configuration-reference.md`

### Procedure
1. In the Commit 5 commit, after the gated `piprev007` documentation phase has landed, re-locate the rag_pipeline key bullet by content and add the SQLite connection timeouts to its list of keys, keeping the existing key names and order otherwise byte-identical (REQ-015; Gated gate applied).
2. Re-locate the startup-validation sentence by content and extend it so `sqlite_timeout` is named as an integer of at least 1, and add that `embed_retry` and `embed_workers` are validated when present although `RagPipelineConfig` does not carry them, keeping the existing bound statements for `sqlite_busy_timeout_ms` and `rag_min_score` byte-identical (REQ-015, REQ-003).
3. Re-locate the precedence rule by content and extend it so the rag-layer resolver's connection values come from the db-layer constants in `scripts/db/config.py` rather than from restated numbers, and so `sqlite_vec_so` is stated as required when `use_search=True`, while the existing `.toml`-overrides-`RagPipelineConfig` claim for the MCP-side keys stays accurate (REQ-004, REQ-005, REQ-015).
4. Re-locate the `config/ingester.toml` key bullet by content and state there that `embed_retry` and `embed_workers` are ingestion-dict keys with no query-side DTO field (REQ-015).
5. Run `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain rag`, and `uv run python -m tools.check_compat_shims --check-removed-names --check-doc-symbols` and confirm no finding (Plan Phase 6, Validation plan).

### Method
- Four sentence-level edits on one page, each anchored by content rather than line number because three other Frozen Plans edit the same regions; the executable proof is the documentation checker set.

### Details
- The page is one of the three pages the Plan's documentation-scope row names, together with the error-handling reference and the system overview (Plan Documentation Impact).
- `:66`'s "single configuration object" paragraph and `:84`/`:86`'s `http_timeout` notes are HTTP-timeout material unrelated to the SQLite knobs, and this row leaves them byte-identical (REQ-015).
- The page's "Hardcoded Values" section at `:74` lists code-level values this page already declares non-configurable; this row adds no entry to it because the connection values are documented through the db-layer constants, not as hardcoded rag numbers (AC-7).

## Compatibility considerations
- This row lands in Commit 5 and must describe the state Commits 1-4 produced: a resolver that imports the constants, a `use_search=True` requirement on `sqlite_vec_so`, and a DTO without the embedding fields. Writing the sentences before those commits land would document a state the code does not have (REQ-015).
- The gated `piprev007` phase 5 edits the same three sentences for `rrf_k`; a content-anchored edit keeps both Plans' additions present instead of overwriting one another (Plan Assumptions, Step 8b).
- Blast radius is documentation only: no code imports this page, and the three checkers named in the Validation plan are the only consumers (Affected areas).

## Security considerations
- No security surface changes. The change makes the required-versus-defaulted status of `sqlite_vec_so` explicit to operators, which is the documentation counterpart of the new startup rejection (AC-7).

## Rollback considerations
- Revert with Commit 5: reverting this page alone restores prose that describes the pre-change resolver, which the checkers do not flag, so any rollback must be the whole Commit 5 unit to keep prose and code consistent (REQ-015).

## Validation plan
- `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain rag` report no finding for this page (REQ-015, Validation plan).
- `uv run python -m tools.check_compat_shims --check-removed-names --check-doc-symbols` reports no finding, i.e. the page names no removed code symbol (AC-7).
- `rg -n "sqlite_timeout" docs/21_rag/rag_05_01-configuration-reference.md` matches the key bullet and the validation enumeration, and `rg -n "30|30000" docs/21_rag` still returns no match (AC-7).
- `rg -n "removed|previously|no longer" docs/21_rag/rag_05_01-configuration-reference.md` returns no match after the commit (AC-7).

## Completion criteria
- The four sentences are present in their existing paragraphs, no rag-side page states `30` or `30000`, no edited page uses the forbidden phrasing, and all three documentation checkers report no finding (REQ-015; AC-7).

## Out of Scope
- `docs/21_rag/rag_05_04-error-handling-reference.md` and `docs/21_rag/rag_01_system_overview.md` (seq 23 and seq 24); `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:137-138`, which stays the single statement of the connection values; the code-side resolver and validator edits (seq 04 and seq 03); `piprev007`'s `rrf_k` documentation additions (the gate for this file).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm the gated `piprev007` documentation phase has landed and re-locate the four sentences by content | Completed | 2026-12-16 | 2026-12-16 | REQ-015 ; executed in Commit 5 d36b477cc; gates green at Plan Phase 5 |
| 2 | Edit the key bullet and the startup-validation sentence | Completed | 2026-12-16 | 2026-12-16 | REQ-015, REQ-003; Gated: plans/done/20261215-094805_piprev007_single-source-rrf-k.md phase 5 - that phase edits the same key bullet and validation sentence ; executed in Commit 5 d36b477cc; gates green at Plan Phase 5 |
| 3 | Edit the precedence rule and the ingester-section bullet | Completed | 2026-12-16 | 2026-12-16 | REQ-004, REQ-005, REQ-015; Gated: plans/done/20261215-094805_piprev007_single-source-rrf-k.md phase 5 - that phase edits the same precedence rule ; executed in Commit 5 d36b477cc; gates green at Plan Phase 5 |
| 4 | Run the documentation checker set | Completed | 2026-12-16 | 2026-12-16 | AC-7 ; executed in Commit 5 d36b477cc; gates green at Plan Phase 5 |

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
- **Related target files**: `docs/21_rag/rag_05_01-configuration-reference.md`
## Execution Result (2026-12-16)
- Anchors re-confirmed at HEAD before editing: all four recorded sentences were byte-identical to the live file and each edit applied on the first attempt.
- Executed in Commit 5 (d36b477cc): (1) the rag_pipeline key bullet names `sqlite_timeout` and `sqlite_busy_timeout_ms`; (2) the startup-validation sentence moves `sqlite_timeout` into the at-least-1 integer group and states that `embed_retry` and `embed_workers` are validated when present although `RagPipelineConfig` does not carry them; (3) the precedence rule attributes the resolver's connection values to `DEFAULT_SQLITE_TIMEOUT` and `DEFAULT_SQLITE_BUSY_TIMEOUT_MS` in `scripts/db/config.py` rather than restated numbers and states the non-empty `sqlite_vec_so` requirement under `use_search=True`; (4) the ingester bullet states the two embedding keys are ingestion-dict keys with no query-side DTO field.
- AC-7 state: no edited sentence restates `30` or `30000` (the numeric statement stays in `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`), and no edited sentence uses removed/previously/no longer wording; the two pre-existing `removed` matches in `rag_01_system_overview.md` (lines 73 and 180, out-of-scope sentences about `rag_query_service_url` and file retention) were left byte-identical.
