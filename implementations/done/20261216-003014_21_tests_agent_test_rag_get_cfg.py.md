## Goal
- Delete the two embedding kwargs from the `_RAG_CFG_BASE` fixture base, and keep this module's existing removal-guard block and `use_search=False` cases intact as the pattern and the regression proof the Plan relies on (REQ-013, REQ-005, AC-4, AC-5).

## Scope
**Release unit**: embedding-field surface removal

## Assumptions
- Verified at HEAD 146f02001: `_RAG_CFG_BASE = RagConfigImpl(` at `:15`, whose kwargs run `:16-41` with `sqlite_vec_so="/opt/llm/sqlite-vec/vec0.so"` at `:31`, `sqlite_timeout=5` at `:32`, `sqlite_busy_timeout_ms=5000` at `:33`, `embed_retry=3` at `:34`, `embed_workers=4` at `:35`, and `rerank_prompt_template=...` at `:38`; `def _make_rag_cfg(**overrides) -> RagConfigImpl:` at `:44` returns `dc_replace(_RAG_CFG_BASE, **overrides)` at `:46`, with `from dataclasses import replace as dc_replace` at `:7`. Matches the row's Repository Evidence (`:15`, `:31-35`).
- The empty-configuration proof the Plan cites for AC-4 is `TestRagPipelineGetCfg::test_get_cfg_error_path` at `:51-60`, which asserts `result.use_search is False` at `:58` and the empty `llm_url`/`embed_url`/`rag_db_path` at `:59-61`; this row must keep that case byte-identical (AC-4).
- The removal-guard block `# ── Removal guards ──` at `:150` containing `test_rag_llm_module_does_not_exist` at `:153` and `test_pipeline_stage_result_not_in_rag_types` at `:161` is the shape `REQ-014` names as the pattern for the new guard module (seq 15); this row changes nothing in it (REQ-014).
- Baseline recorded before any edit (REQ-001): the module collects 8 cases, and `rg -n "RagDatabaseConnection" tests/agent/test_rag_get_cfg.py` returns no match, so the module is unaffected by seq 05's `RagDatabaseConnection.__enter__` change (row Related Tests).

## Design decisions
- Delete only the two embedding kwargs and keep the `sqlite_*` kwargs: REQ-013 names `:34-35` as this module's pair, and `_RAG_CFG_BASE` supplies `use_search=True` at `:25`, so the fixture keeps exercising the search-enabled DTO shape that seq 04's required-key rule protects (REQ-005, REQ-013).
- Add nothing to this module: REQ-005's new `sqlite_vec_so` requirement is asserted in `tests/rag/test_config_resolution.py` (seq 11), and this module's role for AC-4 is to keep proving the opposite posture - `use_search=False` resolves with an empty config - which its existing case already does (REQ-005, AC-4).
- Do not extend the removal-guard block here even though the block is the cited pattern: REQ-014 places the new embedding-field guard in `tests/rag/test_removed_rag_config_fields.py`, and duplicating it in an agent-side module would split one contract across two files (REQ-014).

## Alternatives considered
- Add a `use_search=True` empty-`sqlite_vec_so` case to this module because it already imports `resolve_rag_config`: rejected - the row's Action names only the kwargs deletion, and REQ-010 places every new resolver case in the resolver's own test module (REQ-010, REQ-013).
- Delete `sqlite_timeout=5` and `sqlite_busy_timeout_ms=5000` at `:32-33` because the fixture never opens a database: rejected - the DTO still declares them, and AC-5 scopes the deletion to the embedding pair (REQ-013, AC-5).
- Rewrite the guard block's docstrings to name the new embedding guard: rejected - the block documents other, already-completed removals, and cross-referencing an unexecuted Plan is speculative documentation (Plan Out of Scope).

## Implementation
### Target file
`tests/agent/test_rag_get_cfg.py`

### Procedure
1. In the Commit 4 commit, delete the `embed_retry=3,` and `embed_workers=4,` kwargs from the `_RAG_CFG_BASE` construction at `:34-35`, keeping the `sqlite_*`, `use_*`, refiner-limit, and prompt-template kwargs byte-identical and in order (REQ-013).
2. Confirm the construction still closes with a complete 23-kwarg set, i.e. no kwarg names a field `RagConfigImpl` no longer declares and no declared field is missing, by running the module suite (REQ-013).
3. Run `uv run pytest tests/agent/test_rag_get_cfg.py -q` and confirm the 8 collected cases are green, including `test_get_cfg_error_path` at `:51` still asserting the resolved `use_search is False` and empty endpoints (REQ-005, AC-4), then `uv run pytest tests/rag tests/agent -q` (Plan Phase 5, Validation plan).

### Method
- Two deleted kwargs in one module-level fixture base; the executable proof is that the 23-field DTO constructs and the module's existing empty-config and guard cases all still pass.

### Details
- The packaged-path literal at `:31` stays: test-supplied values are outside AC-1's `scripts tools` scan scope (Plan Assumptions).
- `sqlite_timeout=5` at `:32` and `sqlite_busy_timeout_ms=5000` at `:33` are fixture values, not rag-side defaults, and are not evidence for or against AC-1 or AC-2 (AC-2, REQ-013).
- `TestDeleteModelsGetCfg` at `:140` and the file-delete guard at `:141` are unrelated agent-side coverage in the same module and stay untouched (REQ-013).

## Compatibility considerations
- Commit 4 internal ordering matters as elsewhere: landing this row before seq 07 leaves two inert extra kwargs, landing it after seq 07 without it leaves `_RAG_CFG_BASE` failing with `TypeError` at import time, which fails the whole module rather than one case (REQ-013).
- Blast radius is confined to this module and the agent-side regression run named in the Plan's Commit 4 validation; the module imports `rag.pipeline` internals only inside cases, so seq 04's resolver changes reach it only through `test_get_cfg_error_path` (Affected areas).
- The `dc_replace` override path at `:46` keeps working because `dataclasses.replace` follows the DTO's field set, which seq 07 narrows in the same commit (REQ-013).

## Security considerations
- No security surface changes. The change removes two unread settings from a fixture set the agent-side tests previously had to keep in sync with a protocol they never read (AC-5).

## Rollback considerations
- Revert with Commit 4: reverting this module alone while keeping seq 07 reintroduces two kwargs for fields the DTO does not declare, which fails the module at collection rather than silently (REQ-013).

## Validation plan
- `uv run pytest tests/agent/test_rag_get_cfg.py -q` collects 8 and is green with no `TypeError` (REQ-013, Validation plan).
- `rg -n "embed_retry|embed_workers" tests/agent/test_rag_get_cfg.py` returns no match after the commit (AC-5).
- `uv run pytest tests/rag tests/agent -q`, `uv run mypy scripts`, and `uv run python tools/check_module_size.py` stay green with this module `ALL OK` (AC-4, AC-5, AC-8).

## Completion criteria
- Both embedding kwargs are deleted, every remaining kwarg names a declared field, the `sqlite_*` fixtures and the removal-guard block are untouched, `test_get_cfg_error_path` still proves the `use_search=False` empty-config resolution, and the module collects 8 green cases (REQ-005, REQ-013; AC-4, AC-5).

## Out of Scope
- The DTO field deletions (seq 07) and the protocol deletions (seq 06); the resolver's `_require_search_fields` and `_DTO_FIELDS` edits (seq 04) and its new resolver cases (seq 11); the new embedding-field guard module (seq 15); this module's existing `rag.llm` and `rag.types` guards (REQ-014); the `SimpleNamespace`-shaped fixture pairs REQ-013 leaves untouched (REQ-013).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the module's 8-case collection and the `_RAG_CFG_BASE` kwargs before editing | Completed | 2026-12-16 | 2026-12-16 | REQ-001, REQ-013 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 2 | Delete the two embedding kwargs from `_RAG_CFG_BASE` in the Commit 4 commit | Completed | 2026-12-16 | 2026-12-16 | REQ-013, AC-5 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 3 | Run the module suite and the rag/agent regression set | Completed | 2026-12-16 | 2026-12-16 | AC-4, AC-5, AC-8 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |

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
- **Requirement ID**: REQ-013
- **Source issue**: issues/20261214-204009_piprev009_sqlite-default-conflict.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110742_piprev009_sqlite-default-conflict.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-003014
- **Related target files**: `tests/agent/test_rag_get_cfg.py`
## Execution Result (2026-12-16)
- Executed in Commit 4 (ecf433273) via the count-asserted strip script: the two kwargs are deleted from the `RagConfigImpl(` fixture construction in `tests/agent/test_rag_get_cfg.py`; collected count unchanged, the module is green in the `tests/agent` slice of the three-tree run.
