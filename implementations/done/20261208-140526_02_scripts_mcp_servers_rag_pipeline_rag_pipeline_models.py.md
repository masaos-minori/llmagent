## Goal

Make `RagPipelineConfig` the one frozen runtime DTO: strict booleans, every field the RAG runtime needs, no separate adapter (`REQ-001`, `REQ-002`, `REQ-004`).

## Scope
**Release unit**: single-dto

`RagPipelineConfig`, `from_dict`, `non_secret_view` and removal of `build_rag_cfg_adapter`. The service, server and their tests are later procedures of the same release unit.

## Assumptions

- Plan correction 2026-12-08 (owner approval): the posture-view derivation moved from `rag_pipeline_security.py` (no change needed) to `rag_pipeline_server.py`, and the release unit `single-dto` was declared for phases 2 and 3.
- Current state (verified): `RagPipelineConfig` is a mutable dataclass; `from_dict` coerces booleans with `bool()`; `build_rag_cfg_adapter` builds a `SimpleNamespace` and the service passes a second 10-key `module_cfg` dict to `RagPipeline`. `resolve_rag_config` layers an object `cfg` over `module_cfg` and the defaults, so `vars(cfg)` of a complete DTO needs no `module_cfg`.
- The pipeline normalizes URLs itself (`rag/pipeline.py` calls `build_llm_url` and `build_embed_url`), and the adapter's raw `llm_url` / `embed_url` already won over the module dict, so the DTO carries the raw values with no behavior change.
- `use_search` is always true in MCP mode and `embed_retry` / `embed_workers` are not MCP settings: the DTO carries them as fixed fields with the `resolve_rag_config` defaults (`True`, `3`, `4`).
- Tests that mutate the DTO (`monkeypatch.setattr(cfg, ...)`, attribute assignment) must use `dataclasses.replace`; the affected tests are in the companion and in the posture test procedure.
- `scripts/shared/types.py` `RagConfig` docstring mentions `build_rag_cfg_adapter()`; fixing that docstring is a fallout amendment reported afterward.
- Overlap judgment (sequencing, recorded through the Plans' `Depends on` bullets): the RAG startup-posture, pipeline-outcomes and contract-drift Plans (ragrem002, ragrem004, ragrem010) also target files of this Plan and wait for this Plan's DTO, so the edits are sequential, not competing.

## Design decisions

- `@dataclasses.dataclass(frozen=True)`: immutable after construction, so the posture, the service and the fingerprint cannot diverge.
- `from_dict` uses `get_strict_bool` (new) for `use_mqe`, `use_rrf`, `use_rerank`, `use_refiner`, keeping `get_typed` for the numerics.
- New fields `use_search: bool = True`, `embed_retry: int = 3`, `embed_workers: int = 4` complete the `RagConfig` protocol and the `_DTO_FIELDS` set; the DTO is passed as the single `cfg` to `RagPipeline`.

## Alternatives considered

N/A: the Plan's Design section records the alternatives.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`

### Procedure
- Change the decorator to `@dataclasses.dataclass(frozen=True)` and add the three fields.
- Replace the four `bool(d.get(...))` calls with `get_strict_bool(d, key, default)` (new import).
- Delete `build_rag_cfg_adapter` and the now unused imports (`SimpleNamespace`, `cast`, `RagConfig` if unused).
- Update the module docstring and the `non_secret_view` docstring: the DTO is immutable, the view still builds a new dict per call.

### Method
- Keep `non_secret_view` keys unchanged; the server row switches the posture to it.
- Keep `load()` and `from_dict` signatures.

### Details
- Check blast radius first: `rg -l 'RagPipelineConfig' tests/ scripts/` and `rg -n 'build_rag_cfg_adapter' scripts tests` before editing.
- The service and its test still import `build_rag_cfg_adapter` until their procedures land (allowed red state of the release unit).

### Companion test files
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py`
  - Procedure: Add DTO tests: construction is immutable (`FrozenInstanceError` on assignment); `from_dict` rejects `"false"`, `1`, `None` for each boolean key with the key name; runtime values equal the TOML values for every supported key (every DTO field is read from a mapping); the DTO exposes every `RagConfig` protocol field and `use_search` is true; `non_secret_view` reads the same instance.
  - Validation: `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py`.

## Compatibility considerations

Boolean keys given as strings now fail startup (intended); `config/rag_pipeline_mcp_server.toml` already holds native booleans.

## Security considerations

The auth token stays out of `non_secret_view` (existing test).

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py`; the service, posture and security tests are validated at the end of the release unit.

## Completion criteria

- The DTO is frozen, strict and complete; `build_rag_cfg_adapter` is gone from this module.
- The companion tests pass.

## Out of Scope

- Service, server and tool changes (later procedures).
- `resolve_rag_config` (unchanged).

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-004` (one frozen DTO, strict booleans, same-instance view)
- **Source issue**: issues/20261125-093146_ragrem001_rag-runtime-tool-contracts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-193117_ragrem001_rag-runtime-tool-contracts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-140526
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py`
