## Goal
- Remove the 23 restated default values from `RagPipelineConfig.from_dict` so the dataclass field defaults are the only written defaults (`REQ-001`: single owner of defaults), with no change to any resolved value or error message (`REQ-002`, `REQ-003`: behavior preserved; `REQ-004`: helpers, `load()` and the view untouched).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the body of `RagPipelineConfig.from_dict` and a per-key regression in the companion test file.
- Plan Implementation step 1 (tests) and step 2 (source) are both covered by this document; the test file is its companion.

## Assumptions
- The 23 restated defaults equal their field defaults at HEAD `2d5155bf7` (measured in the Plan's Step 2: 12 `get_typed`, 4 `get_strict_bool`, 6 `str(d.get(key, ""))`, 1 `get_str`).
- Refinement of the Plan's Design: the fallback is written as the class attribute `cls.<field>` (for a dataclass field with a plain default it returns the default) rather than `getattr(cls, "<field>")`. It is the same mechanism, and a misspelled name is caught by mypy as well as by the per-key test.
- The Plan's overlap check (`tools/check_plan_target_overlaps.py`) lists no overlap for this Plan's two target files; piprev009 has already landed, so the `sqlite_*` field values are not in flux.
- A present `None` for the six `str()` keys yields `"None"` today; that is preserved only because the Issue forbids behavior change, not because it is a supported input.

## Design decisions
- Keep every existing helper call and its argument order; only the default argument changes from a literal to `cls.<field>`. Helper signatures and messages are untouched, so present-key behavior (including present `None` per idiom) cannot change.
- `use_search` is not read by `from_dict` and stays a field-only default.

## Alternatives considered
- N/A: the Plan's Design records the rejected alternative (forwarding only present keys without a default needs a per-key `None` guard and a new helper layer).

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`

### Procedure
1. Companion test first (run it green against the unchanged code): add the pre-change literal table and the present-`None` pins.
2. Rewrite `from_dict` in the target file.
3. Re-run the companion tests; they must pass unchanged.

### Method
- In `RagPipelineConfig.from_dict`, for each of the 23 keys replace the literal fallback with the field default of the same name:
  - the 6 string keys: `str(d.get("llm_url", cls.llm_url))`, likewise `embed_url`, `rag_db_path`, `sqlite_vec_so`, `mqe_prompt_template`, `rerank_prompt_template` (the `str()` coercion of a present value stays);
  - the 12 `get_typed` keys: `default=cls.sqlite_timeout`, `cls.sqlite_busy_timeout_ms`, `cls.mqe_n_queries`, `cls.rrf_k`, `cls.top_k_search`, `cls.top_k_rerank`, `cls.rag_top_k`, `cls.rag_min_score`, `cls.max_chunks_per_doc`, `cls.refiner_max_tokens`, `cls.refiner_max_chars_per_chunk`, `cls.refiner_timeout`;
  - the 4 `get_strict_bool` keys: third positional argument `cls.use_mqe`, `cls.use_rrf`, `cls.use_rerank`, `cls.use_refiner`;
  - `auth_token`: `get_str(d, "auth_token", cls.auth_token)`.
- Do not touch the field declarations, `load()`, `non_secret_view()` or the pydantic models.

### Details
- After the edit, `rg -n "default=|, True\)|, False\)" scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` must show only `default=cls.<field>` forms inside `from_dict` and the pydantic `Field(default=False)` / `default_factory` entries.
- `mypy` must accept `cls.<field>` for all 23 names (each is a defaulted dataclass field).

### Companion test files
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py`
  - Procedure: add a parametrized test over all 23 keys asserting `getattr(RagPipelineConfig.from_dict({}), key)` equals a literal value table recorded from the pre-change code (`llm_url` `""`, `sqlite_timeout` `30`, `sqlite_busy_timeout_ms` `30000`, `mqe_n_queries` `3`, `use_mqe` `True`, `use_rrf` `True`, `rrf_k` `60`, `use_rerank` `True`, `use_refiner` `False`, `top_k_search` `20`, `top_k_rerank` `15`, `rag_top_k` `5`, `rag_min_score` `2.0`, `max_chunks_per_doc` `3`, `refiner_max_tokens` `512`, `refiner_max_chars_per_chunk` `300`, `refiner_timeout` `30.0`, the other string keys and `auth_token` `""`); add present-`None` pins: `sqlite_timeout: None` gives `30`, `llm_url: None` gives `"None"`, `auth_token: None` gives `""` (the boolean `None` rejection is already pinned by the existing switch test).
  - Validation: `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py -q` passes before and after the source edit.

## Compatibility considerations
- No value or message changes; `RagPipelineConfig()` and `from_dict({})` stay equal. Callers (`load()`, tests, `dataclasses.replace(RagPipelineConfig(), ...)`) are unaffected.

## Security considerations
- N/A: no trust boundary, secret handling or validation change (`auth_token` still resolves through `get_str`, including `${ENV:...}` references).

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/rag_pipeline tests/integration/test_standard_config_integration.py -q`
- `uv run ruff check .`, `uv run mypy scripts`, `uv run python tools/check_contract_drift.py`
- `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md` section 7.

## Completion criteria
- `from_dict` writes no literal default (`REQ-001`); the per-key table test and the pins pass before and after the edit (`REQ-002`, `REQ-003`).
- The existing type-rejection tests pass with unchanged assertions; the validation commands above are clean (`REQ-004`).
- `docs/21_rag/rag_05_01-configuration-reference.md` line 70 is confirmed still accurate (no edit expected).

## Out of Scope
- Any default value change (`rrf_k = 60` included); `scripts/shared/config_utils.py`; `load()`; `non_secret_view()`; adopting the `scripts/db/config.py` sqlite constants; the pydantic request models.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the per-key table test and the present-`None` pins; run green on unchanged code | Completed | 20261217-142836 | 20261217-142836 | from_dict: 23 fallbacks now read cls.<field>; ruff/mypy/bandit/lint-imports/gates pass |
| 2 | Rewrite `RagPipelineConfig.from_dict` to read fallbacks from the field defaults | Completed | 20261217-141952 | 20261217-142836 | Files: tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py, scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py; stale check clean table + present-None tests added; 280 targeted pass; full suite 19887 passed, 1 unrelated failure (untracked scripts/rag/mcp/ leftover makes test_rag_mcp_package_removed fail); diff-cover: no measurable changed lines, exit 0 |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the rag-pipeline plus standard-config tests | Completed | 20261217-142836 | 20261217-142836 | N/A for docs |
| 4 | Confirm the configuration-reference doc line stays accurate | Completed | 20261217-142836 | 20261217-142836 | N/A: no docs/00_index.md task-scope mapping for rag_pipeline_models.py; rag_05_01 line 70 still accurate |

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
- **Requirement ID**: `REQ-001` (single default owner), `REQ-002` (absent keys unchanged), `REQ-003` (type errors unchanged), `REQ-004` (helpers and startup path untouched)
- **Source issue**: issues/20261216-173747_mcpdto001_collapse-from-dict-default.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-140913_mcpdto001_collapse-from-dict-default.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-141814
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py`
