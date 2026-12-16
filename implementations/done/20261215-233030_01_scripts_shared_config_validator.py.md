## Goal
- Register `"rrf_k": 1` in `_INT_MINIMUMS` and extend the comment above it in the Plan Phase 2 commit, so the existing `_check_numeric_ranges` branches reject `-1`, `0`, `bool`, and non-int values on every path `resolve_rag_config` validates, with no new check method (REQ-002).

## Scope
**Release unit**: rag `rrf_k` validation

## Assumptions
- Verified at HEAD 146f02001: `_INT_MINIMUMS` at `:33-42` holds the eight keys `embed_retry`, `embed_workers`, `top_k_search`, `top_k_rerank`, `rag_top_k`, `max_chunks_per_doc`, `mqe_n_queries`, `sqlite_busy_timeout_ms` (`0`) and not `rrf_k`; the comment at `:30-32`; `_check_numeric_ranges` at `:147-181` with a type branch producing `Configuration key 'rrf_k' must be an integer, got ...` and a minimum branch producing `Configuration key 'rrf_k' must be >= 1, got -1`. Matches the Plan's recorded evidence.
- Probe shape confirmed: at HEAD `resolve_rag_config` returns `-1`, `0`, `"60"`, and `True` unchanged; adding the line turns all four into `ValueError: RAG config validation failed: [...]` while an absent key still resolves to `60` (Plan REQ-001, Design decision 1).
- No gate on this row: none of the five gated Frozen Plans edits `scripts/shared/config_validator.py` (Plan `Depends on` bullets name only `repository.py`, `test_rag_repository.py`, and four documentation pages).
- Adversarial verification 2026-12-16 at HEAD f00ed6e33: all five gated Plans have landed, so every `Depends on` gate is satisfied; this row's anchors re-confirmed byte-identical - comment `:30-32`, `_INT_MINIMUMS` `:33-42` (eight keys, no `rrf_k`), file 10923 B; `_check_numeric_ranges` def sits at `:148` (Plan cites the branch region at `:147-181`; untouched either way). Correction: `rg -n "rrf_k" config` also matches `config/agent.toml:148` (`memory_rrf_k = 60`, the memory-side key owned by memrev002 and Out-of-Scope); the only shipped rag-layer `rrf_k` remains the TOML's `60`, so the "no shipped value is rejected" conclusion holds. Baselines re-measured at HEAD: `tests/rag` 1060 (Plan 1050 - drift from piprev001-006 guard modules), seven-file impact set 522 (Plan 529 - drift from piprev006 phase 3), `tests/shared/test_config_validator.py` 81 collected. Reproductions recorded via /tmp/opencode/piprev007_repro.py: `rrf_merge(..., rrf_k=-1)` raises `ZeroDivisionError`; `resolve_rag_config` returns `-1`, `0`, `"60"`, `True` unchanged and an absent key resolves to `60`; `FusionStage(rrf_k=-1).run(ctx)` raises `ZeroDivisionError`, and `scripts/rag/stage_lifecycle.py`'s except tuple (now `:90-97`, five types, unchanged content) does not catch it - no stage record.

## Design decisions
- Register the bound in `RagConfigValidator._INT_MINIMUMS` and add nothing to `scripts/rag/config_resolution.py` (Plan Design decision 1, resolving the Issue's third `不明`): `resolve_rag_config` already converts validator errors into `ValueError` at `scripts/rag/config_resolution.py:232` for every dict-shaped and object-shaped path, and the MCP `load()` path runs the same validator at `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:120`, so one registration covers all paths; a second rag-side check would recreate `issues/done/20260825_config_validators_duplicate_range_checks_issue.md`.
- Adopt `>= 1` as the accepted domain (UNK-02 recommended proposal): the memory side already rejects `< 1` (`scripts/agent/services/config_validators.py:295-297`, asserted at `tests/agent/test_config_dataclasses.py:525-527`), and `sqlite_busy_timeout_ms` stays the single documented `0` exception.
- Insert `"rrf_k": 1,` between `"mqe_n_queries": 1,` and `"sqlite_busy_timeout_ms": 0,`, keeping the documented exception entry last in the map (REQ-002).

## Alternatives considered
- A hard rejection written inside `resolve_rag_config` after `_apply_defaults` (the Issue's proposal) - rejected: it is the second implementation of the same rule (Plan Design decision 1).
- A warning-level rule only - rejected: `rrf_k = -1` is a guaranteed `ZeroDivisionError` mid-request, not a quality concern, and the eight existing keys are errors.
- A `__post_init__` bound on `RagConfigImpl` (`scripts/rag/models_config.py:13-40`) - rejected: the DTO is the output of validation and a bound there would not cover the MCP `RagPipelineConfig` path production uses.

## Implementation
### Target file
`scripts/shared/config_validator.py`

### Procedure
1. Plan Phase 1: run the `REQ-001` scans and suites and record the counts in the commit messages - `rg -n "rrf_k" scripts/rag` (13 matches in 6 files), `rg -n "\b60\b" scripts/rag` (5), `rg -c "rrf_merge\(" tests/rag/test_rag_repository.py` (12), `rg -c "rrf_k" tests/rag/test_rag_repository.py` (3), `rg -n "FusionStage\(" tests` (14 sites, 4 already passing `rrf_k`), `uv run pytest tests/rag -q` (1050), the seven-file impact set (529), `tests/rag/test_rag_repository.py` alone (69 collected), `PYTHONPATH=scripts uv run lint-imports` (10 kept) - and record the four HEAD reproductions: `RagScorer.rrf_merge([hits], rrf_k=-1)` raising `ZeroDivisionError`, `resolve_rag_config` returning `-1`, `0`, `"60"`, and `True` unchanged, and `FusionStage(rrf_k=-1).run(ctx)` raising `ZeroDivisionError` with no entry in `last_stage_results` (REQ-001). All figures were re-measured at HEAD 146f02001 before this document was written.
2. Plan Phase 2 (commit 1): locate `_INT_MINIMUMS` by content, insert `"rrf_k": 1,` after the `mqe_n_queries` entry, and extend the `:30-32` comment so it names the newly covered integer keys while keeping the busy-timeout exception sentence (REQ-002; AC-2).
3. Coordinate with seq 14: the `docs/21_rag/rag_05_01-configuration-reference.md:68` enumeration edit lands in this same commit, because that line enumerates the validated integer keys exhaustively (Plan Documentation Impact).

### Method
- Content-anchored insertion into the map and comment; after the edit run `uv run ruff check .` and `uv run mypy scripts` (no new finding) and the seq 06 cases, which prove the rejection shape independently of the resolver.

### Details
- Do not touch `_check_numeric_ranges` (`:147-181`), the `rag_min_score` branch, `_check_prompt_template_types`, the removed-keys rules, or the `use_rrf=False` warning at `:100-105`; add no new check method and no `rrf_k` handling anywhere else (REQ-002, REQ-009).
- Keep the module docstring and the `shared.capacity_metrics` import untouched: the file stays a `shared` leaf gaining no knowledge of rag (Plan Architecture analysis).

## Compatibility considerations
- The accepted configuration domain narrows: `rg -n "rrf_k" config` matches only `config/rag_pipeline_mcp_server.toml:69` (`60`) and every shipped test value is at least 9, so no existing expectation breaks; `tests/integration/test_standard_config_integration.py` runs `RagConfigValidator().validate(own)` on the real file and must stay green (Plan Risk 2 mitigation, Phase 2).
- Forward overlap: `plans/20261215-110742_piprev009_sqlite-default-conflict.md` plans to add keys to the same map later in the execution order; whichever change lands second re-locates the map by content (Plan Assumptions, Step 8b forward overlap).
- The file grows from its measured 10923 B and stays under the 32768 B `check_module_size.py` gate (AC-7).
- `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` stays unchanged despite the new rule it never enumerated (`piprev014` owns that page) (REQ-009).

## Security considerations
- An out-of-range value now fails at process start (server refuses to boot) instead of raising an unrecorded `ZeroDivisionError` mid-request after the MQE and embedding cost is paid (Plan Problem, Operational dependency inspection).

## Rollback considerations
- One line removes the bound; the seq 06 and seq 07 test blocks stay as the record of the decision (Plan Design decision 1, Reversibility). The commit-1 unit is independently revertable from commits 2 and 3 (Plan Release units).

## Validation plan
- `rg -n "\"rrf_k\": 1" scripts/shared/config_validator.py` reports the line after the commit; `rg -c "def _check" scripts/shared/config_validator.py` is unchanged (AC-2; Plan Validation plan).
- `uv run pytest tests/shared/test_config_validator.py -q` passes with the six seq 06 cases: `-1`, `0`, `"60"`, `True` each report exactly one error naming `rrf_k`; `1`, `60`, and `{}` report none (AC-2).
- `uv run pytest tests/rag tests/shared tests/mcp_servers/rag_pipeline -q` green, then `uv run pytest tests/integration/test_standard_config_integration.py -q` green against the real files (Plan Phase 2).
- `uv run python tools/check_module_size.py` and `uv run python tools/check_docstrings.py` clean (AC-7).

## Completion criteria
- `_INT_MINIMUMS` names nine keys with `"rrf_k": 1`; `_check_numeric_ranges` is byte-identical; the four rejected shapes each produce exactly one error naming `rrf_k` and the accepted shapes produce none; commit 1's message carries the recorded baselines and the four reproductions (REQ-001, REQ-002; AC-2, AC-7).

## Out of Scope
- The validator-level cases (seq 06) and the resolution-level cases (seq 07); the `rag_05_01` `:63` key-bullet edit and the other three documentation pages (seq 11-14); every signature change (seq 02, 03); any check, bound, or value change in `scripts/rag/config_resolution.py` (REQ-002); the memory-side `validate_memory_rrf_k` and its constant pair (Plan Scope Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Capture the REQ-001 counts, suite baselines, and the four HEAD reproductions (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | REQ-001; all figures re-measured at HEAD 146f02001 executed in commit 17b75779b; gates green at Plan Phase 6 |
| 2 | Insert `"rrf_k": 1` and extend the `:30-32` comment in the commit-1 commit (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | REQ-002; AC-2 executed in commit 17b75779b; gates green at Plan Phase 6 |
| 3 | Land the `rag_05_01-configuration-reference.md` enumeration edit in the same commit (seq 14 coordinates) | Completed | 2026-12-16 | 2026-12-16 | REQ-002, REQ-008; Plan Documentation Impact executed in commit 17b75779b; gates green at Plan Phase 6 |
| 4 | Run ruff, mypy, the pytest sets, module-size, and docstring gates (Plan Phases 2, 6) | Completed | 2026-12-16 | 2026-12-16 | AC-2, AC-7 executed in commit 17b75779b; gates green at Plan Phase 6 |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-009
- **Source issue**: issues/20261214-204007_piprev007_single-source-rrf-k.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-094805_piprev007_single-source-rrf-k.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-233030
- **Related target files**: `scripts/shared/config_validator.py`
