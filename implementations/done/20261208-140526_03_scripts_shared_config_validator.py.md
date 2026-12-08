## Goal

Validate numeric ranges of the RAG configuration at startup: positive retries, workers and top-k values, non-negative busy timeout, valid score range (`REQ-003`).

## Scope
**Release unit**: single-dto

One new check in `RagConfigValidator.validate`. The validator is shared by `RagPipelineConfig.load` and `resolve_rag_config`.

## Assumptions

- Plan correction 2026-12-08 (owner approval): the posture-view derivation moved from `rag_pipeline_security.py` (no change needed) to `rag_pipeline_server.py`, and the release unit `single-dto` was declared for phases 2 and 3.
- Verified: `validate()` has no range checks; `config/rag_pipeline_mcp_server.toml` and `config/ingester.toml` hold values inside the ranges below (`top_k_* 20/15/5`, `rag_min_score 2.0`, `embed_retry 3`, `embed_workers 1`, `sqlite_busy_timeout_ms 30000`).
- Rules (design choice, recorded here): `embed_retry`, `embed_workers`, `top_k_search`, `top_k_rerank`, `rag_top_k`, `max_chunks_per_doc`, `mqe_n_queries` must be integers >= 1; `sqlite_busy_timeout_ms` an integer >= 0; `rag_min_score` a finite number >= 0; a key is checked only when present; a boolean is not a number.
- The existing posture checks in `rag_pipeline_security.py` stay as defense in depth; this check makes the same violations fail at config load.
- Overlap judgment (sequencing, recorded through the Plans' `Depends on` bullets): the RAG startup-posture, pipeline-outcomes and contract-drift Plans (ragrem002, ragrem004, ragrem010) also target files of this Plan and wait for this Plan's DTO, so the edits are sequential, not competing.

## Design decisions

- `_check_numeric_ranges(rag)` (new) returns a list of errors, one per violation, each naming the key and the received value; `validate` extends `errors` with it.
- Reuse `_is_number` for the numeric test.

## Alternatives considered

N/A: the Plan's Design section records the alternatives.

## Implementation
### Target file
`scripts/shared/config_validator.py`

### Procedure
- Add `_check_numeric_ranges` (new) as a static method with the rules above.
- Call it from `validate()` after `_check_prompt_template_types`.
- Update the class docstring to list the range rule.

### Method
- Follow the shape of `_check_prompt_template_types`: iterate a module-level mapping of key to minimum.

### Details
- Check `rg -n 'RagConfigValidator' scripts tests` for other callers whose fixtures may carry out-of-range values.

### Companion test files
- `tests/shared/test_config_validator.py`
  - Procedure: Add cases: each rule accepts the boundary value and rejects the value below it, a boolean, and a string; an absent key passes; the error text names the key.
  - Validation: `uv run pytest tests/shared/test_config_validator.py tests/rag/test_config_resolution.py`.

## Compatibility considerations

A config with an out-of-range value now fails startup (intended); shipped configs are in range.

## Security considerations

N/A: validation only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/shared/test_config_validator.py tests/rag`.

## Completion criteria

- Each range violation produces a keyed error and the shipped configs still validate.

## Out of Scope

- Changing posture checks.
- Capacity-key validation.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-142500 | 20261208-142500 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261208-142500 | 20261208-142500 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-142500 | 20261208-142500 |  |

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
- **Requirement ID**: `REQ-003` (startup numeric range validation)
- **Source issue**: issues/20261125-093146_ragrem001_rag-runtime-tool-contracts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-193117_ragrem001_rag-runtime-tool-contracts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-140526
- **Related target files**: `scripts/shared/config_validator.py`, `tests/shared/test_config_validator.py`
