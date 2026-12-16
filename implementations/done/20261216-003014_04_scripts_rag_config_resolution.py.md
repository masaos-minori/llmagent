## Goal
- Move the rag-side connection defaults onto the layer that owns connections and make the vec extension path a startup requirement: import `DEFAULT_SQLITE_TIMEOUT` and `DEFAULT_SQLITE_BUSY_TIMEOUT_MS` into `scripts/rag/config_resolution.py`, replace the `5` and `5000` literals at `:93-94` and the `vec0.so` literal at `:92` with the constants and the empty sentinel, drop the two embedding keys from `_DTO_FIELDS` and `_DEFAULTS_FOR_ALL`, and extend `_require_search_fields` so `use_search=True` names an empty `sqlite_vec_so` (REQ-004, REQ-005).

## Scope
**Release unit**: rag-side connection contract

## Assumptions
- Verified at HEAD 146f02001: `_DTO_FIELDS` spans `:44-69` with `"sqlite_vec_so"` at `:60`, `"sqlite_timeout"` at `:61`, `"sqlite_busy_timeout_ms"` at `:62`, `"embed_retry"` at `:63`, `"embed_workers"` at `:64`; `_ALL_FIELDS = _DTO_FIELDS | CAPACITY_FIELDS` at `:72`; `_DEFAULTS_FOR_ALL` spans `:74-102` with `"rag_db_path": ""` at `:91`, `"sqlite_vec_so": "/opt/llm/sqlite-vec/vec0.so"` at `:92`, `"sqlite_timeout": 5` at `:93`, `"sqlite_busy_timeout_ms": 5000` at `:94`, `"embed_retry": 3` at `:95`, `"embed_workers": 4` at `:96`; `_apply_defaults` at `:145-151` builds `{k: raw[k] if k in raw else _DEFAULTS_FOR_ALL[k] for k in _ALL_FIELDS}`; `_require_search_fields` spans `:167-184` with the gate at `:173-174`, the tuple `("rag_db_path", "llm_url", "embed_url")` at `:176`, and the `f"RAG config requires non-empty {', '.join(empty_fields)} when use_search=True"` raise at `:181-184`; `resolve_rag_config` spans `:187-236`, validates the raw layered dict at `:221-229`, calls `_require_search_fields(filtered_cfg)` at `:229`, and builds `RagConfigImpl(**{k: v for k, v in filtered_cfg.items() if k in _DTO_FIELDS})` at `:236`. Matches the Plan's recorded evidence.
- Reproduction recorded at HEAD: `resolve_rag_config({})` returns `sqlite_timeout == 5`, `sqlite_busy_timeout_ms == 5000`, and `sqlite_vec_so == '/opt/llm/sqlite-vec/vec0.so'`; deleting `"sqlite_timeout"` from `_DEFAULTS_FOR_ALL` raises `KeyError('sqlite_timeout')` at `:151`, which is why the two embedding keys must leave `_DTO_FIELDS` and `_DEFAULTS_FOR_ALL` in the same edit as `_ALL_FIELDS` derives from both.
- Baselines recorded before any edit (REQ-001): `rg -n "vec0\.so" scripts tools` returns 2 matches (`:92` and `scripts/rag/db_connection.py:25`), `RagConfigImpl(` appears 8 times under `scripts` and `tests/rag/test_config_resolution.py` only, `uv run pytest tests/rag -q` is 1050 passed, and `tests/rag/test_config_resolution.py` collects 28 cases.
- `Gated`: `plans/done/20261215-094805_piprev007_single-source-rrf-k.md` phases 2 and 4 - the phase 2 map entry shifts the validator spans this row depends on, and the phase 4 edits land in this module's docstring (`:1-3`) and the `:217-219` early-return region, so `:1-3`, `:83` (`"rrf_k": 60`), and the `:217` block are re-located by content rather than by number (Plan `Depends on` bullets, Step 8b).
- Forward overlap recorded, not gating: `issues/20261214-204013_piprev013_merge-small-rag-modules.md` may relocate this module and `issues/20261214-204014_piprev014_stale-docstring-claims.md` owns the `:1-3` docstring wording; neither has a plan, so whichever lands later re-locates by content (Plan Assumptions, Step 8b).

## Design decisions
- The constants are imported, not copied: `.importlinter` already permits `rag -> db`, and `scripts/rag/db_connection.py:9-10` already imports `db.config` and `db.helper`, so the direction adds no contract (REQ-004; Plan Reference Files).
- `"sqlite_vec_so": ""` becomes the resolver default, matching the sentinel `scripts/db/config.py:45` and `scripts/db/helper.py:94` already use, so "unconfigured" is one value across the layers rather than a deployed absolute path baked into a resolver (REQ-004, Design decision 2).
- The vec path is required only on the `use_search=True` path, inside the existing `_require_search_fields`, because the `use_search=False` path must keep resolving without a database - `tests/agent/test_rag_get_cfg.py:51-60`, `tests/rag/test_config_resolution.py:150-157` and `:302-305`, and the early return at `scripts/rag/pipeline.py:213-214` all depend on it (REQ-005, AC-4).
- Both embedding keys leave `_DTO_FIELDS` and `_DEFAULTS_FOR_ALL` in this row, in the same commit as the protocol and DTO deletions, because `_apply_defaults` (`:151`) is keyed by `_ALL_FIELDS` and `:236` filters by `_DTO_FIELDS`: removing one set alone produces either a `KeyError` or a `TypeError` (REQ-004, REQ-007).

## Alternatives considered
- Keep the `vec0.so` literal as the resolver default and require only the path: rejected - it is the second of the two `scripts tools` matches AC-1 must zero out, and a default pointing at a deployment path is what made an unconfigured rag process look configured (REQ-004, Problem).
- Add a separate `sqlite_vec_so` check inside `resolve_rag_config` instead of extending the existing tuple: rejected - `_require_search_fields` is already the startup gate that names all empty fields together, and a second raise would report one missing key per message (REQ-005).
- Add the vec requirement to the `use_search=False` path too: rejected - three named tests and the pipeline's `use_search=False` early return must keep resolving without a database (REQ-005).
- Keep the two keys in `_DEFAULTS_FOR_ALL` and only remove them from `_DTO_FIELDS`: rejected - `_ALL_FIELDS` (`:72`) is built from `_DTO_FIELDS`, so the keys would still be filled into the filtered mapping and dropped silently at `:236`, leaving two dead default entries (REQ-004).

## Implementation
### Target file
`scripts/rag/config_resolution.py`

### Procedure
1. After the gated piprev007 phase 4 edits land, re-locate the module docstring, `_DTO_FIELDS`, `_DEFAULTS_FOR_ALL`, and the `RagConfigImpl` early return by content, because that Plan's docstring sentence and trust-boundary comment shift every following span (Plan Phase 3).
2. Add `from db.config import DEFAULT_SQLITE_BUSY_TIMEOUT_MS, DEFAULT_SQLITE_TIMEOUT` to the import block, keeping the existing import order and the `importlinter`-legal `rag -> db` direction (REQ-004).
3. Delete the `"embed_retry"` and `"embed_workers"` entries from `_DTO_FIELDS` (the two consecutive entries after `"sqlite_busy_timeout_ms"`) and the two matching entries from `_DEFAULTS_FOR_ALL` (the pair after `"sqlite_busy_timeout_ms": 5000`), in the same commit as the protocol and DTO deletions (REQ-004, REQ-007).
4. Replace `"sqlite_timeout": 5` with `"sqlite_timeout": DEFAULT_SQLITE_TIMEOUT` and `"sqlite_busy_timeout_ms": 5000` with `"sqlite_busy_timeout_ms": DEFAULT_SQLITE_BUSY_TIMEOUT_MS`, and replace the `vec0.so` literal with `"sqlite_vec_so": ""`, keeping `"rag_db_path": ""` above it and `llm_url` and `embed_url` byte-identical (REQ-004, AC-1).
5. Leave `"rrf_k"`, the three refiner keys, `use_search`, and the capacity-splat line at the end of the dict untouched; the `rrf_k` default belongs to the gated piprev007 Plan (REQ-004 boundary).
6. Extend `_require_search_fields`: the checked tuple becomes `("rag_db_path", "sqlite_vec_so", "llm_url", "embed_url")` and its docstring names all four fields, keeping the `use_search` gate and the "name all empty fields together" raise shape byte-identical in structure (REQ-005).
7. Extend the `resolve_rag_config` `Raises:` section so it names `sqlite_vec_so` alongside the other required fields (REQ-005).
8. Run `uv run pytest tests/rag/test_config_resolution.py tests/agent/test_rag_get_cfg.py -q`, then `uv run pytest tests/rag -q`, `uv run mypy scripts`, and `PYTHONPATH=scripts uv run lint-imports` (Plan Phase 3, Validation plan).

### Method
- Two imported names, one sentinel, four deleted keys, and one longer tuple; the contract proof is the unmocked resolver cases in seq 11 plus the existing `use_search=False` cases, because a mocked validator hides the default flow.

### Details
- The empty-string default only takes effect when a config never names `sqlite_vec_so`; every shipped file states a path (`config/rag_pipeline_mcp_server.toml:51`, `config/ingester.toml:46`, `config/crawler.toml`), and `RagPipelineConfig.from_dict` already defaults to `""` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:82`), so the MCP shape already matches this sentinel (REQ-004).
- With the two keys gone from `_DTO_FIELDS`, a config that still ships `embed_retry` or `embed_workers` (for example `config/ingester.toml:53-54`) is dropped by `_apply_defaults` rather than reaching the DTO, while `RagConfigValidator` still bounds those keys in the raw dict - the pairing the manifest exclusion in seq 09 records (REQ-004, REQ-008).
- The resolver's own default satisfies the new `sqlite_timeout: 1` bound by construction, because `DEFAULT_SQLITE_TIMEOUT` is `30` (seq 03, REQ-003).

## Compatibility considerations
- Every rag process resolves its configuration through this module, and three defaults plus one startup requirement change (Affected areas). The effective timeout values move from `5`/`5000` to `30`/`30000`, matching all four shipped config files, so a process that relied on the smaller rag-side values now gets the shipped values.
- A deployment that never set `sqlite_vec_so` and runs with `use_search=True` now fails at startup instead of silently loading `/opt/llm/sqlite-vec/vec0.so`; that is the intended behavior change and it is documented in seq 22 and seq 23 (REQ-005, AC-7).
- The eight `SimpleNamespace`-shaped fixtures in seven modules keep the two embedding kwargs: `_apply_defaults` drops keys the DTO no longer declares, so they are inert rather than broken, and their removal is a recorded fixture-hygiene follow-up (REQ-013, Plan Assumptions).
- Later rows depend on this landing in the same commit as the validator entry and the DTO deletions; `scripts/rag/pipeline.py:122-125` keeps storing the resolved values and `:219-223` keeps passing all four knobs, so the production construction site needs no edit (row Related Tests).

## Security considerations
- Removing a hardcoded absolute library path from a resolver default means the extension path always comes from configuration the operator controls, and an unconfigured search process now stops at startup rather than loading whatever sits at the packaged path (AC-1, Reason for Change).
- The new startup requirement names the offending key in one message and leaks no other configuration value (REQ-005).

## Rollback considerations
- Commit 2 reverts this row together with seq 03, seq 11, and seq 12: reverting only this file restores the `5`/`5000` defaults and the vec literal, and seq 11's constant-equality and vec-requirement cases fail immediately, which is the intended coupling (Plan Implementation Intent).
- The import line is the only new dependency, and it is removed by the same revert, so the `rag -> db` contract never weakens in either direction (Plan Phases).

## Validation plan
- `rg -n "vec0\.so" scripts tools` returns no match once this row and seq 05 land, because the two HEAD matches are exactly these two lines (AC-1, Validation plan).
- `rg -n "sqlite_timeout: int = |sqlite_busy_timeout_ms: int = " scripts/rag` returns no match after seq 05 lands; the `5`/`5000` literals are gone from both files (REQ-001, AC-1).
- `uv run pytest tests/rag/test_config_resolution.py tests/agent/test_rag_get_cfg.py -q` collects 28 to 32 and is green, resolved timeouts equal the imported constants, and empty `sqlite_vec_so` with `use_search=True` raises naming the key (Validation plan, REQ-010).
- `uv run pytest tests/rag -q` stays green (1050 passed at HEAD, plus the new cases), `uv run mypy scripts` is green, and `PYTHONPATH=scripts uv run lint-imports` keeps 10 contracts with `shared` still a leaf (AC-8).
- `resolve_rag_config({"use_search": True, "rag_db_path": "/x", "llm_url": "u", "embed_url": "e"})` reports `sqlite_vec_so == ""` in the raise message when the vec key is absent, and `resolve_rag_config({"use_search": False})` still resolves (AC-4, AC-6).

## Completion criteria
- Both constants are imported and used as the resolver defaults, `"sqlite_vec_so": ""` replaces the packaged path, the two embedding keys are gone from `_DTO_FIELDS` and `_DEFAULTS_FOR_ALL`, `_require_search_fields` and the `Raises:` docstring name `sqlite_vec_so`, the `use_search=False` path still resolves, and the resolver, agent, rag, mypy, and import-contract gates are green (REQ-004, REQ-005; AC-1, AC-4, AC-6).

## Out of Scope
- The db-layer constant declarations (seq 01) and their parity test (seq 13); the `"sqlite_timeout": 1` validator entry (seq 03) and the validator cases (seq 12); the resolver cases themselves (seq 11); `scripts/rag/pipeline.py:219-223` and the other 17 `RagDatabaseConnection(` construction sites (seq 05, seq 10); `scripts/rag/models_config.py` and `scripts/shared/types.py` (seq 06, seq 07); the `tools/_contract_manifests.py` exclusion (seq 09); the `:1-3` module docstring's stale `build_rag_cfg_adapter`-adjacent wording, which `piprev014` owns; the eight `SimpleNamespace` fixture pairs (Plan Scope Out-of-Scope).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the docstring, `_DTO_FIELDS`, `_DEFAULTS_FOR_ALL`, and the early return by content after the gated piprev007 phase 4 edits land | Completed | 2026-12-16 | 2026-12-16 | REQ-004; Gated: plans/done/20261215-094805_piprev007_single-source-rrf-k.md phases 2 and 4 ; executed in Commits 2 and 4 (1237e6660, ecf433273); gates green at Plan Phase 5 |
| 2 | Import both constants, replace `:92-94`, and delete the four embedding entries in the Commit 2 commit | Completed | 2026-12-16 | 2026-12-16 | REQ-004, REQ-007, AC-1 ; executed in Commits 2 and 4 (1237e6660, ecf433273); gates green at Plan Phase 5 |
| 3 | Extend `_require_search_fields` and the `Raises:` section to name `sqlite_vec_so`, keeping the `use_search` gate | Completed | 2026-12-16 | 2026-12-16 | REQ-005, AC-4, AC-6 ; executed in Commits 2 and 4 (1237e6660, ecf433273); gates green at Plan Phase 5 |
| 4 | Run the resolver and agent suites, the full rag regression set, mypy, and the import-contract gate | Completed | 2026-12-16 | 2026-12-16 | AC-4, AC-6, AC-8 ; executed in Commits 2 and 4 (1237e6660, ecf433273); gates green at Plan Phase 5 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | piprev007 phases 2 and 4 are unexecuted at HEAD, so the recorded spans shift after that Plan lands; the gated edits must be applied first or this row re-locates every span by content | Yes | 2026-12-16 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-004, REQ-005
- **Source issue**: issues/20261214-204009_piprev009_sqlite-default-conflict.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110742_piprev009_sqlite-default-conflict.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-003014
- **Related target files**: `scripts/rag/config_resolution.py`

## Adversarial Verification (2026-12-16)
- Confirmed at HEAD 9bbbf3427: the gated piprev007 and piprev003 edits have landed - the docstring names `_DEFAULTS_FOR_ALL` ownership of `rrf_k`, `_DTO_FIELDS` carries `"rrf_k"`, and `_DEFAULTS_FOR_ALL` carries `"rrf_k": 60`; every recorded span shifted, edits located by content. The two embedding entries to delete sit after `"sqlite_busy_timeout_ms"` in both maps; `_require_search_fields` carries the three-field tuple; the `Raises:` section names the three fields; the trust-boundary early return is byte-identical.
- Commit-placement correction (measured): `RagConfigImpl` has 25 fields and zero dataclass defaults (probed at HEAD: constructing it without `embed_retry`/`embed_workers` raises `TypeError: RagConfigImpl.__init__() missing 2 required positional arguments`), and `resolve_rag_config` ends with `RagConfigImpl(**{k: v for k, v in filtered_cfg.items() if k in _DTO_FIELDS})`. Deleting the four embedding entries in the Commit 2 commit (as the Plan's Phase 3 bullet and the Execution Status step 2 note phrase it) makes every resolution raise that `TypeError` while the DTO still requires the two fields - the Plan's own Commit 4 paragraph and this row's Procedure step 3 ("in the same commit as the protocol and DTO deletions", REQ-007) are the technically correct landing, so the four deletions move to Commit 4 with the DTO declarations. Commit 2 keeps the pair at `3`/`4` in both maps, which keeps every resolver path constructible.
- `RagConfigValidator` is not on the MCP construction path (`from_dict` uses `get_typed`), so Commit 2's `"sqlite_timeout": 1` entry cannot flip `tests/mcp_servers/rag_pipeline` cases; the `sqlite_timeout = 0` acceptance flip stays scheduled in Commit 4 as REQ-012 states.

## Execution Result (2026-12-16)
- Measured blast radius beyond the target table: the new vec requirement also gates injected MCP configs. `RagPipelineConfig` carries `use_search: bool = True` fixed and `sqlite_vec_so` defaulting to `""`, so the three injected fixture configs in `tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py` (`_cfg`) and `test_rag_pipeline_mcp_service.py` (two `fake_cfg`) raised `ValueError: RAG config requires non-empty sqlite_vec_so when use_search=True` through `RagPipeline -> resolve_rag_config` after this row landed (5 cases). The Plan's 24-row target table does not list these two files; the intended-contract reading is that an injected MCP config without a vec path must fail exactly like a TOML-shaped one, so the fixtures gained the test-owned `sqlite_vec_so="/test/vec0.so"` in a recorded fixup commit. The fourth construction site (`test_start_hands_the_same_dto_to_the_pipeline`) spies out `RagPipeline` and never resolves, so it stays byte-identical. All other suites verified green after Commit 2 (`tests/agent`, `tests/integration`, `tests/tools`, `tests/rag/ingestion`, `tests/shared`, `tests/db`, 9645 + 3374 passed).
