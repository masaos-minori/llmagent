## Goal
- Add `rrf_k` to the validated-integer enumeration of `docs/21_rag/rag_05_01-configuration-reference.md` in the commit-1 commit, so the documented rule is never narrower than the code, and state the default `60` and the rag-layer owner in the key-coverage bullet in the commit-3 commit without contradicting the precedence sentence (REQ-002, REQ-008).

## Scope
**Release unit**: documentation and hand-off

## Assumptions
- The row spans release units: the key-bullet edit belongs to "documentation and hand-off" (Plan phases 5-6, Issue commit 3), while the validated-integer enumeration edit is pinned by Plan Design decision 4 to the same commit as the `_INT_MINIMUMS` entry, so it rides in the commit-1 commit of the "rag `rrf_k` validation" unit (Plan phases 1-2).
- Verified at HEAD 146f02001: the key-coverage bullet at `:63` names `rrf_k` inside the list of covered keys and states no value; the validation paragraph at `:68` reads "`embed_retry`, `embed_workers`, `top_k_search`, `top_k_rerank`, `rag_top_k`, `max_chunks_per_doc` and `mqe_n_queries` must be integers of at least 1, `sqlite_busy_timeout_ms` an integer of at least 0, and `rag_min_score` a finite number that is not negative" - an enumeration of exactly the eight keys registered at HEAD that omits `rrf_k`; the precedence sentence at `:70` states that a key present in the `.toml` file overrides "the corresponding code default in `RagPipelineConfig`". Matches the Plan's recorded evidence.
- The page documents the rag-pipeline MCP process's own file (`config/rag_pipeline_mcp_server.toml`, `Used by: rag-pipeline-mcp only` at `:61`); the `:70` precedence rule names the MCP DTO's default, which is a different layer from the rag-layer `_DEFAULTS_FOR_ALL` default this Plan records (Plan Assumptions, no-parity-gate decision).
- No gate on this row: none of the five gated Frozen Plans edits this page (the Plan's `Depends on` bullets name `rag_03_04`, `rag_03_06`, `rag_03_01`, `repository.py`, and `test_rag_repository.py` only), so the recorded `:63`, `:68`, `:70` numbers measure at execution time for this row.
- Forward overlap recorded, not gating: `plans/20261215-110742_piprev009_sqlite-default-conflict.md` targets this page later in the execution order (its target row names the SQLite timeouts in the same key list and the `sqlite_timeout` bound); whichever edit lands on the same sentence second re-locates it by content (Plan Assumptions, Step 8b forward overlap).
- Adversarial verification 2026-12-16 at HEAD f00ed6e33: all five gated Plans have landed without touching this page; `:63`, `:68`, `:70` re-confirmed byte-identical. `RagPipelineConfig` carries `rrf_k: int = 60` as a dataclass field default (`rag_pipeline_models.py:57`) and `from_dict` repeats `default=60` at `:94` - both untouched by this Plan (the `:70` precedence sentence names the DTO default, a different layer from `_DEFAULTS_FOR_ALL`).

## Design decisions
- Split the row across the two commits exactly as Plan Design decision 4 pins it: the enumeration gains `rrf_k` in the same commit as the code registration, because a page that enumerates the validated keys exhaustively would otherwise document a narrower rule than the code enforces for exactly one commit (REQ-002; AC-2, AC-6).
- Wording keeps the two layers separate in the bullet: `60` is stated as the rag-layer default owned by `_DEFAULTS_FOR_ALL` in `rag/config_resolution.py`, while `:70`'s precedence sentence about the MCP file overriding `RagPipelineConfig` stays byte-identical; the new text says nothing about the two values being equal (Plan Assumptions; Design decision 4's rejected parity sentence).

## Alternatives considered
- Editing both regions in commit 3 - rejected: Plan Design decision 4 pins the enumeration edit to the `_INT_MINIMUMS` commit for exactly the reason recorded in the Plan's target-file row (`:68` enumerates the keys exactly).
- Also restating the range on the `:68` sentence as "of at least 1" for `rrf_k` - the enumeration sentence already says "must be integers of at least 1" for the keys it names, so adding `rrf_k` to the list is the whole edit; no second range statement (REQ-008).
- Editing `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md:53` too - rejected: its "performs two checks" sentence is already stale for four existing rules and is `piprev014`'s finding (Plan Design decision 4, alternatives; AC-6 names that page as unchanged).

## Implementation
### Target file
`docs/21_rag/rag_05_01-configuration-reference.md`

### Procedure
1. Plan Phase 2 (commit 1, same commit as seq 01): locate the validation paragraph by content and insert `rrf_k` into the list of keys that "must be integers of at least 1", keeping `sqlite_busy_timeout_ms`'s "at least 0" clause and the `rag_min_score` clause byte-identical (REQ-002; AC-2, AC-6).
2. Plan Phase 5 (commit 3): locate the key-coverage bullet by content and extend it so `rrf_k` carries its default `60` and the rag-layer owner (`_DEFAULTS_FOR_ALL` in `rag/config_resolution.py`) inline, matching the bullet's existing compact key-list style (REQ-008; AC-6).
3. Keep the precedence sentence (`:70` at HEAD) byte-identical and confirm the new bullet text does not contradict it: the sentence speaks of the MCP file overriding `RagPipelineConfig` defaults, the bullet speaks of the rag-layer default (REQ-008; Plan target-file row, "without contradicting its precedence sentence").
4. Coordinate with seq 01: the enumeration edit and the `_INT_MINIMUMS` registration land in the same commit (Plan Design decision 4).

### Method
- Two content-anchored text edits in two commits; after each landing run `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain rag` (no findings) - `check_function_references` tolerates `_DEFAULTS_FOR_ALL` because it is a map name, not a backticked `name()` call (Plan Design decision 4, Compatibility impact).

### Details
- No removal or history phrasing ("removed", "previously", "no longer") anywhere on the page (REQ-008; AC-6).
- Change no other bullet, sentence, or table row of the page; the `auth_token`, "Single configuration object", and file-independence paragraphs stay byte-identical (REQ-009).

## Compatibility considerations
- The page is documentation for a file that `deploy/deploy.sh:166` rsyncs; the enumeration edit makes the shipped page describe the enforced rule from commit 1 onward, which is what AC-6 pins (`:68`'s enumeration names `rrf_k`) (Plan Validation plan).
- Forward overlap with the open `plans/20261215-110742_piprev009_sqlite-default-conflict.md`: that Plan edits the same key list and validation region later in the execution order for the sqlite keys; this row's insertions are content-anchored and its text survives that landing, and that Plan's own re-location is its responsibility (Plan Assumptions, Step 8b).
- `uv run python tools/generate_reference_table.py --check` is unaffected: the page is hand-written and carries no generated marker (Plan Documentation Impact).

## Security considerations
- The operator-facing page now states which integer keys fail startup, including `rrf_k`, matching the enforced startup failure (AC-6).

## Rollback considerations
- Two text edits revert as text, each inside its own commit unit: the enumeration line reverts with the seq 01 commit, the bullet edit with the commit-3 unit (Plan Release units).

## Validation plan
- After commit 1: `rg -n "must be integers of at least 1" docs/21_rag/rag_05_01-configuration-reference.md` names `rrf_k` in the enumeration (AC-2, AC-6).
- After commit 3: the key-coverage bullet contains `60` and the `_DEFAULTS_FOR_ALL` owner sentence, and the page contains none of "removed", "previously", "no longer" (AC-6).
- `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain rag` report no issue for the page (Plan Validation plan).
- `uv run python tools/generate_reference_table.py --check` and `uv run python tools/check_contract_drift.py` report no drift (AC-7).

## Completion criteria
- The validation paragraph's integer enumeration names `rrf_k` from commit 1 onward; the key-coverage bullet names the default `60` and the rag-layer owner from commit 3 onward; the precedence sentence and every other region are byte-identical, and both docs checkers report nothing (REQ-002, REQ-008; AC-2, AC-6).

## Out of Scope
- The `:68`-adjacent sqlite timeout text and the `sqlite_timeout` bound (`piprev009`); the `use_rrf=False` warning sentence and the `rag_min_score` clause (Plan Scope Out-of-Scope); `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` (`piprev014`); the other three documentation pages (seq 11-13); the MCP-side `RagPipelineConfig` defaults (Plan Scope Out-of-Scope, follow-up issue per UNK-03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `rrf_k` to the validated-integer enumeration in the commit-1 commit (Plan Phase 2) | Completed | 2026-12-16 | — | executed in commit 17b75779b |
| 2 | State the default `60` and the rag-layer owner in the key-coverage bullet in the commit-3 commit (Plan Phase 5) | Completed | 2026-12-16 | — | executed in commit 00708a81f |
| 3 | Run check_docs_quality.py, check_docs_consistency.py --domain rag, generate_reference_table.py --check, and check_contract_drift.py (Plan Phases 5, 6) | Completed | 2026-12-16 | 2026-12-16 | docs gates green pre-commit; full Phase 6 checks green (19797 passed, 137 ADR tests, no drift) |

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
- **Requirement ID**: REQ-002, REQ-008
- **Source issue**: issues/20261214-204007_piprev007_single-source-rrf-k.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-094805_piprev007_single-source-rrf-k.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-233030
- **Related target files**: `docs/21_rag/rag_05_01-configuration-reference.md`
